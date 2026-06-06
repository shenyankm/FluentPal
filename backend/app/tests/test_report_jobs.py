import asyncio
from typing import Any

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

        async def _boom(*args: Any, **kwargs: Any) -> dict[str, Any]:
            raise RuntimeError("analysis_provider_down")

        monkeypatch.setattr(report_jobs.BailianClient, "chat_json", _boom)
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

        async def _boom(*args: Any, **kwargs: Any) -> dict[str, Any]:
            raise RuntimeError("analysis_provider_down")

        monkeypatch.setattr(report_jobs.BailianClient, "chat_json", _boom)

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
