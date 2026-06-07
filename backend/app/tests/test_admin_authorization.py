from typing import Any

from backend.app.core.security import create_realtime_token
from backend.app.main import create_app
from fastapi.testclient import TestClient


def make_client() -> TestClient:
    return TestClient(create_app())


def auth_token(client: TestClient, email: str = "demo@example.com", password: str = "DemoPassword123!") -> str:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return str(response.json()["data"]["access_token"])


def auth_headers(client: TestClient, email: str = "demo@example.com", password: str = "DemoPassword123!") -> dict[str, str]:
    return {"Authorization": f"Bearer {auth_token(client, email, password)}"}


def scenario_payload(slug: str = "learner-auth-blocked") -> dict[str, Any]:
    return {
        "slug": slug,
        "title": "Learner Auth Blocked",
        "description": "Verify learners cannot mutate admin scenario data.",
        "level": "B1",
        "ai_role": "interviewer",
        "user_role": "candidate",
        "goals": ["practice concise answers"],
        "opening_message": "Please introduce yourself.",
        "is_active": True,
    }


def test_learner_gets_403_on_admin_read_endpoints() -> None:
    with make_client() as client:
        headers = auth_headers(client)

        for path in ["/api/v1/admin/analytics", "/api/v1/admin/settings", "/api/v1/admin/users"]:
            response = client.get(path, headers=headers)
            assert response.status_code == 403, response.text
            assert response.json()["detail"] == "admin_required"


def test_learner_gets_403_on_admin_write_endpoints() -> None:
    with make_client() as client:
        headers = auth_headers(client)

        create_scenario = client.post("/api/v1/admin/scenarios", headers=headers, json=scenario_payload())
        assert create_scenario.status_code == 403, create_scenario.text
        assert create_scenario.json()["detail"] == "admin_required"

        patch_settings = client.patch(
            "/api/v1/admin/settings?capability=report&model_name=qwen-plus",
            headers=headers,
        )
        assert patch_settings.status_code == 403, patch_settings.text
        assert patch_settings.json()["detail"] == "admin_required"


def test_missing_and_invalid_credentials_get_401_on_admin_rest() -> None:
    with make_client() as client:
        missing = client.get("/api/v1/admin/analytics")
        assert missing.status_code == 401, missing.text
        assert missing.json()["detail"] == "missing_token"

        invalid = client.patch(
            "/api/v1/admin/settings?capability=report&model_name=qwen-plus",
            headers={"Authorization": "Bearer not-a-jwt"},
        )
        assert invalid.status_code == 401, invalid.text
        assert invalid.json()["detail"] == "invalid_token"


def test_realtime_scoped_token_is_rejected_for_admin_rest() -> None:
    with make_client() as client:
        login = client.post("/api/v1/auth/login", json={"email": "admin@example.com", "password": "AdminPassword123!"})
        assert login.status_code == 200, login.text
        admin_id = str(login.json()["data"]["user"]["id"])
        realtime_token = create_realtime_token(admin_id, "admin")

        client.cookies.clear()
        response = client.get("/api/v1/admin/analytics", headers={"Authorization": f"Bearer {realtime_token}"})
        assert response.status_code == 401, response.text
        assert response.json()["detail"] == "invalid_token_scope"
