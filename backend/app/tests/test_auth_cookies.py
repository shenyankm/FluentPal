import os
from pathlib import Path

DEFAULT_TEST_DATABASE_URL = "sqlite:///./test_fluentpal.db"
os.environ.setdefault("DATABASE_URL", DEFAULT_TEST_DATABASE_URL)
os.environ["JWT_SECRET"] = "test-secret"
for key in [
    "DASHSCOPE_API_KEY",
    "ALIYUN_OSS_ENDPOINT",
    "ALIYUN_OSS_BUCKET",
    "ALIYUN_OSS_ACCESS_KEY_ID",
    "ALIYUN_OSS_ACCESS_KEY_SECRET",
]:
    os.environ[key] = ""

import jwt  # noqa: E402
from backend.app.core.config import get_settings  # noqa: E402
from backend.app.core.security import create_realtime_token  # noqa: E402
from backend.app.main import create_app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

DB_PATH = Path("test_fluentpal.db")
if os.environ["DATABASE_URL"] == DEFAULT_TEST_DATABASE_URL and DB_PATH.exists():
    DB_PATH.unlink()

ACCESS_COOKIE = get_settings().session_cookie_name
REFRESH_COOKIE = get_settings().refresh_cookie_name
DEMO_EMAIL = "demo@example.com"
DEMO_PASSWORD = "DemoPassword123!"


def make_client() -> TestClient:
    return TestClient(create_app())


def test_login_sets_httponly_cookies_and_authorizes_via_cookie() -> None:
    with make_client() as client:
        response = client.post("/api/v1/auth/login", json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
        assert response.status_code == 200, response.text
        set_cookie = response.headers.get("set-cookie", "")
        assert ACCESS_COOKIE in set_cookie
        assert REFRESH_COOKIE in set_cookie
        assert "httponly" in set_cookie.lower()
        assert ACCESS_COOKIE in client.cookies
        assert REFRESH_COOKIE in client.cookies
        # No Authorization header; the persisted cookie alone must authorize the call.
        me = client.get("/api/v1/me")
        assert me.status_code == 200, me.text
        assert me.json()["data"]["email"] == DEMO_EMAIL


def test_refresh_rotates_refresh_cookie_and_invalidates_old_one() -> None:
    with make_client() as client:
        client.post("/api/v1/auth/login", json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
        old_refresh = client.cookies[REFRESH_COOKIE]

        refreshed = client.post("/api/v1/auth/refresh")
        assert refreshed.status_code == 200, refreshed.text
        new_refresh = client.cookies[REFRESH_COOKIE]
        assert new_refresh != old_refresh

        # The new cookie still authorizes API calls.
        assert client.get("/api/v1/me").status_code == 200

        # Replaying the rotated-out refresh token is rejected.
        client.cookies.set(REFRESH_COOKIE, old_refresh)
        replay = client.post("/api/v1/auth/refresh")
        assert replay.status_code == 401


def test_concurrent_refresh_with_same_cookie_has_single_winner() -> None:
    # Two /auth/refresh calls presenting the SAME refresh cookie must not both
    # rotate. The first claims the token via the conditional UPDATE; the second,
    # replaying the now-revoked cookie, must be rejected (409/401) and must not
    # mint a new session. TestClient is synchronous, so the calls run back to
    # back rather than truly in parallel; this is the closest the sync test
    # stack can get to the race. The atomic single-statement UPDATE in
    # /auth/refresh is what makes the real concurrent case safe on Postgres and
    # SQLite alike.
    with make_client() as client:
        client.post("/api/v1/auth/login", json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
        contended_refresh = client.cookies[REFRESH_COOKIE]

        first = client.post("/api/v1/auth/refresh")
        assert first.status_code == 200, first.text

        # The loser replays the original cookie that the winner just revoked.
        client.cookies.set(REFRESH_COOKIE, contended_refresh)
        second = client.post("/api/v1/auth/refresh")
        assert second.status_code in (401, 409), second.text
        # The loser must not be issued a usable session.
        assert second.status_code != 200


def test_logout_invalidates_session_and_clears_cookies() -> None:
    with make_client() as client:
        client.post("/api/v1/auth/login", json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
        refresh_value = client.cookies[REFRESH_COOKIE]

        logout = client.post("/api/v1/auth/logout")
        assert logout.status_code == 200
        assert logout.json()["data"]["logged_out"] is True
        # TestClient drops cleared cookies, so subsequent calls are unauthenticated.
        assert client.get("/api/v1/me").status_code == 401

        # The revoked refresh token cannot be reused even if replayed directly.
        client.cookies.set(REFRESH_COOKIE, refresh_value)
        replay = client.post("/api/v1/auth/refresh")
        assert replay.status_code == 401


def test_invalid_and_missing_sessions_are_rejected() -> None:
    with make_client() as client:
        assert client.get("/api/v1/me").status_code == 401
        client.cookies.set(ACCESS_COOKIE, "not-a-jwt")
        assert client.get("/api/v1/me").status_code == 401
        client.cookies.clear()
        assert client.post("/api/v1/auth/refresh").status_code == 401
        client.cookies.set(REFRESH_COOKIE, "missing")
        assert client.post("/api/v1/auth/refresh").status_code == 401


def test_expired_access_token_is_rejected() -> None:
    settings = get_settings()
    expired = jwt.encode(
        {"sub": "any", "role": "user", "scope": "session", "exp": 0},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    with make_client() as client:
        client.cookies.set(ACCESS_COOKIE, expired)
        assert client.get("/api/v1/me").status_code == 401


def test_session_token_authorizes_rest_endpoint() -> None:
    with make_client() as client:
        login = client.post("/api/v1/auth/login", json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
        session_token = login.json()["data"]["access_token"]
        # Clear cookies so only the bearer session token is exercised.
        client.cookies.clear()
        me = client.get("/api/v1/me", headers={"Authorization": f"Bearer {session_token}"})
        assert me.status_code == 200, me.text
        assert me.json()["data"]["email"] == DEMO_EMAIL


def test_realtime_token_is_rejected_by_rest_endpoint() -> None:
    with make_client() as client:
        login = client.post("/api/v1/auth/login", json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
        user_id = login.json()["data"]["user"]["id"]
        realtime_token = create_realtime_token(user_id, "user")
        # Clear cookies so only the realtime bearer token is exercised.
        client.cookies.clear()
        me = client.get("/api/v1/me", headers={"Authorization": f"Bearer {realtime_token}"})
        assert me.status_code == 401, me.text
        # The realtime token must also fail when smuggled in via the session cookie.
        client.cookies.set(ACCESS_COOKIE, realtime_token)
        assert client.get("/api/v1/me").status_code == 401


def test_realtime_token_endpoint_issues_short_lived_ws_scope() -> None:
    settings = get_settings()
    with make_client() as client:
        login = client.post("/api/v1/auth/login", json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
        user_id = login.json()["data"]["user"]["id"]

        issued = client.post("/api/v1/realtime/token")
        assert issued.status_code == 200, issued.text
        data = issued.json()["data"]
        assert data["expires_in_sec"] == 600
        assert data["ws_base_url"] == "/ws/practice"

        payload = jwt.decode(data["client_session_token"], settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        assert payload["sub"] == user_id
        assert payload["scope"] == "realtime"

        client.cookies.clear()
        me = client.get("/api/v1/me", headers={"Authorization": f"Bearer {data['client_session_token']}"})
        assert me.status_code == 401, me.text


def test_websocket_authenticates_with_session_cookie() -> None:
    with make_client() as client:
        client.post("/api/v1/auth/login", json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
        scenarios = client.get("/api/v1/scenarios").json()["data"]
        assert scenarios
        session = client.post(
            "/api/v1/practice/sessions",
            json={
                "scenario_id": scenarios[0]["id"],
                "level": "B1",
                "duration_sec": 600,
                "correction_mode": "after_turn",
                "coach_voice": "default_female",
                "ai_role": "HR interviewer",
                "user_role": "candidate",
                "learning_goals": ["answer behavioral questions"],
            },
        ).json()["data"]["session"]
        # No token in the URL; the cookie carried by TestClient authenticates the socket.
        with client.websocket_connect(f"/ws/practice/{session['id']}") as ws:
            assert ws.receive_json()["type"] == "session.ready"
            ws.send_json({"type": "end", "payload": {}})
            assert ws.receive_json()["type"] == "session.ended"


def test_websocket_accepts_short_lived_realtime_token() -> None:
    with make_client() as client:
        login = client.post("/api/v1/auth/login", json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
        user_id = login.json()["data"]["user"]["id"]
        scenarios = client.get("/api/v1/scenarios").json()["data"]
        session = client.post(
            "/api/v1/practice/sessions",
            json={
                "scenario_id": scenarios[0]["id"],
                "level": "B1",
                "duration_sec": 600,
                "correction_mode": "after_turn",
                "coach_voice": "default_female",
                "ai_role": "HR interviewer",
                "user_role": "candidate",
                "learning_goals": ["answer behavioral questions"],
            },
        ).json()["data"]["session"]
        realtime_token = create_realtime_token(user_id, "user")
        # Clear cookies so only the realtime token is exercised.
        client.cookies.clear()
        with client.websocket_connect(f"/ws/practice/{session['id']}?token={realtime_token}") as ws:
            assert ws.receive_json()["type"] == "session.ready"
            ws.send_json({"type": "end", "payload": {}})
            assert ws.receive_json()["type"] == "session.ended"
