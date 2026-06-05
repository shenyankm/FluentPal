from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.deps import get_current_user
from backend.app.api.v1.common import add_audit, envelope, scalar_first
from backend.app.core.security import create_access_token, hash_password, verify_password
from backend.app.db.models import User, UserProfile, UserSettings
from backend.app.db.session import get_db
from backend.app.schemas import APIEnvelope, LoginIn, ProfileIn, RegisterIn, SettingsIn, TokenOut, UserOut

router = APIRouter()


@router.post("/auth/register", response_model=APIEnvelope)
async def register(payload: RegisterIn, db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    existing = await scalar_first(db, select(User).where(User.email == payload.email))
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="email_exists")
    user = User(email=payload.email, password_hash=hash_password(payload.password), display_name=payload.display_name)
    db.add(user)
    await db.flush()
    db.add(UserProfile(user_id=user.id, native_language=payload.native_language, target_level=payload.target_level))
    db.add(UserSettings(user_id=user.id))
    add_audit(db, user, "auth.register", "user", user.id)
    await db.commit()
    token = create_access_token(user.id, user.role)
    return envelope(TokenOut(access_token=token, user=UserOut.model_validate(user)).model_dump(mode="json"))


@router.post("/auth/login", response_model=APIEnvelope)
async def login(payload: LoginIn, db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    user = await scalar_first(db, select(User).where(User.email == payload.email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid_credentials")
    token = create_access_token(user.id, user.role)
    return envelope(TokenOut(access_token=token, user=UserOut.model_validate(user)).model_dump(mode="json"))


@router.post("/auth/refresh", response_model=APIEnvelope)
async def refresh(current_user: Annotated[User, Depends(get_current_user)]) -> APIEnvelope:
    token = create_access_token(current_user.id, current_user.role)
    return envelope(TokenOut(access_token=token, user=UserOut.model_validate(current_user)).model_dump(mode="json"))


@router.post("/auth/logout", response_model=APIEnvelope)
async def logout() -> APIEnvelope:
    return envelope({"logged_out": True})


@router.get("/me", response_model=APIEnvelope)
async def me(current_user: Annotated[User, Depends(get_current_user)]) -> APIEnvelope:
    return envelope(UserOut.model_validate(current_user).model_dump(mode="json"))


@router.patch("/me/profile", response_model=APIEnvelope)
async def update_profile(payload: ProfileIn, current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    profile = await scalar_first(db, select(UserProfile).where(UserProfile.user_id == current_user.id))
    if profile is None:
        profile = UserProfile(user_id=current_user.id)
    for key, value in payload.model_dump().items():
        setattr(profile, key, value)
    db.add(profile)
    await db.flush()
    add_audit(db, current_user, "user.profile.update", "user_profile", profile.id)
    await db.commit()
    return envelope(payload.model_dump())


@router.patch("/me/settings", response_model=APIEnvelope)
async def update_settings(payload: SettingsIn, current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    settings = await scalar_first(db, select(UserSettings).where(UserSettings.user_id == current_user.id))
    if settings is None:
        settings = UserSettings(user_id=current_user.id)
    for key, value in payload.model_dump().items():
        setattr(settings, key, value)
    db.add(settings)
    await db.flush()
    add_audit(db, current_user, "user.settings.update", "user_settings", settings.id)
    await db.commit()
    return envelope(payload.model_dump())
