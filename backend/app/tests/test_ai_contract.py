import asyncio
from collections.abc import Mapping, MutableMapping
from typing import Any

import pytest
import structlog
from backend.app.ai import bailian
from backend.app.ai.bailian import (
    STATUS_CONTRACT_MISMATCH,
    STATUS_FALLBACK,
    STATUS_SUCCESS,
    BailianClient,
    validate_correction,
    validate_report,
)

VALID_CORRECTION = {
    "turn_summary": "The learner asked about improving English.",
    "errors": [
        {
            "error_type": "grammar",
            "severity": 2,
            "original": "I want improve my English.",
            "corrected": "I want to improve my English.",
            "better_expression": "I'm working on improving my English.",
            "explanation_zh": "want 后接 to do。",
            "practice_sentence": "I want to improve my English for interviews.",
            "should_interrupt": False,
        }
    ],
    "positive_feedback": "Good effort.",
    "next_prompt_suggestion": "Add a concrete example.",
}

VALID_REPORT = {
    "overall_score": 82,
    "cefr_estimate": "B2",
    "dimension_scores": {
        "pronunciation": 80,
        "fluency": 78,
        "grammar": 84,
        "vocabulary": 81,
        "interaction": 85,
        "task_completion": 83,
    },
    "summary_zh": "表现不错。",
    "summary_en": "Solid performance overall.",
    "strengths": ["Clear answers"],
    "weaknesses": ["Some hesitation"],
    "top_corrections": [],
    "recommended_phrases": ["Let me explain."],
    "next_actions": ["Practise hesitation control."],
}


# --- validator unit tests -------------------------------------------------


def test_validate_correction_accepts_valid_payload() -> None:
    assert validate_correction(VALID_CORRECTION) is True


def test_validate_correction_accepts_empty_errors_clean_turn() -> None:
    assert validate_correction({"errors": [], "positive_feedback": "Nice work."}) is True


def test_validate_correction_rejects_arbitrary_shape() -> None:
    assert validate_correction({"foo": "bar"}) is False
    assert validate_correction({"errors": "not-a-list", "positive_feedback": "x"}) is False
    assert validate_correction("nope") is False


def test_validate_correction_rejects_unusable_errors() -> None:
    bad = {"errors": [{"error_type": "made_up", "original": "", "corrected": ""}], "positive_feedback": "x"}
    assert validate_correction(bad) is False


def test_validate_report_accepts_valid_payload() -> None:
    assert validate_report(VALID_REPORT) is True


def test_validate_report_rejects_empty_dimensions() -> None:
    assert validate_report({"overall_score": 70, "dimension_scores": {}, "summary_en": "x"}) is False
    assert validate_report({"overall_score": 70, "summary_en": "x"}) is False


def test_validate_report_rejects_missing_dimensions() -> None:
    partial = dict(VALID_REPORT)
    partial["dimension_scores"] = {"pronunciation": 80}
    assert validate_report(partial) is False


# --- chat_contract routing tests -----------------------------------------


def _patch_key(monkeypatch: pytest.MonkeyPatch, client: BailianClient, key: str | None) -> None:
    # bailian_api_key is a read-only property over the dashscope_api_key field;
    # patch the underlying field so the property reflects the desired value.
    monkeypatch.setattr(client.settings, "dashscope_api_key", key, raising=False)


def test_chat_contract_success_passes_through(monkeypatch: pytest.MonkeyPatch) -> None:
    client = BailianClient()
    _patch_key(monkeypatch, client, "fake-key")

    async def fake_chat_json(**_: Any) -> dict[str, Any]:
        return VALID_CORRECTION

    monkeypatch.setattr(client, "chat_json", fake_chat_json)
    data, status = asyncio.run(client.chat_contract(messages=[], purpose="correction"))
    assert status == STATUS_SUCCESS
    assert data == VALID_CORRECTION


def test_chat_contract_mismatch_uses_fallback_and_warns(monkeypatch: pytest.MonkeyPatch) -> None:
    client = BailianClient()
    _patch_key(monkeypatch, client, "fake-key")

    async def fake_chat_json(**_: Any) -> dict[str, Any]:
        return {"unexpected": "shape"}

    monkeypatch.setattr(client, "chat_json", fake_chat_json)

    events: list[dict[str, Any]] = []

    def capture(logger: Any, method: str, event_dict: MutableMapping[str, Any]) -> Mapping[str, Any]:
        events.append(dict(event_dict))
        raise structlog.DropEvent

    structlog.configure(processors=[capture])
    try:
        data, status = asyncio.run(client.chat_contract(messages=[], purpose="correction"))
    finally:
        structlog.reset_defaults()

    assert status == STATUS_CONTRACT_MISMATCH
    assert validate_correction(data)  # fallback content is itself valid
    warnings = [e for e in events if e.get("event") == "ai.contract_mismatch"]
    assert len(warnings) == 1
    assert warnings[0]["purpose"] == "correction"
    assert warnings[0]["reason"] == "response_failed_schema_validation"


def test_chat_contract_no_key_returns_fallback_status(monkeypatch: pytest.MonkeyPatch) -> None:
    client = BailianClient()
    _patch_key(monkeypatch, client, "")
    data, status = asyncio.run(client.chat_contract(messages=[], purpose="report"))
    assert status == STATUS_FALLBACK
    assert validate_report(data)


def test_chat_contract_report_mismatch_uses_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    client = BailianClient()
    _patch_key(monkeypatch, client, "fake-key")

    async def fake_chat_json(**_: Any) -> dict[str, Any]:
        return {"dimension_scores": {}}

    monkeypatch.setattr(client, "chat_json", fake_chat_json)
    data, status = asyncio.run(client.chat_contract(messages=[], purpose="report"))
    assert status == STATUS_CONTRACT_MISMATCH
    assert validate_report(data)


def test_fallback_content_satisfies_its_own_contract() -> None:
    client = BailianClient()
    assert validate_correction(client._fallback_json("correction"))
    assert validate_report(client._fallback_json("report"))


# guard against accidental live HTTP: chat_json with no key never hits network
def test_chat_json_no_key_is_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    client = BailianClient()
    _patch_key(monkeypatch, client, "")

    def boom(*_: Any, **__: Any) -> None:
        raise AssertionError("network call attempted")

    monkeypatch.setattr(bailian.httpx, "AsyncClient", boom)
    data = asyncio.run(client.chat_json(messages=[], purpose="correction"))
    assert validate_correction(data)
