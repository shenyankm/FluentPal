from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.db.models.common import TimestampMixin, new_id
from backend.app.db.session import Base


class MistakeItem(Base, TimestampMixin):
    __tablename__ = "mistake_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    correction_id: Mapped[str | None] = mapped_column(ForeignKey("corrections.id", ondelete="SET NULL"), nullable=True)
    category: Mapped[str] = mapped_column(String(40))
    original: Mapped[str] = mapped_column(Text)
    corrected: Mapped[str] = mapped_column(Text)
    note: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(30), default="new")
    next_review_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class VocabularyItem(Base, TimestampMixin):
    __tablename__ = "vocabulary_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    scenario_id: Mapped[str | None] = mapped_column(ForeignKey("scenarios.id", ondelete="SET NULL"), nullable=True)
    phrase: Mapped[str] = mapped_column(Text)
    translation: Mapped[str] = mapped_column(Text, default="")
    example_sentence: Mapped[str] = mapped_column(Text, default="")
    mastery: Mapped[int] = mapped_column(Integer, default=0)
    next_review_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ReviewTask(Base, TimestampMixin):
    __tablename__ = "review_tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    task_type: Mapped[str] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(160))
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="pending")
    payload: Mapped[dict] = mapped_column(JSON, default=dict)


class LearningPath(Base, TimestampMixin):
    __tablename__ = "learning_paths"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    current_step: Mapped[int] = mapped_column(Integer, default=1)
    plan: Mapped[list[dict]] = mapped_column(JSON, default=list)


class DailyTask(Base, TimestampMixin):
    __tablename__ = "daily_tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    task_type: Mapped[str] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(30), default="pending")
    points: Mapped[int] = mapped_column(Integer, default=10)


class RecommendationSnapshot(Base, TimestampMixin):
    """Persisted snapshot of adaptive next-step recommendations for a user.

    Recommendations are derived from completed-session evidence (reports,
    corrections, mistakes, vocabulary, daily tasks) plus the user's profile
    goals. Persisting a snapshot keeps the dashboard stable and explainable:
    the same recommendations are shown until the evidence changes enough to
    regenerate them, and each item carries a ``reason`` so the suggestion is
    auditable rather than opaque.

    ``source`` records how the snapshot was produced (``evidence`` from real
    practice data, ``onboarding`` for brand-new users, or ``fallback`` for the
    deterministic no-provider default) so operators can distinguish them.
    """

    __tablename__ = "recommendation_snapshots"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    source: Mapped[str] = mapped_column(String(30), default="evidence")
    evidence_signature: Mapped[str] = mapped_column(String(64), default="")
    headline: Mapped[str] = mapped_column(String(200), default="")
    scenarios: Mapped[list[dict]] = mapped_column(JSON, default=list)
    phrase_drills: Mapped[list[dict]] = mapped_column(JSON, default=list)
    review_tasks: Mapped[list[dict]] = mapped_column(JSON, default=list)
