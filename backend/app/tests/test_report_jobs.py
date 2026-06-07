import asyncio
from typing import Any

import pytest
from backend.app.db.models import SessionReport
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


def test_rubric_backed_report_includes_dimensions_goals_and_phrases() -> None:
    """A scenario with an active rubric yields rubric-aware report fields.

    The seeded scenarios each carry an active rubric with weighted dimensions,
    goals, and target phrases, so the local-fallback report must surface
    rubric-dimension scores (with the rubric's dimension names), goal completion
    statuses, and target-phrase usage entries.
    """
    with make_client() as client:
        headers = auth_headers(client)
        session_id = _new_session(client, headers)
        end = client.patch(f"/api/v1/practice/sessions/{session_id}/end", headers=headers)
        assert end.status_code == 200, end.text
        data = end.json()["data"]
        assert data["status"] == "ready"

        # Rubric was applied: the rubric id is recorded and dimension scores use
        # the rubric's dimension names (e.g. pronunciation/fluency/grammar).
        assert data["rubric_id"]
        names = {item["name"] for item in data["rubric_dimension_scores"]}
        assert {"pronunciation", "fluency", "grammar", "vocabulary", "interaction"}.issubset(names)
        for item in data["rubric_dimension_scores"]:
            assert "score" in item and "weight" in item and "evidence" in item
        # The headline dimension scores now mirror the rubric dimensions.
        assert set(data["dimension_scores"]).issuperset({"pronunciation", "fluency"})

        # Goal completion statuses are present for each seeded scenario goal.
        assert data["goal_completions"]
        statuses = {item["status"] for item in data["goal_completions"]}
        assert statuses.issubset({"completed", "partial", "missed"})

        # Target-phrase usage is surfaced for each seeded scenario phrase.
        assert data["phrase_usage"]
        phrase_texts = {item["text"] for item in data["phrase_usage"]}
        assert "Let me give you a concrete example." in phrase_texts
        # Unused target phrases are merged into recommended phrases.
        assert any(not item["used"] for item in data["phrase_usage"])


def test_no_rubric_falls_back_to_generic_dimensions(monkeypatch: Any) -> None:
    """A scenario without an active rubric still produces a ready report.

    With no rubric available the report keeps the generic dimension scores and
    leaves the rubric-aware fields empty, proving missing rubric data never
    fails report generation.
    """

    async def _no_rubric(db: Any, scenario_id: Any) -> None:
        return None

    monkeypatch.setattr(report_jobs, "_load_rubric_context", _no_rubric)

    with make_client() as client:
        headers = auth_headers(client)
        session_id = _new_session(client, headers)
        end = client.patch(f"/api/v1/practice/sessions/{session_id}/end", headers=headers)
        assert end.status_code == 200, end.text
        data = end.json()["data"]

        assert data["status"] == "ready"
        # Generic dimensions remain (the fallback set from the model contract).
        assert data["overall_score"] > 0
        assert data["dimension_scores"]
        assert "task_completion" in data["dimension_scores"]
        # Rubric-aware fields are empty when no rubric exists.
        assert data["rubric_id"] is None
        assert data["rubric_dimension_scores"] == []
        assert data["goal_completions"] == []
        assert data["phrase_usage"] == []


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
