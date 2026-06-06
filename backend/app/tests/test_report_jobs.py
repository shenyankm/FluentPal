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


class _NoOpRedis:
    def rpush(self, name: str, value: str) -> int:
        return 1


async def _count_reports(session_id: str) -> int:
    from sqlalchemy import func, select

    async with AsyncSessionLocal() as db:
        value = await db.scalar(select(func.count()).select_from(SessionReport).where(SessionReport.session_id == session_id))
        return int(value or 0)
