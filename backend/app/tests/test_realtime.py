import asyncio
import base64
import os
from typing import Any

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
from backend.app.db.models import AuditLog, ConversationTurn  # noqa: E402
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


def _turn_count(session_id: str, speaker: str) -> int:
    async def run() -> int:
        async with AsyncSessionLocal() as db:
            value = await db.scalar(select(func.count()).select_from(ConversationTurn).where(ConversationTurn.session_id == session_id, ConversationTurn.speaker == speaker))
            return int(value or 0)

    return asyncio.run(run())


def test_ws_buffers_appends_and_commits_single_turn() -> None:
    """append x N only buffers audio; the commit creates exactly one turn."""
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
            # Stream several capture frames; none of these may create a turn.
            for _ in range(5):
                ws.send_json({"type": "audio.append", "payload": {"text": "I want improve my answer.", "audio": audio_chunk}})
            # Explicit utterance end commits the buffered audio into one turn.
            ws.send_json({"type": "audio.commit", "payload": {"text": "I want improve my answer."}})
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
        # Despite five append frames, exactly one user turn and one AI turn exist.
        assert _turn_count(session_id, "user") == 1
        assert _turn_count(session_id, "ai") == 1


def test_ws_append_without_commit_records_no_turn() -> None:
    """Buffering frames without a commit must not persist any turn."""
    with make_client() as client:
        token = auth_token(client)
        headers = {"Authorization": f"Bearer {token}"}
        session_id = _create_session(client, headers)
        audio_chunk = base64.b64encode(b"\x00\x00" * 16).decode("ascii")
        with client.websocket_connect(f"/ws/practice/{session_id}?token={token}") as ws:
            assert ws.receive_json()["type"] == "session.ready"
            for _ in range(10):
                ws.send_json({"type": "audio.append", "payload": {"audio": audio_chunk}})
            # No commit: round-trip a benign event to confirm frames were consumed.
            ws.send_json({"type": "noop", "payload": {}})
            assert ws.receive_json()["type"] == "pong"
            ws.send_json({"type": "end", "payload": {}})
            assert ws.receive_json()["type"] == "session.ended"
        assert _turn_count(session_id, "user") == 0
        assert _turn_count(session_id, "ai") == 0


def test_ws_falls_back_when_provider_connection_fails(monkeypatch: Any) -> None:
    """A configured-but-invalid provider must degrade to the fallback relay."""
    import backend.app.ai.realtime as realtime_module

    async def boom(self: object) -> object:
        raise RuntimeError("HTTP 401 from provider")

    # A configured-but-invalid key makes open_session raise after WS acceptance.
    monkeypatch.setattr(realtime_module.BailianRealtimeClient, "open_session", boom)

    from structlog.testing import capture_logs

    with make_client() as client, capture_logs() as logs:
        token = auth_token(client)
        headers = {"Authorization": f"Bearer {token}"}
        session_id = _create_session(client, headers)
        audio_chunk = base64.b64encode(b"\x00\x00" * 16).decode("ascii")
        with client.websocket_connect(f"/ws/practice/{session_id}?token={token}") as ws:
            assert ws.receive_json()["type"] == "session.ready"
            ws.send_json({"type": "audio.append", "payload": {"text": "Hello.", "audio": audio_chunk}})
            ws.send_json({"type": "audio.commit", "payload": {"text": "Hello."}})
            received: list[dict[str, object]] = []
            while True:
                message = ws.receive_json()
                received.append(message)
                if message["type"] == "correction.card":
                    break
            types = [message["type"] for message in received]
            # The fallback relay still produces the full event contract.
            assert "ai.text.delta" in types
            assert "ai.audio.delta" in types
            ws.send_json({"type": "end", "payload": {}})
            assert ws.receive_json()["type"] == "session.ended"
        assert _turn_count(session_id, "user") == 1

    # Exactly one warning is logged for the degraded provider connection.
    fallback_warnings = [log for log in logs if log.get("event") == "provider realtime connection failed, using fallback" and log.get("log_level") == "warning"]
    assert len(fallback_warnings) == 1


def _turn_sources(session_id: str, speaker: str) -> list[str]:
    async def run() -> list[str]:
        async with AsyncSessionLocal() as db:
            rows = await db.scalars(select(ConversationTurn).where(ConversationTurn.session_id == session_id, ConversationTurn.speaker == speaker))
            return [str((turn.metadata_json or {}).get("turn_source")) for turn in rows]

    return asyncio.run(run())


def _provider_fallback_audit_count(session_id: str) -> int:
    async def run() -> int:
        async with AsyncSessionLocal() as db:
            value = await db.scalar(select(func.count()).select_from(AuditLog).where(AuditLog.action == "practice.session.provider_fallback", AuditLog.target_id == session_id))
            return int(value or 0)

    return asyncio.run(run())


def test_ws_emits_provider_fallback_on_invalid_credentials(monkeypatch: Any) -> None:
    """A configured-but-invalid key surfaces a provider.fallback event + audit.

    The turn must still complete (via the deterministic fallback) but must not be
    persisted as a fabricated provider success: its metadata is fallback-sourced.
    """
    import backend.app.ai.realtime as realtime_module

    async def boom(self: object) -> object:
        raise RuntimeError("HTTP 401 from provider")

    monkeypatch.setattr(realtime_module.BailianRealtimeClient, "open_session", boom)

    with make_client() as client:
        token = auth_token(client)
        headers = {"Authorization": f"Bearer {token}"}
        session_id = _create_session(client, headers)
        audio_chunk = base64.b64encode(b"\x00\x00" * 16).decode("ascii")
        with client.websocket_connect(f"/ws/practice/{session_id}?token={token}") as ws:
            assert ws.receive_json()["type"] == "session.ready"
            ws.send_json({"type": "audio.append", "payload": {"text": "Hello.", "audio": audio_chunk}})
            ws.send_json({"type": "audio.commit", "payload": {"text": "Hello."}})
            received: list[dict[str, object]] = []
            while True:
                message = ws.receive_json()
                received.append(message)
                if message["type"] == "correction.card":
                    break
            types = [message["type"] for message in received]
            # The provider->fallback transition is part of the WS contract now.
            assert "provider.fallback" in types
            fallback_event = next(m for m in received if m["type"] == "provider.fallback")
            assert isinstance(fallback_event["payload"], dict)
            assert fallback_event["payload"]["reason"] == "provider_open_failed"
            # The turn still completes through the fallback relay.
            assert "ai.text.delta" in types
            assert "ai.audio.delta" in types
            ws.send_json({"type": "end", "payload": {}})
            assert ws.receive_json()["type"] == "session.ended"
        assert _turn_count(session_id, "user") == 1
        # Exactly one structured audit entry; not a fabricated provider success.
        assert _provider_fallback_audit_count(session_id) == 1
        assert _turn_sources(session_id, "ai") == ["fallback"]
        assert _turn_sources(session_id, "user") == ["fallback"]


def test_ws_emits_provider_fallback_when_events_raise_mid_turn(monkeypatch: Any) -> None:
    """A provider that connects but raises during events() must not fabricate success."""
    import backend.app.ai.realtime as realtime_module

    class _MidTurnFailSession(realtime_module.RealtimeSession):
        fallback = False

        async def append_audio(self, audio_base64: str) -> None:
            return None

        async def commit_audio(self) -> None:
            return None

        async def create_response(self) -> None:
            return None

        async def cancel_response(self) -> None:
            return None

        def events(self, timeout: float = 30.0) -> Any:
            async def _gen() -> Any:
                raise RuntimeError("provider stream dropped mid-turn")
                yield  # pragma: no cover - makes this an async generator

            return _gen()

        async def close(self) -> None:
            return None

    async def open_failing(self: object) -> object:
        return _MidTurnFailSession()

    monkeypatch.setattr(realtime_module.BailianRealtimeClient, "open_session", open_failing)

    with make_client() as client:
        token = auth_token(client)
        headers = {"Authorization": f"Bearer {token}"}
        session_id = _create_session(client, headers)
        audio_chunk = base64.b64encode(b"\x00\x00" * 16).decode("ascii")
        with client.websocket_connect(f"/ws/practice/{session_id}?token={token}") as ws:
            assert ws.receive_json()["type"] == "session.ready"
            ws.send_json({"type": "audio.append", "payload": {"text": "Hello.", "audio": audio_chunk}})
            ws.send_json({"type": "audio.commit", "payload": {"text": "Hello."}})
            received: list[dict[str, object]] = []
            while True:
                message = ws.receive_json()
                received.append(message)
                if message["type"] == "correction.card":
                    break
            types = [message["type"] for message in received]
            assert "provider.fallback" in types
            fallback_event = next(m for m in received if m["type"] == "provider.fallback")
            assert isinstance(fallback_event["payload"], dict)
            assert fallback_event["payload"]["reason"] == "provider_response_failed"
            # The turn completes through the fallback relay rather than failing.
            assert "ai.text.delta" in types
            assert "ai.audio.delta" in types
            ws.send_json({"type": "end", "payload": {}})
            assert ws.receive_json()["type"] == "session.ended"
        assert _turn_count(session_id, "user") == 1
        assert _provider_fallback_audit_count(session_id) == 1
        # The persisted turn is marked fallback-sourced, never a fabricated success.
        assert _turn_sources(session_id, "ai") == ["fallback"]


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
