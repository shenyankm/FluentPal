from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.models.common import TimestampMixin, new_id
from backend.app.db.session import Base


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    display_name: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(20), default="user")
    status: Mapped[str] = mapped_column(String(20), default="active")

    profile: Mapped["UserProfile"] = relationship(back_populates="user", cascade="all,delete-orphan", uselist=False)
    settings: Mapped["UserSettings"] = relationship(back_populates="user", cascade="all,delete-orphan", uselist=False)


class UserProfile(Base, TimestampMixin):
    __tablename__ = "user_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    native_language: Mapped[str] = mapped_column(String(40), default="zh-CN")
    target_level: Mapped[str] = mapped_column(String(10), default="B1")
    goals: Mapped[list[str]] = mapped_column(JSON, default=list)
    industry: Mapped[str | None] = mapped_column(String(120), nullable=True)
    accent_preference: Mapped[str] = mapped_column(String(40), default="neutral")
    daily_minutes_goal: Mapped[int] = mapped_column(Integer, default=20)

    user: Mapped[User] = relationship(back_populates="profile")


class UserSettings(Base, TimestampMixin):
    __tablename__ = "user_settings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    save_audio: Mapped[bool] = mapped_column(Boolean, default=True)
    correction_mode: Mapped[str] = mapped_column(String(30), default="after_turn")
    preferred_voice: Mapped[str] = mapped_column(String(60), default="default_female")
    ui_language: Mapped[str] = mapped_column(String(20), default="zh-CN")

    user: Mapped[User] = relationship(back_populates="settings")
