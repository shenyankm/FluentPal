from collections.abc import Callable
from typing import Any
from uuid import uuid4

from backend.app.tests.test_api import auth_headers, make_client
from fastapi.testclient import TestClient

MISSING_ID = "00000000-0000-4000-8000-000000000000"


def _demo_headers(client: TestClient) -> dict[str, str]:
    headers = auth_headers(client)
    client.cookies.clear()
    return headers


def _register_headers(client: TestClient) -> dict[str, str]:
    email = f"ownership-{uuid4()}@example.com"
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "OwnerTestPassword123!",
            "display_name": "Ownership Tester",
            "native_language": "zh-CN",
            "target_level": "B1",
        },
    )
    assert response.status_code == 200, response.text
    token = response.json()["data"]["access_token"]
    client.cookies.clear()
    return {"Authorization": f"Bearer {token}"}


def _create_session(client: TestClient, headers: dict[str, str]) -> str:
    scenarios = client.get("/api/v1/scenarios").json()["data"]
    assert scenarios
    response = client.post(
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
    assert response.status_code == 200, response.text
    return str(response.json()["data"]["session"]["id"])


def _create_audio_asset(client: TestClient, headers: dict[str, str], session_id: str) -> str:
    response = client.post(
        f"/api/v1/practice/sessions/{session_id}/audio-assets",
        headers=headers,
        files={"file": ("turn.webm", b"fake-audio-bytes", "audio/webm")},
        data={"duration_sec": "2.5"},
    )
    assert response.status_code == 200, response.text
    return str(response.json()["data"]["id"])


def _assert_guard(response: Any, status_code: int, detail: str) -> None:
    assert response.status_code == status_code, response.text
    assert response.json()["detail"] == detail


def test_session_owner_endpoints_forbid_non_owner_and_404_missing() -> None:
    with make_client() as client:
        owner_headers = _demo_headers(client)
        other_headers = _register_headers(client)
        session_id = _create_session(client, owner_headers)

        session_requests: list[tuple[str, Callable[[dict[str, str], str], Any]]] = [
            ("get session", lambda headers, sid: client.get(f"/api/v1/practice/sessions/{sid}", headers=headers)),
            ("realtime token", lambda headers, sid: client.post(f"/api/v1/realtime/token?session_id={sid}", headers=headers)),
            (
                "upload audio",
                lambda headers, sid: client.post(
                    f"/api/v1/practice/sessions/{sid}/audio-assets",
                    headers=headers,
                    files={"file": ("turn.webm", b"fake-audio-bytes", "audio/webm")},
                    data={"duration_sec": "2.5"},
                ),
            ),
            ("list audio", lambda headers, sid: client.get(f"/api/v1/practice/sessions/{sid}/audio-assets", headers=headers)),
            ("end session", lambda headers, sid: client.patch(f"/api/v1/practice/sessions/{sid}/end", headers=headers)),
            ("list turns", lambda headers, sid: client.get(f"/api/v1/practice/sessions/{sid}/turns", headers=headers)),
            ("list transcripts", lambda headers, sid: client.get(f"/api/v1/practice/sessions/{sid}/transcripts", headers=headers)),
            ("get hint", lambda headers, sid: client.post(f"/api/v1/practice/sessions/{sid}/hint", headers=headers)),
            ("regenerate reply", lambda headers, sid: client.post(f"/api/v1/practice/sessions/{sid}/regenerate", headers=headers)),
            ("get report", lambda headers, sid: client.get(f"/api/v1/practice/sessions/{sid}/report", headers=headers)),
            (
                "pronunciation session",
                lambda headers, sid: client.post(
                    "/api/v1/pronunciation/assess",
                    headers=headers,
                    json={
                        "text": "I am working on improving my spoken English.",
                        "reference_text": "I am working on improving my spoken English.",
                        "session_id": sid,
                    },
                ),
            ),
        ]

        for _label, make_request in session_requests:
            _assert_guard(make_request(other_headers, session_id), 403, "session_forbidden")
            _assert_guard(make_request(owner_headers, MISSING_ID), 404, "session_not_found")


def test_audio_owner_endpoints_forbid_non_owner_and_404_missing() -> None:
    with make_client() as client:
        owner_headers = _demo_headers(client)
        other_headers = _register_headers(client)
        session_id = _create_session(client, owner_headers)
        asset_id = _create_audio_asset(client, owner_headers, session_id)

        audio_requests: list[tuple[str, Callable[[dict[str, str], str], Any]]] = [
            ("get audio asset", lambda headers, aid: client.get(f"/api/v1/audio-assets/{aid}", headers=headers)),
            (
                "pronunciation audio",
                lambda headers, aid: client.post(
                    "/api/v1/pronunciation/assess",
                    headers=headers,
                    json={
                        "text": "I am working on improving my spoken English.",
                        "reference_text": "I am working on improving my spoken English.",
                        "audio_asset_id": aid,
                    },
                ),
            ),
        ]

        for _label, make_request in audio_requests:
            _assert_guard(make_request(other_headers, asset_id), 403, "audio_asset_forbidden")
            _assert_guard(make_request(owner_headers, MISSING_ID), 404, "audio_asset_not_found")
