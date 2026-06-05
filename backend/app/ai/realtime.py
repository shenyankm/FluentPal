import asyncio
import json
from typing import Any

import websockets

from backend.app.core.config import get_settings


class BailianRealtimeClient:
    """Qwen-Omni-Realtime WebSocket client."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.base_url = "wss://dashscope.aliyuncs.com/api-ws/v1/realtime"

    async def single_turn(self, audio_base64: str) -> list[dict[str, Any]]:
        api_key = self.settings.bailian_api_key
        if not api_key:
            raise RuntimeError("bailian_api_key_missing")

        url = f"{self.base_url}?model={self.settings.aliyun_bailian_realtime_model}"
        events: list[dict[str, Any]] = []
        async with websockets.connect(url, additional_headers={"Authorization": f"Bearer {api_key}"}) as ws:
            await ws.send(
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
            await ws.send(json.dumps({"type": "input_audio_buffer.append", "audio": audio_base64}))
            await ws.send(json.dumps({"type": "input_audio_buffer.commit"}))
            await ws.send(json.dumps({"type": "response.create"}))

            while True:
                raw = await asyncio.wait_for(ws.recv(), timeout=30)
                event = json.loads(str(raw))
                events.append(event)
                if event.get("type") in {"response.done", "response.audio.done"}:
                    break
        return events
