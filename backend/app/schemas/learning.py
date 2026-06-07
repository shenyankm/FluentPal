from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class VocabularyIn(BaseModel):
    phrase: str
    translation: str = ""
    example_sentence: str = ""
    scenario_id: str | None = None


class FeedbackIn(BaseModel):
    session_id: str | None = None
    turn_id: str | None = None
    feedback_type: str
    rating: int | None = Field(default=None, ge=1, le=5)
    comment: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)


class PronunciationIn(BaseModel):
    text: str = ""
    reference_text: str | None = None
    duration_sec: float = 5.0
    pause_sec: float = 0.5
    session_id: str | None = None
    audio_asset_id: str | None = None


class RecommendedScenarioOut(BaseModel):
    scenario_id: str | None = None
    slug: str
    title: str
    level: str
    reason: str


class PhraseDrillOut(BaseModel):
    phrase: str
    reason: str


class ReviewSuggestionOut(BaseModel):
    kind: str
    title: str
    reason: str


class RecommendationOut(BaseModel):
    source: str
    headline: str
    evidence_signature: str
    scenarios: list[RecommendedScenarioOut] = Field(default_factory=list)
    phrase_drills: list[PhraseDrillOut] = Field(default_factory=list)
    review_tasks: list[ReviewSuggestionOut] = Field(default_factory=list)


class PronunciationAssessmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    session_id: str | None
    audio_asset_id: str | None
    source: str
    provider: str | None
    text: str
    reference_text: str | None
    speech_rate_wpm: float
    pause_ratio: float
    filler_count: int
    repetition_count: int
    completeness: float
    intelligibility: float
    score: float
    feedback: dict[str, Any]
    created_at: datetime
