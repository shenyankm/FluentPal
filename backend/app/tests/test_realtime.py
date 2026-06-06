import asyncio
import base64
import os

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

from backend.app.ai.realtime import BailianRealtimeClient, FallbackRealtimeSession  # noqa: E402
from backend.app.db.models import AuditLog  # noqa: E402
from backend.app.db.session import AsyncSessionLocal  # noqa: E402
from backend.app.main import create_app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import func, select  # noqa: E402


def make_client() -> TestClient:
    return TestClient(create_app())


def auth_token(client: TestClient, email: str = "demo@example.com", password: str = "DemoPassword123!") -> str:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return str(response.json()["data"]["access_token"])


def _create_session(client: TestClient, headers: dict[str, str]) -> str:
    scenarios = client.get("/api/v1/scenarios").json()["data"]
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


def test_fallback_session_event_contract() -> None:
    """The deterministic fallback relay reproduces the provider event contract."""

    async def run() -> list[dict[str, object]]:
        client = BailianRealtimeClient()
        assert client.credentials_available is False
        session = await client.open_session()
        assert isinstance(session, FallbackRealtimeSession)
        await session.append_audio(base64.b64encode(b"\x00\x00").decode("ascii"))
        await session.commit_audio()
        await session.create_response()
        collected = [event async for event in session.events(timeout=5)]
        await session.close()
        return collected

    events = asyncio.run(run())
    types = [event["type"] for event in events]
    assert "response.audio_transcript.delta" in types
    assert "response.text.delta" in types
    assert "response.audio.delta" in types
    assert types[-1] == "response.done"


def test_fallback_session_cancel_short_circuits_response() -> None:
    """Barge-in cancellation stops the relay before emitting AI audio."""

    async def run() -> list[str]:
        session = FallbackRealtimeSession()
        await session.append_audio("x")
        await session.create_response()
        await session.cancel_response()
        return [str(event["type"]) async for event in session.events(timeout=5)]

    types = asyncio.run(run())
    assert "response.audio.delta" not in types
    assert types[-1] == "response.done"


def test_ws_streams_audio_deltas_and_records_turn() -> None:
    with make_client() as client:
        token = auth_token(client)
        headers = {"Authorization": f"Bearer {token}"}
        session_id = _create_session(client, headers)
        audio_chunk = base64.b64encode(b"\x00\x00" * 16).decode("ascii")
        with client.websocket_connect(f"/ws/practice/{session_id}?token={token}") as ws:
            ready = ws.receive_json()
            assert ready["type"] == "session.ready"
            assert ready["payload"]["resumed"] is False
            assert ready["payload"]["fallback"] is True
            ws.send_json({"type": "audio.append", "payload": {"text": "I want improve my answer.", "audio": audio_chunk}})
            received: list[dict[str, object]] = []
            while True:
                message = ws.receive_json()
                received.append(message)
                if message["type"] == "correction.card":
                    break
            types = [message["type"] for message in received]
            assert "input.transcript.delta" in types
            assert "ai.text.delta" in types
            assert "ai.audio.delta" in types
            assert "ai.audio.done" in types
            audio_events = [m for m in received if m["type"] == "ai.audio.delta"]
            assert audio_events
            first_payload = audio_events[0]["payload"]
            assert isinstance(first_payload, dict)
            assert first_payload["audio"]
            ws.send_json({"type": "end", "payload": {}})
            assert ws.receive_json()["type"] == "session.ended"


def test_ws_barge_in_records_interruption() -> None:
    with make_client() as client:
        token = auth_token(client)
        headers = {"Authorization": f"Bearer {token}"}
        session_id = _create_session(client, headers)
        with client.websocket_connect(f"/ws/practice/{session_id}?token={token}") as ws:
            assert ws.receive_json()["type"] == "session.ready"
            ws.send_json({"type": "barge_in", "payload": {}})
            interrupted = ws.receive_json()
            assert interrupted["type"] == "ai.interrupted"
            assert interrupted["payload"]["ok"] is True
            ws.send_json({"type": "end", "payload": {}})
            assert ws.receive_json()["type"] == "session.ended"


def _websocket_start_count(session_id: str) -> int:
    async def run() -> int:
        async with AsyncSessionLocal() as db:
            value = await db.scalar(select(func.count()).select_from(AuditLog).where(AuditLog.action == "practice.session.websocket_start", AuditLog.target_id == session_id))
            return int(value or 0)

    return asyncio.run(run())


def test_ws_reconnect_does_not_duplicate_session_start() -> None:
    with make_client() as client:
        token = auth_token(client)
        headers = {"Authorization": f"Bearer {token}"}
        session_id = _create_session(client, headers)

        with client.websocket_connect(f"/ws/practice/{session_id}?token={token}") as ws:
            first = ws.receive_json()
            assert first["type"] == "session.ready"
            assert first["payload"]["resumed"] is False
        assert _websocket_start_count(session_id) == 1

        with client.websocket_connect(f"/ws/practice/{session_id}?token={token}") as ws:
            second = ws.receive_json()
            assert second["type"] == "session.ready"
            assert second["payload"]["resumed"] is True
            ws.send_json({"type": "end", "payload": {}})
            assert ws.receive_json()["type"] == "session.ended"
        assert _websocket_start_count(session_id) == 1
