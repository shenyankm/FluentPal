import asyncio
import base64
import contextlib
import json
from collections.abc import AsyncIterator
from typing import Any

import websockets

from backend.app.core.config import get_settings


class BailianRealtimeClient:
    """Qwen-Omni-Realtime WebSocket client.

    Exposes a long-lived :class:`RealtimeSession` relay so the gateway can keep
    one provider connection per practice session instead of opening an isolated
    request per audio chunk. ``single_turn`` is retained as a thin convenience
    wrapper over the session relay.
    """

    def __init__(self) -> None:
        self.settings = get_settings()
        self.base_url = "wss://dashscope.aliyuncs.com/api-ws/v1/realtime"

    @property
    def credentials_available(self) -> bool:
        return bool(self.settings.bailian_api_key)

    async def open_session(self) -> "RealtimeSession":
        """Open a provider realtime session, or a deterministic fallback one.

        When provider credentials are absent the returned session is a fully
        deterministic stub so tests and local demos behave the same way.
        """
        api_key = self.settings.bailian_api_key
        if not api_key:
            return FallbackRealtimeSession()
        url = f"{self.base_url}?model={self.settings.aliyun_bailian_realtime_model}"
        connection = await websockets.connect(url, additional_headers={"Authorization": f"Bearer {api_key}"})
        session = ProviderRealtimeSession(connection)
        await session.start()
        return session

    async def single_turn(self, audio_base64: str) -> list[dict[str, Any]]:
        """Run one append/commit/response cycle and collect provider events."""
        session = await self.open_session()
        events: list[dict[str, Any]] = []
        try:
            await session.append_audio(audio_base64)
            await session.commit_audio()
            await session.create_response()
            async for event in session.events(timeout=30):
                events.append(event)
                if event.get("type") in {"response.done", "response.audio.done"}:
                    break
        finally:
            await session.close()
        return events


class RealtimeSession:
    """Long-lived realtime relay contract used by the WebSocket gateway."""

    fallback: bool = False

    async def start(self) -> None:  # pragma: no cover - trivial
        return None

    async def append_audio(self, audio_base64: str) -> None:
        raise NotImplementedError

    async def commit_audio(self) -> None:
        raise NotImplementedError

    async def create_response(self) -> None:
        raise NotImplementedError

    async def cancel_response(self) -> None:
        raise NotImplementedError

    def events(self, timeout: float = 30.0) -> AsyncIterator[dict[str, Any]]:
        raise NotImplementedError

    async def close(self) -> None:
        raise NotImplementedError


class ProviderRealtimeSession(RealtimeSession):
    """Realtime relay backed by a persistent provider WebSocket connection."""

    fallback = False

    def __init__(self, connection: Any) -> None:
        self._connection = connection

    async def start(self) -> None:
        await self._connection.send(
            json.dumps(
                {
                    "type": "session.update",
                    "session": {
                        "modalities": ["text", "audio"],
                        "input_audio_format": "pcm16",
                        "output_audio_format": "pcm16",
                        "turn_detection": None,
                    },
                }
            )
        )

    async def append_audio(self, audio_base64: str) -> None:
        await self._connection.send(json.dumps({"type": "input_audio_buffer.append", "audio": audio_base64}))

    async def commit_audio(self) -> None:
        await self._connection.send(json.dumps({"type": "input_audio_buffer.commit"}))

    async def create_response(self) -> None:
        await self._connection.send(json.dumps({"type": "response.create"}))

    async def cancel_response(self) -> None:
        await self._connection.send(json.dumps({"type": "response.cancel"}))

    async def events(self, timeout: float = 30.0) -> AsyncIterator[dict[str, Any]]:
        while True:
            raw = await asyncio.wait_for(self._connection.recv(), timeout=timeout)
            event = json.loads(str(raw))
            yield event
            if event.get("type") in {"response.done", "response.audio.done"}:
                return

    async def close(self) -> None:
        with contextlib.suppress(Exception):
            await self._connection.close()


class FallbackRealtimeSession(RealtimeSession):
    """Deterministic relay used when provider credentials are absent.

    It reproduces the provider event contract (transcript delta, text delta,
    audio delta, response done) so the gateway, tests, and local demos exercise
    the same streaming code path without any network access.
    """

    fallback = True

    def __init__(self) -> None:
        self._buffered = False
        self._cancelled = False

    async def append_audio(self, audio_base64: str) -> None:
        if audio_base64:
            self._buffered = True

    async def commit_audio(self) -> None:
        return None

    async def create_response(self) -> None:
        self._cancelled = False

    async def cancel_response(self) -> None:
        self._cancelled = True

    async def events(self, timeout: float = 30.0) -> AsyncIterator[dict[str, Any]]:
        transcript = "I want to improve my spoken English for interviews."
        ai_text = "Good. Now add one specific result so your answer sounds stronger."
        synthetic_audio = base64.b64encode(b"\x00\x00" * 8).decode("ascii")
        yield {"type": "response.audio_transcript.delta", "delta": transcript}
        if self._cancelled:
            yield {"type": "response.done"}
            return
        yield {"type": "response.text.delta", "delta": ai_text}
        yield {"type": "response.audio.delta", "delta": synthetic_audio}
        yield {"type": "response.audio.done"}
        yield {"type": "response.done"}

    async def close(self) -> None:
        return None
