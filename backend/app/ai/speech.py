"""Speech-evaluation provider client for pronunciation assessment.

Wraps an OpenAI-compatible ASR / speech-evaluation endpoint (Aliyun Bailian's
speech model). When no API key is configured the client returns ``None`` so the
caller can fall back to the text heuristic. This keeps local tests and
no-provider demos working without any network access.
"""

import base64
from typing import Any

import httpx

from backend.app.core.config import get_settings


class SpeechAssessmentClient:
    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def available(self) -> bool:
        return bool(self.settings.bailian_api_key)

    async def assess_audio(self, *, audio: bytes, reference_text: str | None = None) -> dict[str, Any] | None:
        """Send audio to the speech model and return a raw provider payload.

        Returns ``None`` when the provider is not configured or the call fails,
        signalling the caller to use the fallback heuristic instead.
        """

        api_key = self.settings.bailian_api_key
        if not api_key:
            return None

        url = f"{self.settings.aliyun_bailian_endpoint.rstrip('/')}/audio/transcriptions"
        audio_base64 = base64.b64encode(audio).decode("ascii")
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(
                    url,
                    headers={"Authorization": f"Bearer {api_key}"},
                    json={
                        "model": self.settings.aliyun_bailian_speech_model,
                        "audio": audio_base64,
                        "reference_text": reference_text or "",
                        "response_format": "json",
                    },
                )
                response.raise_for_status()
                data = response.json()
                if isinstance(data, dict):
                    return data
                return None
        except Exception:
            return None
