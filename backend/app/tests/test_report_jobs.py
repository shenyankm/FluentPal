import asyncio
from typing import Any

import pytest
from backend.app.db.models import ConversationTurn, Correction, Rubric, RubricDimension, Scenario, ScenarioPhrase, SessionReport
from backend.app.db.session import AsyncSessionLocal
from backend.app.services import report_jobs
from backend.app.tests.test_api import auth_headers, make_client
from fastapi.testclient import TestClient


def _new_session(client: TestClient, headers: dict[str, str]) -> str:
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


def test_local_fallback_completes_report_on_end() -> None:
    """With no worker configured, ending a session produces a ready report."""
    with make_client() as client:
        headers = auth_headers(client)
        session_id = _new_session(client, headers)
        response = client.patch(f"/api/v1/practice/sessions/{session_id}/end", headers=headers)
        assert response.status_code == 200, response.text
        data = response.json()["data"]
        assert data["status"] == "ready"
        assert data["overall_score"] > 0
        assert data["dimension_scores"]


def test_end_returns_pending_when_worker_enabled(monkeypatch: Any) -> None:
    """When a worker is configured, end queues the job and returns a pending report."""
    pushed: list[str] = []

    class FakeRedis:
        def rpush(self, name: str, value: str) -> int:
            pushed.append(value)
            return 1

    monkeypatch.setattr(report_jobs, "_redis_enabled", lambda settings: True)
    monkeypatch.setattr(report_jobs, "_redis_client", lambda settings: FakeRedis())

    with make_client() as client:
        headers = auth_headers(client)
        session_id = _new_session(client, headers)
        response = client.patch(f"/api/v1/practice/sessions/{session_id}/end", headers=headers)
        assert response.status_code == 200, response.text
        data = response.json()["data"]
        assert data["status"] == "pending"
        assert data["overall_score"] == 0
        assert pushed == [session_id]

        # The report endpoint reports the pending state before the worker runs.
        report = client.get(f"/api/v1/practice/sessions/{session_id}/report", headers=headers)
        assert report.status_code == 200, report.text
        assert report.json()["data"]["status"] == "pending"

        # Simulate the worker processing the queued job.
        completed = asyncio.run(report_jobs.run_report_job(session_id))
        assert completed is not None
        assert completed.status == "ready"

        ready = client.get(f"/api/v1/practice/sessions/{session_id}/report", headers=headers)
        assert ready.json()["data"]["status"] == "ready"
        assert ready.json()["data"]["overall_score"] > 0


def test_failed_job_is_recorded_and_retry_is_idempotent(monkeypatch: Any) -> None:
    """A worker failure is recorded; retrying updates the same report without duplicates."""
    monkeypatch.setattr(report_jobs, "_redis_enabled", lambda settings: True)
    monkeypatch.setattr(report_jobs, "_redis_client", lambda settings: _NoOpRedis())

    with make_client() as client:
        headers = auth_headers(client)
        session_id = _new_session(client, headers)
        end = client.patch(f"/api/v1/practice/sessions/{session_id}/end", headers=headers)
        assert end.json()["data"]["status"] == "pending"

        async def _boom(*args: Any, **kwargs: Any) -> tuple[dict[str, Any], str]:
            raise RuntimeError("analysis_provider_down")

        monkeypatch.setattr(report_jobs.BailianClient, "chat_contract", _boom)
        failed = asyncio.run(report_jobs.run_report_job(session_id))
        assert failed is not None
        assert failed.status == "failed"
        assert failed.error and "analysis_provider_down" in failed.error
        assert failed.attempts == 1

        report = client.get(f"/api/v1/practice/sessions/{session_id}/report", headers=headers)
        assert report.json()["data"]["status"] == "failed"

        # Retry now succeeds and updates the same record (no duplicate report).
        monkeypatch.undo()
        retried = asyncio.run(report_jobs.run_report_job(session_id))
        assert retried is not None
        assert retried.status == "ready"
        assert retried.attempts == 2

        count = asyncio.run(_count_reports(session_id))
        assert count == 1


def test_pending_row_is_committed_before_enqueue(monkeypatch: Any) -> None:
    """The pending report must be visible to other connections before rpush.

    A fast worker pops the job and reads the row on its own connection. If
    ``queue_report`` enqueues before committing, that read returns nothing and
    the worker would create a duplicate. We assert visibility by having a fake
    ``rpush`` query the row from a *separate* AsyncSession.
    """
    visible_at_enqueue: list[bool] = []

    class AssertingRedis:
        def rpush(self, name: str, value: str) -> int:
            # rpush runs inside the request's running event loop, so we read
            # the row from a brand-new *synchronous* connection to prove the
            # pending row is already committed and visible to other connections.
            visible_at_enqueue.append(_report_exists_sync(value))
            return 1

    monkeypatch.setattr(report_jobs, "_redis_enabled", lambda settings: True)
    monkeypatch.setattr(report_jobs, "_redis_client", lambda settings: AssertingRedis())

    with make_client() as client:
        headers = auth_headers(client)
        session_id = _new_session(client, headers)
        response = client.patch(f"/api/v1/practice/sessions/{session_id}/end", headers=headers)
        assert response.status_code == 200, response.text
        assert response.json()["data"]["status"] == "pending"

    assert visible_at_enqueue == [True], "pending report row was not committed before rpush"


def test_repeated_end_does_not_reenqueue(monkeypatch: Any) -> None:
    """Re-ending an already-pending session must not enqueue another job."""
    pushed: list[str] = []

    class CountingRedis:
        def rpush(self, name: str, value: str) -> int:
            pushed.append(value)
            return len(pushed)

    monkeypatch.setattr(report_jobs, "_redis_enabled", lambda settings: True)
    monkeypatch.setattr(report_jobs, "_redis_client", lambda settings: CountingRedis())

    with make_client() as client:
        headers = auth_headers(client)
        session_id = _new_session(client, headers)
        for _ in range(3):
            response = client.patch(f"/api/v1/practice/sessions/{session_id}/end", headers=headers)
            assert response.status_code == 200, response.text
            assert response.json()["data"]["status"] == "pending"

    assert pushed == [session_id], "repeated end must enqueue the job exactly once"


def test_failed_job_stops_after_max_attempts(monkeypatch: Any) -> None:
    """A persistently failing job is retried up to the cap, then stays failed."""
    monkeypatch.setattr(report_jobs, "_redis_enabled", lambda settings: True)
    monkeypatch.setattr(report_jobs, "_redis_client", lambda settings: _NoOpRedis())

    settings = report_jobs.get_settings()
    cap = settings.report_job_max_attempts

    with make_client() as client:
        headers = auth_headers(client)
        session_id = _new_session(client, headers)
        end = client.patch(f"/api/v1/practice/sessions/{session_id}/end", headers=headers)
        assert end.json()["data"]["status"] == "pending"

        async def _boom(*args: Any, **kwargs: Any) -> tuple[dict[str, Any], str]:
            raise RuntimeError("analysis_provider_down")

        monkeypatch.setattr(report_jobs.BailianClient, "chat_contract", _boom)

        # Each processing try increments attempts until the cap is reached.
        for expected in range(1, cap + 1):
            result = asyncio.run(report_jobs.run_report_job(session_id))
            assert result is not None
            assert result.status == "failed"
            assert result.attempts == expected

        # Further processing is a no-op: attempts stay capped and status failed.
        capped = asyncio.run(report_jobs.run_report_job(session_id))
        assert capped is not None
        assert capped.status == "failed"
        assert capped.attempts == cap

        # The report endpoint still reports the terminal failed state.
        report = client.get(f"/api/v1/practice/sessions/{session_id}/report", headers=headers)
        assert report.json()["data"]["status"] == "failed"

        # Exactly one report row exists throughout.
        assert asyncio.run(_count_reports(session_id)) == 1


def test_enqueue_failure_logs_warning_and_degrades_to_local(monkeypatch: Any, caplog: Any) -> None:
    """A queue outage must surface a structured warning, not fail silently.

    When the worker/Redis path is configured but ``rpush`` raises, the service
    logs one ``degraded=true`` warning (with the exception class) and still
    produces a ready report via the in-process fallback.
    """
    monkeypatch.setattr(report_jobs, "_redis_enabled", lambda settings: True)

    class BrokenRedis:
        def rpush(self, name: str, value: str) -> int:
            raise ConnectionError("redis down")

    monkeypatch.setattr(report_jobs, "_redis_client", lambda settings: BrokenRedis())

    import logging

    with make_client() as client:
        headers = auth_headers(client)
        session_id = _new_session(client, headers)
        # Alembic's fileConfig (run during app startup inside make_client)
        # reconfigures the root logger and detaches pytest's capture handler,
        # so attach caplog's handler directly to the service logger.
        service_logger = logging.getLogger("backend.app.services.report_jobs")
        service_logger.disabled = False
        old_propagate = service_logger.propagate
        service_logger.propagate = False
        service_logger.addHandler(caplog.handler)
        try:
            with caplog.at_level(logging.WARNING, logger="backend.app.services.report_jobs"):
                response = client.patch(f"/api/v1/practice/sessions/{session_id}/end", headers=headers)
        finally:
            service_logger.removeHandler(caplog.handler)
            service_logger.propagate = old_propagate

        assert response.status_code == 200, response.text
        # User-facing flow stays alive: the local fallback completed the report.
        assert response.json()["data"]["status"] == "ready"

        warnings = [record for record in caplog.records if record.name == "backend.app.services.report_jobs" and record.levelno == logging.WARNING]
        assert len(warnings) == 1, "exactly one degraded warning expected"
        record = warnings[0]
        assert getattr(record, "degraded", None) is True
        assert getattr(record, "error_class", None) == "ConnectionError"
        assert getattr(record, "session_id", None) == session_id


def test_load_or_create_report_returns_existing_on_integrity_error(monkeypatch: Any) -> None:
    """The worker's report creation must survive a concurrent unique-constraint hit.

    Models the lost-insert race deterministically: a racing writer commits the
    pending row first, so ``_load_or_create_report`` first observes *no* row,
    attempts its own insert, and the unique ``session_id`` constraint raises
    :class:`IntegrityError` on commit. The method must roll back and re-read the
    row the other writer committed instead of propagating the error.

    To stay single-writer-safe on sqlite, the racing row is inserted up front in
    its own committed session, and the in-method ``SELECT`` is patched to miss
    exactly once so the insert path runs against an already-present row.
    """

    with make_client() as client:
        headers = auth_headers(client)
        session_id = _new_session(client, headers)
        # The racing writer wins: the pending row already exists and is durable.
        user_id = asyncio.run(_session_user_id(session_id))
        asyncio.run(_insert_pending_report_sync(session_id, user_id))
        assert asyncio.run(_count_reports(session_id)) == 1

        async def _conflict() -> SessionReport | None:
            async with AsyncSessionLocal() as db:
                session = await db.get(report_jobs.PracticeSession, session_id)
                assert session is not None

                # Force the initial lookup to miss so the method takes its insert
                # branch; the second SELECT (the post-conflict re-read) must hit.
                real_execute = db.execute
                state = {"first": True}

                async def _execute(statement: Any, *args: Any, **kwargs: Any) -> Any:
                    result = await real_execute(statement, *args, **kwargs)
                    if state["first"] and "session_reports" in str(statement).lower():
                        state["first"] = False

                        class _Empty:
                            def scalars(self_inner) -> Any:
                                class _S:
                                    def first(self_s) -> None:
                                        return None

                                return _S()

                        return _Empty()
                    return result

                monkeypatch.setattr(db, "execute", _execute)
                return await report_jobs._load_or_create_report(db, session)

        report = asyncio.run(_conflict())
        assert report is not None
        assert report.session_id == session_id
        assert report.status == "pending"
        # No duplicate row was created by the conflict path.
        assert asyncio.run(_count_reports(session_id)) == 1


def test_load_or_create_report_reraises_when_row_absent_after_conflict(monkeypatch: Any) -> None:
    """If a conflict fires but no row is found on re-read, the error propagates.

    This guards the defensive branch: an :class:`IntegrityError` with no
    surviving row is a genuine failure and must not be swallowed. Exercised
    against a fake session so the commit/rollback/re-read sequence is fully
    deterministic and free of event-loop/connection-pool coupling.
    """
    from sqlalchemy.exc import IntegrityError

    class _NoRowResult:
        def scalars(self) -> Any:
            class _S:
                def first(self_s) -> None:
                    return None

            return _S()

    class _FakeDB:
        def __init__(self) -> None:
            self.rolled_back = False

        async def execute(self, statement: Any, *args: Any, **kwargs: Any) -> Any:
            # Both the initial lookup and the post-conflict re-read miss.
            return _NoRowResult()

        async def commit(self) -> None:
            raise IntegrityError("INSERT", {}, Exception("unique"))

        async def rollback(self) -> None:
            self.rolled_back = True

    async def _fake_ensure(db: Any, session: Any, user_id: Any) -> Any:
        return SessionReport(session_id=session.id, user_id=user_id, status="pending"), True

    monkeypatch.setattr(report_jobs, "ensure_pending_report", _fake_ensure)

    fake_db = _FakeDB()
    practice_session = report_jobs.PracticeSession(id="sess-conflict", user_id="user-1")

    with pytest.raises(IntegrityError):
        asyncio.run(report_jobs._load_or_create_report(fake_db, practice_session))  # type: ignore[arg-type]

    assert fake_db.rolled_back, "conflict path must roll back before re-reading"


class _NoOpRedis:
    def rpush(self, name: str, value: str) -> int:
        return 1


def _report_exists_sync(session_id: str) -> bool:
    from backend.app.core.config import get_settings
    from sqlalchemy import create_engine, text

    url = get_settings().database_url
    engine = create_engine(url, future=True)
    try:
        with engine.connect() as conn:
            row = conn.execute(
                text("SELECT 1 FROM session_reports WHERE session_id = :sid"),
                {"sid": session_id},
            ).first()
            return row is not None
    finally:
        engine.dispose()


async def _count_reports(session_id: str) -> int:
    from sqlalchemy import func, select

    async with AsyncSessionLocal() as db:
        value = await db.scalar(select(func.count()).select_from(SessionReport).where(SessionReport.session_id == session_id))
        return int(value or 0)


async def _session_user_id(session_id: str) -> str:
    async with AsyncSessionLocal() as db:
        session = await db.get(report_jobs.PracticeSession, session_id)
        assert session is not None
        return str(session.user_id)


async def _insert_pending_report_sync(session_id: str, user_id: str) -> None:
    """Insert a pending report from an independent session (the racing writer)."""
    async with AsyncSessionLocal() as db:
        db.add(
            SessionReport(
                user_id=user_id,
                session_id=session_id,
                status="pending",
                overall_score=0.0,
                cefr_estimate="",
                dimension_scores={},
                summary_zh="",
                summary_en="",
            )
        )
        await db.commit()


def _turn(text: str, index: int = 0) -> ConversationTurn:
    return ConversationTurn(session_id="s1", turn_index=index, speaker="user", text=text)


def _generic_report() -> dict[str, Any]:
    return {
        "overall_score": 78,
        "cefr_estimate": "B1",
        "dimension_scores": {
            "pronunciation": 70,
            "fluency": 80,
            "grammar": 60,
            "vocabulary": 90,
            "interaction": 88,
        },
        "recommended_phrases": ["Generic phrase."],
    }


def test_evaluate_goals_classifies_completed_partial_missed() -> None:
    goals = ["use STAR structure", "ask clarifying questions"]
    turns = [_turn("I will describe the situation, task, action and result using STAR structure.")]

    results = report_jobs.evaluate_goals(goals, turns)

    assert results[0]["status"] == report_jobs.GOAL_COMPLETED
    assert results[0]["evidence"]
    assert results[1]["status"] == report_jobs.GOAL_MISSED


def test_evaluate_goals_marks_partial_when_some_keywords_present() -> None:
    goals = ["summarize progress and blockers clearly"]
    turns = [_turn("Let me summarize what happened.")]

    results = report_jobs.evaluate_goals(goals, turns)

    assert results[0]["status"] == report_jobs.GOAL_PARTIAL


def test_evaluate_target_phrases_detects_usage() -> None:
    phrases = [
        ScenarioPhrase(scenario_id="sc1", text="Let me give you a concrete example.", translation="zh"),
        ScenarioPhrase(scenario_id="sc1", text="Could you clarify that?", translation="zh"),
    ]
    turns = [_turn("Sure, let me give you a concrete example of my work.")]

    usage = report_jobs.evaluate_target_phrases(phrases, turns)

    assert usage[0]["used"] is True
    assert usage[0]["evidence"]
    assert usage[1]["used"] is False


def test_score_rubric_dimensions_reuses_generic_and_falls_back() -> None:
    dimensions = [
        RubricDimension(rubric_id="r1", name="grammar", weight=0.5, description="Grammar accuracy"),
        RubricDimension(rubric_id="r1", name="empathy", weight=0.5, description="Shows empathy"),
    ]
    corrections = [
        Correction(
            user_id="u",
            session_id="s",
            error_type="grammar",
            original="I want improve",
            corrected="I want to improve",
        )
    ]

    scored = report_jobs.score_rubric_dimensions(dimensions, {"grammar": 60, "fluency": 80}, corrections)

    grammar = next(item for item in scored if item["name"] == "grammar")
    empathy = next(item for item in scored if item["name"] == "empathy")
    assert grammar["score"] == 60
    assert "->" in grammar["evidence"]
    assert empathy["score"] == 70


def test_weighted_overall_normalises_by_weight() -> None:
    scores = [{"score": 60, "weight": 0.5}, {"score": 80, "weight": 0.5}]
    assert report_jobs.weighted_overall(scores, fallback=99) == 70.0
    assert report_jobs.weighted_overall([], fallback=42.4) == 42.4


def test_assemble_report_fields_with_rubric() -> None:
    scenario = Scenario(slug="x", title="X", description="d", goals=["use STAR structure"])
    rubric = Rubric(scenario_id="sc1", title="R")
    rubric.id = "rub1"
    dimensions = [RubricDimension(rubric_id="rub1", name="grammar", weight=1.0, description="Grammar")]
    context = report_jobs.ReportContext(
        scenario=scenario,
        rubric=rubric,
        dimensions=dimensions,
        goals=["use STAR structure"],
        phrases=[ScenarioPhrase(scenario_id="sc1", text="Let me give you a concrete example.", translation="zh")],
        user_turns=[_turn("I used STAR structure to answer.")],
        corrections=[],
    )

    fields = report_jobs.assemble_report_fields(_generic_report(), context)

    assert fields["rubric_id"] == "rub1"
    assert fields["rubric_scores"]
    assert fields["goal_completion"][0]["status"] == report_jobs.GOAL_COMPLETED
    assert fields["overall_score"] == 60.0
    assert "Let me give you a concrete example." in fields["recommended_phrases"]


def test_assemble_report_fields_without_rubric_preserves_generic() -> None:
    context = report_jobs.ReportContext(
        scenario=None,
        rubric=None,
        dimensions=[],
        goals=[],
        phrases=[],
        user_turns=[_turn("Hello there.")],
        corrections=[],
    )

    fields = report_jobs.assemble_report_fields(_generic_report(), context)

    assert fields["rubric_id"] is None
    assert fields["rubric_scores"] == []
    assert fields["overall_score"] == 78
    assert fields["dimension_scores"] == _generic_report()["dimension_scores"]
    assert fields["recommended_phrases"] == ["Generic phrase."]
