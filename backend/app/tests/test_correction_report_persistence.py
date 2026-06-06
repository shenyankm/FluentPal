"""DB-level tests for create_correction / ensure_report persistence.

These drive the real consuming code paths against the migrated test database
used by the rest of the suite (no live model calls: BailianClient.chat_contract
is monkeypatched)."""

import asyncio
from typing import Any

import backend.app.api.v1.practice as practice_mod
import backend.app.api.v1.ws as ws_mod
import pytest
from backend.app.ai.bailian import STATUS_CONTRACT_MISMATCH, STATUS_SUCCESS
from backend.app.core.config import get_settings
from backend.app.db.models import ConversationTurn, Correction, ModelCallLog, PracticeSession, Scenario, User
from backend.app.db.session import AsyncSessionLocal
from backend.app.tests.test_api import make_client  # ensures env + schema set up
from sqlalchemy import select


def _seed_session() -> tuple[str, str, str]:
    """Create a user + scenario + session + user turn, return their ids."""

    async def _run() -> tuple[str, str, str]:
        async with AsyncSessionLocal() as db:
            user = (await db.execute(select(User).limit(1))).scalars().first()
            assert user is not None
            scenario = (await db.execute(select(Scenario).limit(1))).scalars().first()
            assert scenario is not None
            session = PracticeSession(user_id=user.id, scenario_id=scenario.id, status="active")
            db.add(session)
            await db.flush()
            turn = ConversationTurn(session_id=session.id, turn_index=0, speaker="user", text="I want improve my English.")
            db.add(turn)
            await db.flush()
            ids = (user.id, session.id, turn.id)
            await db.commit()
            return ids

    return asyncio.run(_run())


def _load_correction(turn_id: str) -> tuple[Correction, ModelCallLog]:
    async def _run() -> tuple[Correction, ModelCallLog]:
        async with AsyncSessionLocal() as db:
            correction = (await db.execute(select(Correction).where(Correction.turn_id == turn_id))).scalars().first()
            log = (await db.execute(select(ModelCallLog).where(ModelCallLog.turn_id == turn_id))).scalars().first()
            assert correction is not None
            assert log is not None
            return correction, log

    return asyncio.run(_run())


def _run_create_correction(user_id: str, session_id: str, turn_id: str) -> None:
    async def _run() -> None:
        async with AsyncSessionLocal() as db:
            user = await db.get(User, user_id)
            session = await db.get(PracticeSession, session_id)
            turn = await db.get(ConversationTurn, turn_id)
            assert user and session and turn
            await ws_mod.create_correction(db, user, session, turn)
            await db.commit()

    asyncio.run(_run())


def test_valid_correction_persists_real_values(monkeypatch: pytest.MonkeyPatch) -> None:
    with make_client():  # ensure schema/seed
        user_id, session_id, turn_id = _seed_session()

        async def fake_contract(self: Any, **_: Any) -> tuple[dict[str, Any], str]:
            return (
                {
                    "turn_summary": "ok",
                    "errors": [
                        {
                            "error_type": "grammar",
                            "severity": 2,
                            "original": "I want improve my English.",
                            "corrected": "I want to improve my English.",
                            "better_expression": "I'm improving my English.",
                            "explanation_zh": "want 后接 to do。",
                            "practice_sentence": "I want to improve my English.",
                            "should_interrupt": False,
                        }
                    ],
                    "positive_feedback": "Nice.",
                    "next_prompt_suggestion": "Give an example.",
                },
                STATUS_SUCCESS,
            )

        monkeypatch.setattr(ws_mod.BailianClient, "chat_contract", fake_contract)
        _run_create_correction(user_id, session_id, turn_id)

        correction, log = _load_correction(turn_id)
        assert correction.error_type == "grammar"
        assert correction.corrected == "I want to improve my English."
        assert correction.original != correction.corrected
        assert correction.status == "open"
        assert log.status == STATUS_SUCCESS


def test_empty_errors_creates_clean_card(monkeypatch: pytest.MonkeyPatch) -> None:
    with make_client():
        user_id, session_id, turn_id = _seed_session()

        async def fake_contract(self: Any, **_: Any) -> tuple[dict[str, Any], str]:
            return ({"turn_summary": "great", "errors": [], "positive_feedback": "Perfectly phrased."}, STATUS_SUCCESS)

        monkeypatch.setattr(ws_mod.BailianClient, "chat_contract", fake_contract)
        _run_create_correction(user_id, session_id, turn_id)

        correction, log = _load_correction(turn_id)
        assert correction.error_type == "none"
        assert correction.status == "clean"
        assert correction.original == correction.corrected
        assert correction.explanation_zh == "Perfectly phrased."
        assert log.status == STATUS_SUCCESS


def test_mismatch_persists_fallback_with_status(monkeypatch: pytest.MonkeyPatch) -> None:
    with make_client():
        user_id, session_id, turn_id = _seed_session()

        # Use the real chat_contract but force a wrong-shaped provider response
        # and a configured key so it routes through contract_mismatch.
        async def fake_chat_json(self: Any, **_: Any) -> dict[str, Any]:
            return {"garbage": True}

        monkeypatch.setattr(ws_mod.BailianClient, "chat_json", fake_chat_json)
        monkeypatch.setattr(get_settings(), "dashscope_api_key", "fake-key", raising=False)
        _run_create_correction(user_id, session_id, turn_id)

        correction, log = _load_correction(turn_id)
        # fallback correction has a real grammar/expression fix, not empty data
        assert correction.corrected != correction.original
        assert correction.explanation_zh
        assert log.status == STATUS_CONTRACT_MISMATCH


def test_report_mismatch_persists_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    with make_client():
        user_id, session_id, _turn_id = _seed_session()

        async def fake_chat_json(self: Any, **_: Any) -> dict[str, Any]:
            return {"nope": 1}

        monkeypatch.setattr(practice_mod.BailianClient, "chat_json", fake_chat_json)
        monkeypatch.setattr(get_settings(), "dashscope_api_key", "fake-key", raising=False)

        async def _run() -> tuple[float, dict[str, Any], str]:
            async with AsyncSessionLocal() as db:
                user = await db.get(User, user_id)
                session = await db.get(PracticeSession, session_id)
                assert user and session
                report = await practice_mod.ensure_report(db, session, user)
                await db.commit()
                log = (await db.execute(select(ModelCallLog).where(ModelCallLog.session_id == session_id, ModelCallLog.call_type == "report"))).scalars().first()
                assert log is not None
                return report.overall_score, dict(report.dimension_scores), log.status

        overall, dims, status = asyncio.run(_run())
        assert overall > 0
        assert dims  # not empty
        assert status == STATUS_CONTRACT_MISMATCH
