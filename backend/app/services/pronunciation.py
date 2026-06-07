"""Audio-driven pronunciation assessment orchestration.

This module turns ASR / speech-evaluation provider output into the same metric
shape produced by the text heuristic in ``scoring.assess_pronunciation``. When
no provider response is supplied (local tests, no-provider demos) the heuristic
remains the fallback path.
"""

from typing import Any

from backend.app.services.scoring import assess_pronunciation

METRIC_KEYS = (
    "speech_rate_wpm",
    "pause_ratio",
    "filler_count",
    "repetition_count",
    "completeness",
    "intelligibility",
    "score",
)


def _coerce_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _coerce_int(value: Any, default: int = 0) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def _transcript_from_choices(response: dict[str, Any]) -> str:
    """Read the recognized text from an OpenAI-compatible chat-completions shape.

    The speech client already normalizes ``transcript``, but parsing ``choices``
    here too keeps the parser usable directly against a raw provider payload.
    """

    choices = response.get("choices")
    if not isinstance(choices, list) or not choices:
        return ""
    first = choices[0]
    message = first.get("message") if isinstance(first, dict) else None
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        return "".join(part.get("text", "") for part in content if isinstance(part, dict)).strip()
    return ""


def parse_provider_response(response: dict[str, Any], *, text: str = "", reference_text: str | None = None) -> dict[str, Any]:
    """Map a speech-evaluation provider payload onto FluentPal metrics.

    The parser is defensive: providers differ in field names and may omit
    values, so anything missing falls back to a derived or neutral value rather
    than raising. ``transcript`` is read from the provider when present so the
    stored record reflects what was actually recognized.
    """

    transcript = str(response.get("transcript") or response.get("text") or _transcript_from_choices(response) or text or "")

    duration_sec = _coerce_float(response.get("duration_sec", response.get("duration", 5.0)), 5.0)
    pause_sec = _coerce_float(response.get("pause_sec", response.get("silence_sec", 0.5)), 0.5)

    # Start from the heuristic so the transcript-derived metrics stay consistent,
    # then override with any direct provider measurements that are available.
    metrics = assess_pronunciation(transcript, reference_text=reference_text, duration_sec=duration_sec, pause_sec=pause_sec)

    if "speech_rate_wpm" in response:
        metrics["speech_rate_wpm"] = round(_coerce_float(response["speech_rate_wpm"]), 1)
    if "pause_ratio" in response:
        metrics["pause_ratio"] = round(max(0.0, min(1.0, _coerce_float(response["pause_ratio"]))), 2)
    if "filler_count" in response:
        metrics["filler_count"] = _coerce_int(response["filler_count"])
    if "repetition_count" in response:
        metrics["repetition_count"] = _coerce_int(response["repetition_count"])
    if "completeness" in response:
        metrics["completeness"] = round(max(0.0, min(1.0, _coerce_float(response["completeness"]))), 2)
    if "intelligibility" in response:
        metrics["intelligibility"] = round(max(0.0, min(1.0, _coerce_float(response["intelligibility"]))), 2)

    # Prefer a provider-reported pronunciation/overall score when present.
    score_value = response.get("score", response.get("pronunciation_score", response.get("overall_score")))
    if score_value is not None:
        metrics["score"] = round(max(0.0, min(100.0, _coerce_float(score_value))), 1)

    feedback = response.get("feedback")
    if isinstance(feedback, dict):
        merged = dict(metrics["feedback"])
        merged.update({str(key): str(value) for key, value in feedback.items()})
        metrics["feedback"] = merged

    metrics["transcript"] = transcript
    return metrics


def fallback_assessment(text: str, *, reference_text: str | None = None, duration_sec: float = 5.0, pause_sec: float = 0.5) -> dict[str, Any]:
    """Text-heuristic assessment used when no audio provider response exists."""

    metrics = assess_pronunciation(text, reference_text=reference_text, duration_sec=duration_sec, pause_sec=pause_sec)
    metrics["transcript"] = text
    return metrics
