"""Tests for the audio-driven pronunciation assessment path.

Covers the text-heuristic fallback (no provider configured) and the
provider-response parsing boundary, plus the API persistence and report
integration.
"""

import os
from pathlib import Path
from unittest.mock import patch

DEFAULT_TEST_DATABASE_URL = "sqlite:///./test_pronunciation.db"
os.environ.setdefault("DATABASE_URL", DEFAULT_TEST_DATABASE_URL)
os.environ["JWT_SECRET"] = "test-secret"
for key in [
    "DASHSCOPE_API_KEY",
    "ALIYUN_OSS_ENDPOINT",
    "ALIYUN_OSS_BUCKET",
    "ALIYUN_OSS_ACCESS_KEY_ID",
    "ALIYUN_OSS_ACCESS_KEY_SECRET",
]:
    os.environ[key] = ""

from backend.app.main import create_app  # noqa: E402
from backend.app.services.pronunciation import fallback_assessment, parse_provider_response  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

DB_PATH = Path("test_pronunciation.db")
if os.environ["DATABASE_URL"] == DEFAULT_TEST_DATABASE_URL and DB_PATH.exists():
    DB_PATH.unlink()


def make_client() -> TestClient:
    return TestClient(create_app())


def auth_headers(client: TestClient, email: str = "demo@example.com", password: str = "DemoPassword123!") -> dict[str, str]:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['data']['access_token']}"}


def test_fallback_assessment_returns_full_metrics() -> None:
    metrics = fallback_assessment(
        "I am working on improving my spoken English.",
        reference_text="I am working on improving my spoken English.",
    )
    for key in ("speech_rate_wpm", "pause_ratio", "filler_count", "repetition_count", "completeness", "intelligibility", "score", "feedback", "transcript"):
        assert key in metrics
    assert metrics["score"] > 50
    assert metrics["completeness"] == 1.0


def test_parse_provider_response_overrides_and_clamps() -> None:
    response = {
        "transcript": "I am working on improving my spoken English",
        "duration_sec": 6.0,
        "pause_sec": 0.3,
        "speech_rate_wpm": 142.0,
        "pause_ratio": 1.4,  # out of range -> clamps to 1.0
        "filler_count": "2",  # coerced from string
        "repetition_count": 1,
        "completeness": 0.91,
        "intelligibility": 0.88,
        "pronunciation_score": 87.4,
        "feedback": {"clarity": "Clear and confident"},
    }
    metrics = parse_provider_response(response, text="ignored", reference_text="I am working on improving my spoken English")
    assert metrics["speech_rate_wpm"] == 142.0
    assert metrics["pause_ratio"] == 1.0
    assert metrics["filler_count"] == 2
    assert metrics["completeness"] == 0.91
    assert metrics["intelligibility"] == 0.88
    assert metrics["score"] == 87.4
    assert metrics["feedback"]["clarity"] == "Clear and confident"
    assert metrics["transcript"] == "I am working on improving my spoken English"


def test_parse_provider_response_reads_chat_completions_shape() -> None:
    # Sanitized sample observed from DashScope qwen3-omni-flash chat/completions
    # (OpenAI-compatible) with an input_audio base64 message.
    response = {
        "choices": [
            {
                "message": {"content": "I am working on improving my spoken English", "role": "assistant"},
                "finish_reason": "stop",
                "index": 0,
            }
        ],
        "object": "chat.completion",
        "usage": {"prompt_tokens": 45, "completion_tokens": 9, "total_tokens": 54},
        "model": "qwen3-omni-flash",
        "id": "chatcmpl-sanitized",
    }
    metrics = parse_provider_response(response, text="", reference_text="I am working on improving my spoken English")
    assert metrics["transcript"] == "I am working on improving my spoken English"
    assert 0 <= metrics["score"] <= 100
    assert metrics["completeness"] == 1.0


def test_parse_provider_response_empty_choices_falls_back_to_text() -> None:
    # Empty transcription (e.g. a non-speech tone) must not raise; the supplied
    # text is used so the record still stores something meaningful.
    response = {
        "choices": [{"message": {"content": "", "role": "assistant"}, "finish_reason": "stop", "index": 0}],
        "model": "qwen3-omni-flash",
    }
    metrics = parse_provider_response(response, text="hello world", reference_text=None)
    assert metrics["transcript"] == "hello world"


def test_parse_provider_response_tolerates_empty_payload() -> None:
    metrics = parse_provider_response({}, text="hello world", reference_text=None)
    assert metrics["transcript"] == "hello world"
    assert 0 <= metrics["score"] <= 100


def test_assess_text_path_persists_record() -> None:
    with make_client() as client:
        headers = auth_headers(client)
        response = client.post(
            "/api/v1/pronunciation/assess",
            headers=headers,
            json={"text": "I am working on improving my spoken English.", "reference_text": "I am working on improving my spoken English."},
        )
        assert response.status_code == 200, response.text
        data = response.json()["data"]
        assert data["source"] == "text"
        assert data["provider"] is None
        assert data["score"] > 50

        listed = client.get("/api/v1/pronunciation/assessments", headers=headers)
        assert listed.status_code == 200, listed.text
        assert any(item["id"] == data["id"] for item in listed.json()["data"])


def test_assess_audio_asset_uses_fallback_without_provider() -> None:
    with make_client() as client:
        headers = auth_headers(client)
        scenarios = client.get("/api/v1/scenarios").json()["data"]
        session = client.post(
            "/api/v1/practice/sessions",
            headers=headers,
            json={
                "scenario_id": scenarios[0]["id"],
                "level": "B1",
                "duration_sec": 600,
                "correction_mode": "after_turn",
                "coach_voice": "default_female",
                "ai_role": "coach",
                "user_role": "learner",
                "learning_goals": ["fluency"],
            },
        ).json()["data"]["session"]
        audio = client.post(
            f"/api/v1/practice/sessions/{session['id']}/audio-assets",
            headers=headers,
            files={"file": ("turn.webm", b"fake-audio-bytes", "audio/webm")},
            data={"duration_sec": "2.5"},
        ).json()["data"]

        response = client.post(
            "/api/v1/pronunciation/assess",
            headers=headers,
            json={
                "text": "I am working on improving my spoken English.",
                "reference_text": "I am working on improving my spoken English.",
                "session_id": session["id"],
                "audio_asset_id": audio["id"],
            },
        )
        assert response.status_code == 200, response.text
        data = response.json()["data"]
        # No provider key configured in tests -> fallback while still linking the audio asset.
        assert data["source"] == "provider_fallback"
        assert data["audio_asset_id"] == audio["id"]
        assert data["session_id"] == session["id"]

        report = client.patch(f"/api/v1/practice/sessions/{session['id']}/end", headers=headers)
        assert report.status_code == 200, report.text
        assert "pronunciation" in report.json()["data"]["dimension_scores"]


def test_assess_rejects_unreadable_requested_audio() -> None:
    # The caller requested an audio asset and the provider is configured, but its
    # stored bytes cannot be read (missing/corrupt local or OSS object). This must
    # surface as a 422 instead of silently persisting a "provider_fallback" record
    # falsely tied to audio evidence that was never read.
    with make_client() as client:
        headers = auth_headers(client)
        scenarios = client.get("/api/v1/scenarios").json()["data"]
        session = client.post(
            "/api/v1/practice/sessions",
            headers=headers,
            json={
                "scenario_id": scenarios[0]["id"],
                "level": "B1",
                "duration_sec": 600,
                "correction_mode": "after_turn",
                "coach_voice": "default_female",
                "ai_role": "coach",
                "user_role": "learner",
                "learning_goals": ["fluency"],
            },
        ).json()["data"]["session"]
        audio = client.post(
            f"/api/v1/practice/sessions/{session['id']}/audio-assets",
            headers=headers,
            files={"file": ("turn.webm", b"fake-audio-bytes", "audio/webm")},
            data={"duration_sec": "2.5"},
        ).json()["data"]

        with patch("backend.app.api.v1.learning.SpeechAssessmentClient.available", new=True), patch("backend.app.api.v1.learning.StorageService.read_bytes", return_value=None):
            response = client.post(
                "/api/v1/pronunciation/assess",
                headers=headers,
                json={
                    "text": "I am working on improving my spoken English.",
                    "reference_text": "I am working on improving my spoken English.",
                    "session_id": session["id"],
                    "audio_asset_id": audio["id"],
                },
            )
        assert response.status_code == 422, response.text
        assert response.json()["detail"] == "audio_asset_unreadable"

        # No assessment record should have been persisted for the failed request.
        listed = client.get("/api/v1/pronunciation/assessments", headers=headers).json()["data"]
        assert all(item["audio_asset_id"] != audio["id"] for item in listed)


def test_assess_rejects_audio_asset_from_other_session() -> None:
    with make_client() as client:
        headers = auth_headers(client)
        scenarios = client.get("/api/v1/scenarios").json()["data"]
        session_payload = {
            "scenario_id": scenarios[0]["id"],
            "level": "B1",
            "duration_sec": 600,
            "correction_mode": "after_turn",
            "coach_voice": "default_female",
            "ai_role": "coach",
            "user_role": "learner",
            "learning_goals": ["fluency"],
        }
        session_a = client.post("/api/v1/practice/sessions", headers=headers, json=session_payload).json()["data"]["session"]
        session_b = client.post("/api/v1/practice/sessions", headers=headers, json=session_payload).json()["data"]["session"]

        # Audio asset belongs to session A, both owned by the same user.
        audio = client.post(
            f"/api/v1/practice/sessions/{session_a['id']}/audio-assets",
            headers=headers,
            files={"file": ("turn.webm", b"fake-audio-bytes", "audio/webm")},
            data={"duration_sec": "2.5"},
        ).json()["data"]

        # Attaching session A's asset to session B's assessment must be rejected.
        response = client.post(
            "/api/v1/pronunciation/assess",
            headers=headers,
            json={
                "text": "I am working on improving my spoken English.",
                "reference_text": "I am working on improving my spoken English.",
                "session_id": session_b["id"],
                "audio_asset_id": audio["id"],
            },
        )
        assert response.status_code == 400, response.text
        assert response.json()["detail"] == "audio_asset_session_mismatch"
