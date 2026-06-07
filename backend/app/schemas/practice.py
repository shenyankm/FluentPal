from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class PracticeSessionIn(BaseModel):
    scenario_id: str
    level: str = "B1"
    duration_sec: int = 600
    correction_mode: str = "after_turn"
    coach_voice: str = "default_female"
    ai_role: str = "English coach"
    user_role: str = "learner"
    learning_goals: list[str] = Field(default_factory=list)


class PracticeSessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    scenario_id: str | None
    status: str
    level: str
    duration_sec: int
    correction_mode: str
    coach_voice: str
    ai_role: str
    user_role: str
    learning_goals: list[str]
    created_at: datetime
    started_at: datetime | None
    ended_at: datetime | None


class CreateSessionOut(BaseModel):
    session: PracticeSessionOut
    ws_url: str
    client_session_token: str
    audio_format: str = "webm-opus"


class RealtimeTokenOut(BaseModel):
    client_session_token: str
    token_type: str = "bearer"
    expires_in_sec: int
    ws_base_url: str
    provider: str = "aliyun_bailian"
    direct_provider_key_available: bool = False


class TurnIn(BaseModel):
    speaker: str
    text: str
    latency_ms: int | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class TurnOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    turn_index: int
    speaker: str
    text: str
    latency_ms: int | None
    created_at: datetime


class CorrectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    turn_id: str | None
    error_type: str
    severity: int
    original: str
    corrected: str
    better_expression: str
    explanation_zh: str
    practice_sentence: str
    should_interrupt: bool
    status: str


class ReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    status: str
    error: str | None = None
    overall_score: float
    cefr_estimate: str
    dimension_scores: dict[str, float]
    summary_zh: str
    summary_en: str
    strengths: list[str]
    weaknesses: list[str]
    top_corrections: list[dict[str, Any]]
    recommended_phrases: list[str]
    next_actions: list[str]
    rubric_id: str | None = None
    rubric_dimension_scores: list[dict[str, Any]] = Field(default_factory=list)
    goal_completions: list[dict[str, Any]] = Field(default_factory=list)
    phrase_usage: list[dict[str, Any]] = Field(default_factory=list)


class AudioAssetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    session_id: str | None
    storage_provider: str
    object_key: str
    signed_url: str | None
    duration_sec: float | None
    mime_type: str
    created_at: datetime


class RealtimeEvent(BaseModel):
    type: str
    payload: dict[str, Any] = Field(default_factory=dict)
