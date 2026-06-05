from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: EmailStr
    display_name: str
    role: str
    status: str


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    display_name: str = Field(min_length=1, max_length=120)
    native_language: str = "zh-CN"
    target_level: str = "B1"


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ProfileIn(BaseModel):
    native_language: str = "zh-CN"
    target_level: str = "B1"
    goals: list[str] = Field(default_factory=list)
    industry: str | None = None
    accent_preference: str = "neutral"
    daily_minutes_goal: int = 20


class SettingsIn(BaseModel):
    save_audio: bool = True
    correction_mode: str = "after_turn"
    preferred_voice: str = "default_female"
    ui_language: str = "zh-CN"
