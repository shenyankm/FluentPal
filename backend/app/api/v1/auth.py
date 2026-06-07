from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.deps import get_current_user
from backend.app.api.v1.common import add_audit, envelope, scalar_first
from backend.app.core.config import get_settings
from backend.app.core.security import (
    clear_session_cookies,
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    refresh_token_expiry,
    set_session_cookies,
    verify_password,
)
from backend.app.db.models import RefreshSession, User, UserProfile, UserSettings, utcnow
from backend.app.db.session import get_db
from backend.app.schemas import APIEnvelope, LoginIn, ProfileIn, RegisterIn, SettingsIn, TokenOut, UserOut

router = APIRouter()


def _as_aware(value: datetime) -> datetime:
    """Treat a stored naive timestamp (e.g. SQLite) as UTC for safe comparison."""
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


async def _issue_session(db: AsyncSession, response: Response, user: User, request: Request) -> str:
    """Create a refresh session row and set HttpOnly access/refresh cookies.

    Returns the access token so it can also be echoed in the response body for
    programmatic clients; browsers rely on the cookie and never read it.
    """
    access_token = create_access_token(user.id, user.role)
    refresh_token = generate_refresh_token()
    db.add(
        RefreshSession(
            user_id=user.id,
            token_hash=hash_refresh_token(refresh_token),
            expires_at=refresh_token_expiry(),
            user_agent=request.headers.get("user-agent"),
        )
    )
    set_session_cookies(response, access_token, refresh_token)
    return access_token


@router.post("/auth/register", response_model=APIEnvelope)
async def register(payload: RegisterIn, request: Request, response: Response, db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    existing = await scalar_first(db, select(User).where(User.email == payload.email))
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="email_exists")
    user = User(email=payload.email, password_hash=hash_password(payload.password), display_name=payload.display_name)
    db.add(user)
    await db.flush()
    db.add(UserProfile(user_id=user.id, native_language=payload.native_language, target_level=payload.target_level))
    db.add(UserSettings(user_id=user.id))
    add_audit(db, user, "auth.register", "user", user.id)
    access_token = await _issue_session(db, response, user, request)
    await db.commit()
    return envelope(TokenOut(access_token=access_token, user=UserOut.model_validate(user)).model_dump(mode="json"))


@router.post("/auth/login", response_model=APIEnvelope)
async def login(payload: LoginIn, request: Request, response: Response, db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    user = await scalar_first(db, select(User).where(User.email == payload.email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid_credentials")
    access_token = await _issue_session(db, response, user, request)
    add_audit(db, user, "auth.login", "user", user.id)
    await db.commit()
    return envelope(TokenOut(access_token=access_token, user=UserOut.model_validate(user)).model_dump(mode="json"))


@router.post("/auth/refresh", response_model=APIEnvelope)
async def refresh(request: Request, response: Response, db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    refresh_cookie = request.cookies.get(get_settings().refresh_cookie_name)
    if not refresh_cookie:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="missing_refresh_token")
    token_hash = hash_refresh_token(refresh_cookie)
    session = await scalar_first(db, select(RefreshSession).where(RefreshSession.token_hash == token_hash))
    now = utcnow()
    if session is None or session.revoked_at is not None or _as_aware(session.expires_at) <= now:
        clear_session_cookies(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid_refresh_token")
    user = await db.get(User, session.user_id)
    if user is None or user.status != "active":
        clear_session_cookies(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="user_not_found")
    # Rotate atomically: claim the presented refresh token with a single
    # conditional UPDATE before issuing anything new. Concurrent /auth/refresh
    # calls with the same cookie race on this statement; exactly one affects a
    # row (revoked_at was NULL), and the loser sees rowcount 0 and is rejected.
    # This is one atomic SQL statement on both PostgreSQL and SQLite, so no
    # explicit row-level lock is required.
    new_refresh = generate_refresh_token()
    rotated = RefreshSession(
        user_id=user.id,
        token_hash=hash_refresh_token(new_refresh),
        expires_at=refresh_token_expiry(),
        user_agent=request.headers.get("user-agent"),
    )
    db.add(rotated)
    await db.flush()
    claim = await db.execute(update(RefreshSession).where(RefreshSession.token_hash == token_hash, RefreshSession.revoked_at.is_(None)).values(revoked_at=now, rotated_to=rotated.id))
    if claim.rowcount != 1:
        # Another concurrent request already rotated this token. Roll back the
        # new session we staged and reject the loser without re-issuing cookies.
        await db.rollback()
        clear_session_cookies(response)
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="refresh_token_already_rotated")
    new_access = create_access_token(user.id, user.role)
    set_session_cookies(response, new_access, new_refresh)
    add_audit(db, user, "auth.refresh", "refresh_session", rotated.id)
    await db.commit()
    return envelope(TokenOut(access_token=new_access, user=UserOut.model_validate(user)).model_dump(mode="json"))


@router.post("/auth/logout", response_model=APIEnvelope)
async def logout(request: Request, response: Response, db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    refresh_cookie = request.cookies.get(get_settings().refresh_cookie_name)
    if refresh_cookie:
        session = await scalar_first(db, select(RefreshSession).where(RefreshSession.token_hash == hash_refresh_token(refresh_cookie)))
        if session is not None and session.revoked_at is None:
            session.revoked_at = utcnow()
            add_audit(db, None, "auth.logout", "refresh_session", session.id)
            await db.commit()
    clear_session_cookies(response)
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
