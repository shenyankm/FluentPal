from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.db.models.common import TimestampMixin, new_id
from backend.app.db.session import Base


class PracticeSession(Base, TimestampMixin):
    __tablename__ = "practice_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    scenario_id: Mapped[str | None] = mapped_column(ForeignKey("scenarios.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="created")
    level: Mapped[str] = mapped_column(String(10), default="B1")
    duration_sec: Mapped[int] = mapped_column(Integer, default=600)
    correction_mode: Mapped[str] = mapped_column(String(30), default="after_turn")
    coach_voice: Mapped[str] = mapped_column(String(60), default="default_female")
    ai_role: Mapped[str] = mapped_column(String(120), default="English coach")
    user_role: Mapped[str] = mapped_column(String(120), default="learner")
    learning_goals: Mapped[list[str]] = mapped_column(JSON, default=list)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ConversationTurn(Base, TimestampMixin):
    __tablename__ = "conversation_turns"
    __table_args__ = (UniqueConstraint("session_id", "turn_index"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    session_id: Mapped[str] = mapped_column(ForeignKey("practice_sessions.id", ondelete="CASCADE"), index=True)
    turn_index: Mapped[int] = mapped_column(Integer)
    speaker: Mapped[str] = mapped_column(String(20))
    text: Mapped[str] = mapped_column(Text)
    audio_asset_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    metadata_json: Mapped[dict] = mapped_column("metadata", JSON, default=dict)


class TranscriptSegment(Base, TimestampMixin):
    __tablename__ = "transcript_segments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    session_id: Mapped[str] = mapped_column(ForeignKey("practice_sessions.id", ondelete="CASCADE"), index=True)
    turn_id: Mapped[str | None] = mapped_column(ForeignKey("conversation_turns.id", ondelete="CASCADE"), nullable=True, index=True)
    speaker: Mapped[str] = mapped_column(String(20))
    text: Mapped[str] = mapped_column(Text)
    start_ms: Mapped[int] = mapped_column(Integer, default=0)
    end_ms: Mapped[int] = mapped_column(Integer, default=0)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)


class Correction(Base, TimestampMixin):
    __tablename__ = "corrections"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("practice_sessions.id", ondelete="CASCADE"), index=True)
    turn_id: Mapped[str | None] = mapped_column(ForeignKey("conversation_turns.id", ondelete="SET NULL"), nullable=True)
    error_type: Mapped[str] = mapped_column(String(40))
    severity: Mapped[int] = mapped_column(Integer, default=1)
    original: Mapped[str] = mapped_column(Text)
    corrected: Mapped[str] = mapped_column(Text)
    better_expression: Mapped[str] = mapped_column(Text, default="")
    explanation_zh: Mapped[str] = mapped_column(Text, default="")
    practice_sentence: Mapped[str] = mapped_column(Text, default="")
    should_interrupt: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(30), default="open")


class PronunciationAssessment(Base, TimestampMixin):
    __tablename__ = "pronunciation_assessments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    session_id: Mapped[str | None] = mapped_column(ForeignKey("practice_sessions.id", ondelete="CASCADE"), nullable=True)
    audio_asset_id: Mapped[str | None] = mapped_column(ForeignKey("audio_assets.id", ondelete="SET NULL"), nullable=True)
    source: Mapped[str] = mapped_column(String(20), default="text")
    provider: Mapped[str | None] = mapped_column(String(40), nullable=True)
    text: Mapped[str] = mapped_column(Text)
    reference_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    speech_rate_wpm: Mapped[float] = mapped_column(Float, default=0)
    pause_ratio: Mapped[float] = mapped_column(Float, default=0)
    filler_count: Mapped[int] = mapped_column(Integer, default=0)
    repetition_count: Mapped[int] = mapped_column(Integer, default=0)
    completeness: Mapped[float] = mapped_column(Float, default=0)
    intelligibility: Mapped[float] = mapped_column(Float, default=0)
    score: Mapped[float] = mapped_column(Float, default=0)
    feedback: Mapped[dict] = mapped_column(JSON, default=dict)


class SessionReport(Base, TimestampMixin):
    __tablename__ = "session_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("practice_sessions.id", ondelete="CASCADE"), unique=True)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    overall_score: Mapped[float] = mapped_column(Float, default=0.0)
    cefr_estimate: Mapped[str] = mapped_column(String(10), default="")
    dimension_scores: Mapped[dict] = mapped_column(JSON, default=dict)
    summary_zh: Mapped[str] = mapped_column(Text, default="")
    summary_en: Mapped[str] = mapped_column(Text, default="")
    strengths: Mapped[list[str]] = mapped_column(JSON, default=list)
    weaknesses: Mapped[list[str]] = mapped_column(JSON, default=list)
    top_corrections: Mapped[list[dict]] = mapped_column(JSON, default=list)
    recommended_phrases: Mapped[list[str]] = mapped_column(JSON, default=list)
    next_actions: Mapped[list[str]] = mapped_column(JSON, default=list)
    # Rubric-aware scoring (#22). ``rubric_id`` records which scenario rubric was
    # applied (``None`` when the generic fallback ran). The JSON columns hold the
    # per-dimension scores with evidence, goal completion statuses, and target
    # phrase usage so the report reflects the scenario instead of generic scores.
    rubric_id: Mapped[str | None] = mapped_column(ForeignKey("rubrics.id", ondelete="SET NULL"), nullable=True)
    rubric_dimension_scores: Mapped[list[dict]] = mapped_column(JSON, default=list)
    goal_completions: Mapped[list[dict]] = mapped_column(JSON, default=list)
    phrase_usage: Mapped[list[dict]] = mapped_column(JSON, default=list)


class AudioAsset(Base, TimestampMixin):
    __tablename__ = "audio_assets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    session_id: Mapped[str | None] = mapped_column(ForeignKey("practice_sessions.id", ondelete="CASCADE"), nullable=True)
    storage_provider: Mapped[str] = mapped_column(String(30), default="local")
    object_key: Mapped[str] = mapped_column(Text)
    signed_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_sec: Mapped[float | None] = mapped_column(Float, nullable=True)
    mime_type: Mapped[str] = mapped_column(String(80), default="audio/webm")
