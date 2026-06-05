import json
import time
from typing import Any, cast

import httpx

from backend.app.core.config import get_settings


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
