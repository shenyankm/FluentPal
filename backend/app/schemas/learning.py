from typing import Any

from pydantic import BaseModel, Field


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
    text: str
    reference_text: str | None = None
    duration_sec: float = 5.0
    pause_sec: float = 0.5


class RecommendationsOut(BaseModel):
    source: str
    signals: dict[str, int]
    items: list[dict[str, Any]]
    generated_at: str | None = None
