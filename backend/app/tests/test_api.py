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

import pytest  # noqa: E402
from backend.app.main import create_app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

DB_PATH = Path("test_fluentpal.db")
if os.environ["DATABASE_URL"] == DEFAULT_TEST_DATABASE_URL and DB_PATH.exists():
    DB_PATH.unlink()


def make_client() -> TestClient:
    return TestClient(create_app())


def auth_headers(client: TestClient, email: str = "demo@example.com", password: str = "DemoPassword123!") -> dict[str, str]:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    token = response.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def auth_token(client: TestClient, email: str = "demo@example.com", password: str = "DemoPassword123!") -> str:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return str(response.json()["data"]["access_token"])


def test_full_user_practice_flow() -> None:
    with make_client() as client:
        headers = auth_headers(client)
        scenarios = client.get("/api/v1/scenarios").json()["data"]
        assert scenarios
        session_response = client.post(
            "/api/v1/practice/sessions",
            headers=headers,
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
        )
        assert session_response.status_code == 200, session_response.text
        session = session_response.json()["data"]["session"]
        realtime = client.post(f"/api/v1/realtime/token?session_id={session['id']}", headers=headers)
        assert realtime.status_code == 200, realtime.text
        realtime_data = realtime.json()["data"]
        assert realtime_data["client_session_token"]
        assert realtime_data["direct_provider_key_available"] is False
        audio = client.post(
            f"/api/v1/practice/sessions/{session['id']}/audio-assets",
            headers=headers,
            files={"file": ("turn.webm", b"fake-audio-bytes", "audio/webm")},
            data={"duration_sec": "2.5"},
        )
        assert audio.status_code == 200, audio.text
        asset = audio.json()["data"]
        assert asset["storage_provider"] == "local"
        assert asset["signed_url"].startswith("/local-assets/")
        asset_lookup = client.get(f"/api/v1/audio-assets/{asset['id']}", headers=headers)
        assert asset_lookup.status_code == 200, asset_lookup.text
        asset_list = client.get(f"/api/v1/practice/sessions/{session['id']}/audio-assets", headers=headers)
        assert asset_list.status_code == 200, asset_list.text
        assert asset_list.json()["data"][0]["id"] == asset["id"]
        report_response = client.patch(f"/api/v1/practice/sessions/{session['id']}/end", headers=headers)
        assert report_response.status_code == 200, report_response.text
        report = report_response.json()["data"]
        assert report["overall_score"] >= 0
        assert report["dimension_scores"]
        assert client.get("/api/v1/history", headers=headers).json()["data"]


def test_learning_and_admin_surfaces() -> None:
    with make_client() as client:
        headers = auth_headers(client)
        pronunciation = client.post(
            "/api/v1/pronunciation/assess",
            headers=headers,
            json={
                "text": "I am working on improving my spoken English.",
                "reference_text": "I am working on improving my spoken English.",
            },
        )
        assert pronunciation.status_code == 200, pronunciation.text
        assert pronunciation.json()["data"]["score"] > 50
        vocab = client.post("/api/v1/vocabulary", headers=headers, json={"phrase": "Let me clarify that."})
        assert vocab.status_code == 200
        assert client.get("/api/v1/daily-tasks", headers=headers).status_code == 200
        profile = client.patch(
            "/api/v1/me/profile",
            headers=headers,
            json={
                "native_language": "zh-CN",
                "target_level": "B2",
                "goals": ["Interview"],
                "industry": "Technology",
                "accent_preference": "neutral",
                "daily_minutes_goal": 25,
            },
        )
        assert profile.status_code == 200
        settings = client.patch(
            "/api/v1/me/settings",
            headers=headers,
            json={
                "save_audio": True,
                "correction_mode": "after_turn",
                "preferred_voice": "default_female",
                "ui_language": "zh-CN",
            },
        )
        assert settings.status_code == 200
        feedback = client.post(
            "/api/v1/feedback",
            headers=headers,
            json={"feedback_type": "report", "rating": 5, "comment": "Useful report."},
        )
        assert feedback.status_code == 200

        admin_headers = auth_headers(client, "admin@example.com", "AdminPassword123!")
        analytics = client.get("/api/v1/admin/analytics", headers=admin_headers)
        assert analytics.status_code == 200
        assert analytics.json()["data"]["audit_logs"] > 0
        assert client.get("/api/v1/admin/settings", headers=admin_headers).json()["data"]
        patch_settings = client.patch(
            "/api/v1/admin/settings?capability=report&model_name=qwen-plus",
            headers=admin_headers,
        )
        assert patch_settings.status_code == 200


def test_admin_crud_openapi_and_websocket_flow() -> None:
    with make_client() as client:
        token = auth_token(client)
        headers = {"Authorization": f"Bearer {token}"}
        admin_headers = auth_headers(client, "admin@example.com", "AdminPassword123!")

        openapi = client.get("/openapi.json")
        assert openapi.status_code == 200
        paths = openapi.json()["paths"]
        for path in [
            "/api/v1/auth/register",
            "/api/v1/practice/sessions",
            "/api/v1/realtime/token",
            "/api/v1/practice/sessions/{session_id}/audio-assets",
            "/api/v1/audio-assets/{asset_id}",
            "/api/v1/admin/scenarios",
            "/api/v1/admin/model-logs",
            "/api/v1/pronunciation/assess",
        ]:
            assert path in paths

        create_scenario = client.post(
            "/api/v1/admin/scenarios",
            headers=admin_headers,
            json={
                "slug": "support-call",
                "title": "Support Call",
                "description": "Handle a customer support call.",
                "level": "B2",
                "ai_role": "customer",
                "user_role": "support agent",
                "goals": ["clarify issue", "offer next steps"],
                "opening_message": "I need help with my order.",
                "is_active": True,
            },
        )
        assert create_scenario.status_code == 200, create_scenario.text
        scenario = create_scenario.json()["data"]
        update_scenario = client.patch(
            f"/api/v1/admin/scenarios/{scenario['id']}",
            headers=admin_headers,
            json={**scenario, "title": "Customer Support Call"},
        )
        assert update_scenario.status_code == 200

        prompt = client.post(
            "/api/v1/admin/prompts",
            headers=admin_headers,
            json={
                "name": "Support Coach",
                "prompt_type": "realtime_coach",
                "version": 1,
                "content": "Stay in a customer support scenario.",
                "is_active": True,
            },
        )
        assert prompt.status_code == 200
        rubric = client.post(
            "/api/v1/admin/rubrics",
            headers=admin_headers,
            json={
                "scenario_id": scenario["id"],
                "title": "Support Rubric",
                "description": "Scores empathy and clarity.",
                "is_active": True,
            },
        )
        assert rubric.status_code == 200
        phrase = client.post(
            "/api/v1/admin/phrases",
            headers=admin_headers,
            json={
                "scenario_id": scenario["id"],
                "text": "Let me check that for you.",
                "translation": "我来帮你确认一下。",
                "usage_note": "Support call phrase.",
                "tags": ["support"],
            },
        )
        assert phrase.status_code == 200

        session_response = client.post(
            "/api/v1/practice/sessions",
            headers=headers,
            json={
                "scenario_id": scenario["id"],
                "level": "B2",
                "duration_sec": 600,
                "correction_mode": "after_turn",
                "coach_voice": "default_female",
                "ai_role": "customer",
                "user_role": "support agent",
                "learning_goals": ["clarify issue"],
            },
        )
        assert session_response.status_code == 200, session_response.text
        session_id = session_response.json()["data"]["session"]["id"]

        with client.websocket_connect(f"/ws/practice/{session_id}?token={token}") as ws:
            assert ws.receive_json()["type"] == "session.ready"
            # audio.append only buffers the draft; audio.commit ends the utterance
            # and materializes the single turn that emits the deltas below.
            ws.send_json({"type": "audio.append", "payload": {"text": "I want improve my support English."}})
            ws.send_json({"type": "audio.commit", "payload": {"text": "I want improve my support English."}})
            event_types = [ws.receive_json()["type"], ws.receive_json()["type"], ws.receive_json()["type"]]
            assert "input.transcript.delta" in event_types
            assert "ai.text.delta" in event_types
            assert "correction.card" in event_types
            ws.send_json({"type": "end", "payload": {}})
            assert ws.receive_json()["type"] == "session.ended"

        assert client.get("/api/v1/admin/model-logs", headers=admin_headers).status_code == 200
        phrase_id = phrase.json()["data"]["id"]
        assert client.delete(f"/api/v1/admin/phrases/{phrase_id}", headers=admin_headers).status_code == 200


def test_websocket_session_end_failure_recovers(monkeypatch: pytest.MonkeyPatch) -> None:
    import structlog
    from backend.app.api.v1 import ws as ws_module

    real_ensure_report = ws_module.ensure_report
    calls = {"count": 0}

    async def flaky_ensure_report(db: object, session: object, user: object) -> object:
        calls["count"] += 1
        if calls["count"] == 1:
            raise RuntimeError("report backend exploded")
        return await real_ensure_report(db, session, user)  # type: ignore[arg-type]

    monkeypatch.setattr(ws_module, "ensure_report", flaky_ensure_report)

    with make_client() as client:
        token = auth_token(client)
        headers = {"Authorization": f"Bearer {token}"}

        scenario = client.get("/api/v1/scenarios").json()["data"][0]
        session_response = client.post(
            "/api/v1/practice/sessions",
            headers=headers,
            json={
                "scenario_id": scenario["id"],
                "level": "B1",
                "duration_sec": 600,
                "correction_mode": "after_turn",
                "coach_voice": "default_female",
                "ai_role": "interviewer",
                "user_role": "candidate",
                "learning_goals": ["stay concise"],
            },
        )
        assert session_response.status_code == 200, session_response.text
        session_id = session_response.json()["data"]["session"]["id"]

        with (
            structlog.testing.capture_logs() as logs,
            client.websocket_connect(f"/ws/practice/{session_id}?token={token}") as ws,
        ):
            assert ws.receive_json()["type"] == "session.ready"

            # First end attempt fails server-side: a structured error event
            # is delivered and the connection stays open for a retry.
            ws.send_json({"type": "end", "payload": {}})
            error_event = ws.receive_json()
            assert error_event["type"] == "session.error"
            assert error_event["payload"]["reason"] == "report_failed"

            # Retry succeeds once report generation stops raising.
            ws.send_json({"type": "end", "payload": {}})
            assert ws.receive_json()["type"] == "session.ended"

        assert calls["count"] == 2
        warnings = [entry for entry in logs if entry.get("event") == "practice.session.end_failed"]
        assert len(warnings) == 1
        assert warnings[0]["log_level"] == "warning"
        assert warnings[0]["error"] == "RuntimeError"
