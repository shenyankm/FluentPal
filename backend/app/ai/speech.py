"""Speech-evaluation provider client for pronunciation assessment.

Transcribes learner audio through Aliyun Bailian / DashScope's OpenAI-compatible
``/chat/completions`` endpoint using the Qwen3-ASR-Flash model. DashScope's
compatible mode does NOT expose an OpenAI-style multipart
``/audio/transcriptions`` route; ASR is performed by posting JSON to
``/chat/completions`` with the audio supplied inline as a base64 ``input_audio``
data URI. The recognized text (``choices[0].message.content``) is returned to the
caller as a raw provider payload.

When no API key is configured the client returns ``None`` so the caller can fall
back to the text heuristic, which keeps local tests and no-provider demos working
without any network access. A provider failure is logged once (status / exception
class only, never the key or audio payload) and also degrades to ``None``.
"""

import base64
import logging
from typing import Any

import httpx

from backend.app.core.config import get_settings

logger = logging.getLogger(__name__)

# Magic-byte prefixes -> the ``format`` hint the Omni model expects. DashScope
# infers the codec from this hint, so a wrong/missing value can reject the call.
_AUDIO_FORMAT_SIGNATURES: tuple[tuple[bytes, str], ...] = (
    (b"RIFF", "wav"),
    (b"OggS", "ogg"),
    (b"fLaC", "flac"),
    (b"ID3", "mp3"),
    (b"\x1aE\xdf\xa3", "webm"),  # EBML header (webm / mka)
)


def _detect_audio_format(audio: bytes) -> str:
    for signature, fmt in _AUDIO_FORMAT_SIGNATURES:
        if audio.startswith(signature):
            return fmt
    # MP3 frames may start with a sync word instead of an ID3 tag.
    if audio[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
        return "mp3"
    return "wav"


class SpeechAssessmentClient:
    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def available(self) -> bool:
        return bool(self.settings.bailian_api_key)

    async def assess_audio(self, *, audio: bytes, reference_text: str | None = None) -> dict[str, Any] | None:
        """Transcribe audio and return a raw provider payload.

        Returns ``None`` when the provider is not configured or the call fails,
        signalling the caller to use the fallback heuristic instead. The returned
        dict carries the recognized ``transcript`` and the verbatim provider
        ``choices`` so :func:`parse_provider_response` can read either shape.
        """

        api_key = self.settings.bailian_api_key
        if not api_key:
            return None

        url = f"{self.settings.aliyun_bailian_endpoint.rstrip('/')}/chat/completions"
        audio_format = _detect_audio_format(audio)
        audio_base64 = base64.b64encode(audio).decode("ascii")
        data_uri = f"data:audio/{audio_format};base64,{audio_base64}"

        # Qwen3-ASR-Flash request shape (OpenAI-compatible /chat/completions):
        # a single user turn whose only content part is the inline audio. ASR
        # behaviour is tuned through ``asr_options``; the recognized text comes
        # back in choices[0].message.content.
        #
        # NOTE: ``asr_options`` must be a TOP-LEVEL request field for a raw HTTP
        # POST. The OpenAI SDK's ``extra_body`` argument only exists in the Python
        # client, which unwraps it onto the top level before sending. Posting the
        # JSON directly with an ``extra_body`` wrapper sends that key literally and
        # DashScope never sees ``asr_options``. See the Qwen-ASR API reference:
        # https://www.alibabacloud.com/help/en/model-studio/qwen-asr-api-reference
        payload: dict[str, Any] = {
            "model": self.settings.aliyun_bailian_asr_model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "input_audio", "input_audio": {"data": data_uri, "format": audio_format}},
                    ],
                }
            ],
            "asr_options": {"language": "en", "enable_itn": True},
        }

        try:
            async with httpx.AsyncClient(timeout=60) as client:
                response = await client.post(url, headers={"Authorization": f"Bearer {api_key}"}, json=payload)
                response.raise_for_status()
                data = response.json()
        except httpx.HTTPStatusError as exc:
            logger.warning(
                "speech_assessment_provider_failed status=%s model=%s",
                exc.response.status_code,
                self.settings.aliyun_bailian_asr_model,
            )
            return None
        except Exception as exc:  # noqa: BLE001 - log once, then degrade to fallback
            logger.warning(
                "speech_assessment_provider_failed error=%s model=%s",
                type(exc).__name__,
                self.settings.aliyun_bailian_asr_model,
            )
            return None

        if not isinstance(data, dict):
            logger.warning("speech_assessment_provider_failed error=UnexpectedPayloadType model=%s", self.settings.aliyun_bailian_asr_model)
            return None

        data["transcript"] = _extract_transcript(data)
        return data


def _extract_transcript(data: dict[str, Any]) -> str:
    """Pull the recognized text out of an OpenAI-compatible chat response."""

    choices = data.get("choices")
    if isinstance(choices, list) and choices:
        message = choices[0].get("message") if isinstance(choices[0], dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if isinstance(content, str):
            return content.strip()
        # Some multimodal responses return a list of content parts.
        if isinstance(content, list):
            parts = [part.get("text", "") for part in content if isinstance(part, dict)]
            return "".join(parts).strip()
    return ""
