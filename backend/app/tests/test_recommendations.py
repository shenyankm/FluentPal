"""Tests for adaptive learning recommendations.

Covers the new-user onboarding path, the post-session evidence path, and the
no-provider fallback path. The default test settings supply no provider key, so
the session report uses deterministic fallback data and recommendations stay
reproducible.
"""

from typing import Any

from backend.app.tests.test_api import auth_headers, make_client
from fastapi.testclient import TestClient


def _recommendations(client: TestClient, headers: dict[str, str]) -> dict[str, Any]:
    response = client.get("/api/v1/recommendations", headers=headers)
    assert response.status_code == 200, response.text
    return dict(response.json()["data"])


def _register(client: TestClient, email: str) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "FreshPassword123!", "display_name": "Fresh Learner", "target_level": "B1"},
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['data']['access_token']}"}


def test_new_user_gets_onboarding_recommendations() -> None:
    with make_client() as client:
        headers = _register(client, "onboarding-recs@example.com")
        data = _recommendations(client, headers)

        assert data["source"] == "onboarding"
        assert data["signals"]["completed_sessions"] == 0
        assert data["items"], "onboarding should still produce useful items"
        kinds = {item["kind"] for item in data["items"]}
        assert "scenario" in kinds
        assert "review_task" in kinds
        for item in data["items"]:
            assert item["reason"], "every recommendation must carry a reason"
            assert item["key"], "every recommendation must carry a stable key"


def test_post_session_recommendations_use_evidence() -> None:
    with make_client() as client:
        headers = auth_headers(client)
        scenarios = client.get("/api/v1/scenarios").json()["data"]
        session_response = client.post(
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
        assert session_response.status_code == 200, session_response.text
        session_id = session_response.json()["data"]["session"]["id"]

        end = client.patch(f"/api/v1/practice/sessions/{session_id}/end", headers=headers)
        assert end.status_code == 200, end.text

        data = _recommendations(client, headers)
        assert data["source"] == "evidence"
        assert data["signals"]["completed_sessions"] >= 1
        assert data["signals"]["reports"] >= 1

        # The fallback report's weakest dimension is fluency, which the reason cites.
        scenario_items = [item for item in data["items"] if item["kind"] == "scenario"]
        assert scenario_items, "evidence recommendations should include a next scenario"
        assert any("fluency" in item["reason"] for item in scenario_items)

        # Recommended phrases from the report should surface as phrase drills.
        phrase_items = [item for item in data["items"] if item["kind"] == "phrase_drill"]
        assert phrase_items, "evidence recommendations should include phrase drills"


def test_refresh_is_stable_with_no_provider() -> None:
    with make_client() as client:
        headers = _register(client, "fresh-recs@example.com")

        first = client.post("/api/v1/recommendations/refresh", headers=headers)
        assert first.status_code == 200, first.text
        second = client.post("/api/v1/recommendations/refresh", headers=headers)
        assert second.status_code == 200, second.text

        first_keys = [item["key"] for item in first.json()["data"]["items"]]
        second_keys = [item["key"] for item in second.json()["data"]["items"]]
        assert first_keys == second_keys, "fallback recommendations must be deterministic"
        # A brand-new account with no provider configured falls back to onboarding.
        assert first.json()["data"]["source"] == "onboarding"
