import json
import time
from typing import Any, cast

import httpx
import structlog

from backend.app.core.config import get_settings

logger = structlog.get_logger(__name__)

# Status strings recorded on ModelCallLog.status and returned by chat_contract.
STATUS_SUCCESS = "success"
STATUS_CONTRACT_MISMATCH = "contract_mismatch"
STATUS_FALLBACK = "fallback"

ALLOWED_ERROR_TYPES = {"grammar", "expression", "vocabulary", "fluency", "pronunciation"}
REPORT_DIMENSIONS = {
    "pronunciation",
    "fluency",
    "grammar",
    "vocabulary",
    "interaction",
    "task_completion",
}

CORRECTION_SYSTEM_PROMPT = (
    "You are an English speaking coach. Analyse the learner's latest spoken turn and "
    "return ONLY a JSON object (no markdown, no prose) matching EXACTLY this schema:\n"
    "{\n"
    '  "turn_summary": string,  // one short sentence describing the turn\n'
    '  "errors": [\n'
    "    {\n"
    '      "error_type": string,  // one of: grammar | expression | vocabulary | fluency | pronunciation\n'
    '      "severity": integer,   // 1 (minor) to 3 (major)\n'
    '      "original": string,    // the learner words that were wrong\n'
    '      "corrected": string,   // the corrected version of those words\n'
    '      "better_expression": string,  // a more natural alternative\n'
    '      "explanation_zh": string,     // explanation in Simplified Chinese\n'
    '      "practice_sentence": string,  // a sentence the learner can practise\n'
    '      "should_interrupt": boolean   // true only for blocking errors\n'
    "    }\n"
    "  ],\n"
    '  "positive_feedback": string,        // encouragement in English\n'
    '  "next_prompt_suggestion": string    // what the learner could say next\n'
    "}\n"
    'If the turn contains no mistakes, return "errors": [] and still fill turn_summary '
    "and positive_feedback. Do not invent errors."
)

REPORT_SYSTEM_PROMPT = (
    "You are an English speaking examiner. Read the practice transcript and return ONLY a "
    "JSON object (no markdown, no prose) matching EXACTLY this schema:\n"
    "{\n"
    '  "overall_score": integer,   // 0-100\n'
    '  "cefr_estimate": string,    // e.g. A2, B1, B2, C1\n'
    '  "dimension_scores": {       // each value 0-100\n'
    '    "pronunciation": integer,\n'
    '    "fluency": integer,\n'
    '    "grammar": integer,\n'
    '    "vocabulary": integer,\n'
    '    "interaction": integer,\n'
    '    "task_completion": integer\n'
    "  },\n"
    '  "summary_zh": string,       // overall summary in Simplified Chinese\n'
    '  "summary_en": string,       // overall summary in English\n'
    '  "strengths": [string],\n'
    '  "weaknesses": [string],\n'
    '  "top_corrections": [object],     // notable corrected sentences\n'
    '  "recommended_phrases": [string],\n'
    '  "next_actions": [string]\n'
    "}"
)


def _is_usable_error(item: Any) -> bool:
    if not isinstance(item, dict):
        return False
    error_type = item.get("error_type")
    corrected = item.get("corrected")
    original = item.get("original")
    if error_type not in ALLOWED_ERROR_TYPES:
        return False
    if not isinstance(corrected, str) or not corrected.strip():
        return False
    return isinstance(original, str) and bool(original.strip())


def validate_correction(data: Any) -> bool:
    """Return True when the payload satisfies the correction JSON contract.

    Accepts the legitimate "no mistakes" case (errors == []) as long as the
    envelope keys are present, but rejects payloads that are missing the
    ``errors`` key or whose error entries are unusable.
    """
    if not isinstance(data, dict):
        return False
    errors = data.get("errors")
    if not isinstance(errors, list):
        return False
    if "positive_feedback" not in data and "turn_summary" not in data:
        return False
    # An empty errors list is valid (clean turn). A non-empty list must contain
    # at least one usable entry, otherwise the model returned junk.
    return not errors or any(_is_usable_error(item) for item in errors)


def validate_report(data: Any) -> bool:
    """Return True when the payload satisfies the report JSON contract."""
    if not isinstance(data, dict):
        return False
    dimension_scores = data.get("dimension_scores")
    if not isinstance(dimension_scores, dict) or not dimension_scores:
        return False
    if not REPORT_DIMENSIONS.issubset(dimension_scores.keys()):
        return False
    try:
        float(data["overall_score"])
    except (KeyError, TypeError, ValueError):
        return False
    summary_en = data.get("summary_en")
    return isinstance(summary_en, str) and bool(summary_en.strip())


class BailianClient:
    """OpenAI-compatible Bailian client with deterministic fallback behavior."""

    def __init__(self) -> None:
        self.settings = get_settings()

    async def chat_json(self, *, messages: list[dict[str, str]], purpose: str) -> dict[str, Any]:
        api_key = self.settings.bailian_api_key
        if not api_key:
            return self._fallback_json(purpose)

        url = f"{self.settings.aliyun_bailian_endpoint.rstrip('/')}/chat/completions"
        started = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                response = await client.post(
                    url,
                    headers={"Authorization": f"Bearer {api_key}"},
                    json={
                        "model": self.settings.aliyun_bailian_text_model,
                        "messages": messages,
                        "temperature": 0.2,
                        "response_format": {"type": "json_object"},
                    },
                )
                response.raise_for_status()
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                if isinstance(content, dict):
                    return cast(dict[str, Any], content)
                if not content:
                    return {}
                return cast(dict[str, Any], json.loads(content))
        except Exception:
            return self._fallback_json(purpose)
        finally:
            _ = started

    async def chat_contract(
        self,
        *,
        messages: list[dict[str, str]],
        purpose: str,
    ) -> tuple[dict[str, Any], str]:
        """Call the model and enforce the JSON contract for ``purpose``.

        Returns ``(data, status)`` where status is one of ``success``,
        ``contract_mismatch`` or ``fallback``. On a shape mismatch (or when no
        API key is configured) deterministic fallback content is returned so the
        caller never persists empty data. A single structlog warning is emitted
        when a live response fails validation.
        """
        validator = validate_correction if purpose == "correction" else validate_report

        if not self.settings.bailian_api_key:
            # No-key path is unchanged behaviourally: deterministic fallback,
            # but the status now reflects that fallback content was used.
            return self._fallback_json(purpose), STATUS_FALLBACK

        data = await self.chat_json(messages=messages, purpose=purpose)
        if validator(data):
            return data, STATUS_SUCCESS

        logger.warning(
            "ai.contract_mismatch",
            purpose=purpose,
            reason="response_failed_schema_validation",
            received_keys=sorted(data.keys()) if isinstance(data, dict) else None,
        )
        return self._fallback_json(purpose), STATUS_CONTRACT_MISMATCH

    def _fallback_json(self, purpose: str) -> dict[str, Any]:
        if purpose == "correction":
            return {
                "turn_summary": "The learner communicated the main idea but can sound more natural.",
                "errors": [
                    {
                        "error_type": "expression",
                        "severity": 2,
                        "original": "I want improve my English.",
                        "corrected": "I want to improve my English.",
                        "better_expression": "I am working on improving my spoken English.",
                        "explanation_zh": "动词 want 后面通常接 to do；更自然的表达可以用 working on。",
                        "practice_sentence": "I am working on improving my spoken English for interviews.",
                        "should_interrupt": False,
                    }
                ],
                "positive_feedback": "You kept the conversation moving.",
                "next_prompt_suggestion": "Try answering with one concrete example.",
            }
        return {
            "overall_score": 78,
            "cefr_estimate": "B1",
            "dimension_scores": {
                "pronunciation": 76,
                "fluency": 74,
                "grammar": 79,
                "vocabulary": 80,
                "interaction": 82,
                "task_completion": 78,
            },
            "summary_zh": "本次练习能完成主要沟通任务，但需要减少停顿并提升表达自然度。",
            "summary_en": "You completed the main speaking task and should keep improving fluency and natural phrasing.",
            "strengths": ["Clear intent", "Good interaction"],
            "weaknesses": ["Some grammar slips", "Occasional hesitation"],
            "top_corrections": [],
            "recommended_phrases": ["Could you clarify that?", "Let me give you an example."],
            "next_actions": ["Review 3 corrected sentences", "Repeat the recommended phrases aloud"],
        }
