"""Tests for adaptive learning recommendations (issue #21).

Covers the three required paths:

* new-user onboarding (no completed sessions),
* post-session evidence-driven recommendations,
* deterministic no-provider fallback (no evidence and no scenario catalog).
"""

import asyncio
from typing import Any

import pytest
from backend.app.db.models import Correction, MistakeItem, Scenario, SessionReport, User
from backend.app.db.session import AsyncSessionLocal
from backend.app.services import recommendations
from backend.app.services.recommendations import (
    SOURCE_EVIDENCE,
    SOURCE_FALLBACK,
    SOURCE_ONBOARDING,
    _Evidence,
    build_recommendation,
)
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


# --- Pure builder unit tests (no database) ----------------------------------


def _empty_evidence(**overrides: Any) -> _Evidence:
    base = {
        "goals": [],
        "target_level": "B1",
        "session_count": 0,
        "reports": [],
        "corrections": [],
        "mistakes": [],
        "vocabulary": [],
        "pending_tasks": [],
        "scenarios": [],
    }
    base.update(overrides)
    return _Evidence(**base)  # type: ignore[arg-type]


def test_fallback_when_no_evidence_and_no_catalog() -> None:
    """No sessions and no scenario catalog yields the deterministic fallback."""
    rec = build_recommendation(_empty_evidence())
    assert rec.source == SOURCE_FALLBACK
    # The surface is never empty even with zero evidence.
    assert rec.headline
    assert rec.scenarios and rec.phrase_drills and rec.review_tasks
    # Every item is explainable.
    assert all(item.reason for item in rec.scenarios)
    assert all(item.reason for item in rec.phrase_drills)
    assert all(item.reason for item in rec.review_tasks)


def test_fallback_is_deterministic() -> None:
    """Same (empty) evidence always produces the identical fallback bundle."""
    first = build_recommendation(_empty_evidence())
    second = build_recommendation(_empty_evidence())
    assert first.to_dict() == second.to_dict()


def test_onboarding_uses_goals_and_catalog() -> None:
    """A new user with goals and a catalog gets goal-aligned onboarding."""
    catalog = [
        Scenario(id="s-int", slug="behavioral-interview", title="Behavioral Interview", description="STAR answers", level="B1", goals=["interview"]),
        Scenario(id="s-rest", slug="restaurant-order", title="Ordering at a Restaurant", description="order food", level="A2", goals=["order politely"]),
    ]
    rec = build_recommendation(_empty_evidence(goals=["interview"], scenarios=catalog))
    assert rec.source == SOURCE_ONBOARDING
    assert "interview" in rec.headline.lower()
    # The interview scenario is surfaced because it matches the stated goal.
    assert any(item.slug == "behavioral-interview" for item in rec.scenarios)
    assert any("goal" in item.reason.lower() for item in rec.scenarios)


# --- API + persistence integration tests ------------------------------------


def _register_fresh_user(client: TestClient, email: str) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "FreshPassword123!", "display_name": "Fresh Learner"},
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['data']['access_token']}"}


def test_new_user_gets_onboarding_recommendations() -> None:
    """A brand-new user (no completed sessions) gets useful onboarding via the API.

    Registered fresh so the assertion is isolated from any demo-user state other
    tests may have created in the shared database.
    """
    with make_client() as client:
        headers = _register_fresh_user(client, "onboarding-rec@example.com")
        response = client.get("/api/v1/recommendations", headers=headers)
        assert response.status_code == 200, response.text
        data = response.json()["data"]
        # No completed sessions yet, but the seeded catalog drives onboarding.
        assert data["source"] == SOURCE_ONBOARDING
        assert data["headline"]
        assert data["scenarios"], "onboarding must suggest at least one scenario"
        assert all(item["reason"] for item in data["scenarios"])
        assert all(item["reason"] for item in data["phrase_drills"])


def test_recommendations_require_auth() -> None:
    with make_client() as client:
        assert client.get("/api/v1/recommendations").status_code == 401


def test_post_session_recommendations_from_evidence() -> None:
    """After a completed, reported session the recommendations reflect evidence."""
    with make_client() as client:
        headers = _register_fresh_user(client, "post-session-rec@example.com")
        session_id = _new_session(client, headers)
        end = client.patch(f"/api/v1/practice/sessions/{session_id}/end", headers=headers)
        assert end.status_code == 200, end.text
        assert end.json()["data"]["status"] == "ready"

        # Inject a recurring grammar mistake so the evidence path has a signal.
        asyncio.run(_add_grammar_mistake(session_id))

        response = client.get("/api/v1/recommendations", headers=headers)
        assert response.status_code == 200, response.text
        data = response.json()["data"]
        assert data["source"] == SOURCE_EVIDENCE
        # The headline / review tasks call out the recurring grammar error.
        titles = " ".join(task["title"].lower() for task in data["review_tasks"])
        assert "grammar" in (data["headline"].lower() + " " + titles)
        assert all(task["reason"] for task in data["review_tasks"])


def test_snapshot_is_stable_until_evidence_changes() -> None:
    """Repeated calls reuse the same snapshot until evidence changes."""
    with make_client() as client:
        headers = _register_fresh_user(client, "stable-rec@example.com")
        user_id = asyncio.run(_lookup_user_id("stable-rec@example.com"))

        first = client.get("/api/v1/recommendations", headers=headers).json()["data"]
        second = client.get("/api/v1/recommendations", headers=headers).json()["data"]
        # Same evidence signature -> identical, stable snapshot reused.
        assert first["evidence_signature"] == second["evidence_signature"]
        assert first == second
        assert asyncio.run(_count_snapshots(user_id)) == 1

        # New evidence (a completed session) changes the signature and snapshot.
        session_id = _new_session(client, headers)
        client.patch(f"/api/v1/practice/sessions/{session_id}/end", headers=headers)
        third = client.get("/api/v1/recommendations", headers=headers).json()["data"]
        assert third["evidence_signature"] != first["evidence_signature"]
        assert asyncio.run(_count_snapshots(user_id)) == 2


def test_service_fallback_for_user_without_catalog(monkeypatch: Any) -> None:
    """With an empty scenario catalog the service degrades to the fallback.

    Models a no-provider/empty demo database: the user has no sessions and the
    catalog query returns nothing, so the deterministic fallback is persisted.
    """

    async def _no_scenarios(db: Any, user: Any) -> _Evidence:
        return _empty_evidence()

    monkeypatch.setattr(recommendations, "_load_evidence", _no_scenarios)

    with make_client() as client:
        headers = auth_headers(client)
        data = client.get("/api/v1/recommendations", headers=headers).json()["data"]
        assert data["source"] == SOURCE_FALLBACK
        assert data["scenarios"] and data["phrase_drills"]


# --- helpers ----------------------------------------------------------------


async def _lookup_user_id(email: str) -> str:
    from sqlalchemy import select

    async with AsyncSessionLocal() as db:
        user = (await db.execute(select(User).where(User.email == email))).scalars().first()
        assert user is not None
        return str(user.id)


async def _count_snapshots(user_id: str) -> int:
    from backend.app.db.models import RecommendationSnapshot
    from sqlalchemy import func, select

    async with AsyncSessionLocal() as db:
        value = await db.scalar(select(func.count()).select_from(RecommendationSnapshot).where(RecommendationSnapshot.user_id == user_id))
        return int(value or 0)


async def _add_grammar_mistake(session_id: str) -> None:
    from sqlalchemy import select

    async with AsyncSessionLocal() as db:
        report = (await db.execute(select(SessionReport).where(SessionReport.session_id == session_id))).scalars().first()
        assert report is not None
        user_id = report.user_id
        db.add_all(
            [
                Correction(
                    user_id=user_id,
                    session_id=session_id,
                    error_type="grammar",
                    severity=3,
                    original="I are happy",
                    corrected="I am happy",
                    better_expression="I'm really pleased",
                ),
                MistakeItem(user_id=user_id, category="grammar", original="I are happy", corrected="I am happy", status="new"),
            ]
        )
        await db.commit()


@pytest.mark.parametrize("source", [SOURCE_ONBOARDING, SOURCE_EVIDENCE, SOURCE_FALLBACK])
def test_source_constants_are_distinct(source: str) -> None:
    """Guards against an accidental duplicate source label."""
    assert source in {SOURCE_ONBOARDING, SOURCE_EVIDENCE, SOURCE_FALLBACK}
    assert len({SOURCE_ONBOARDING, SOURCE_EVIDENCE, SOURCE_FALLBACK}) == 3
