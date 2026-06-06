import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any, cast

import jwt
from fastapi import Response
from passlib.context import CryptContext

from backend.app.core.config import Settings, get_settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return str(pwd_context.hash(password))


def verify_password(password: str, password_hash: str) -> bool:
    return bool(pwd_context.verify(password, password_hash))


def create_access_token(subject: str, role: str = "user", scope: str = "session") -> str:
    settings = get_settings()
    expires_at = datetime.now(UTC) + timedelta(minutes=settings.access_token_expire_minutes)
    payload: dict[str, Any] = {"sub": subject, "role": role, "scope": scope, "exp": expires_at}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def create_realtime_token(subject: str, role: str = "user", expires_minutes: int = 10) -> str:
    """Issue a short-lived, WebSocket-scoped access token.

    The realtime/WebSocket flow uses this instead of a long-lived browser token or a
    direct provider key, so a leaked value expires quickly and grants no API access.
    """
    settings = get_settings()
    expires_at = datetime.now(UTC) + timedelta(minutes=expires_minutes)
    payload: dict[str, Any] = {"sub": subject, "role": role, "scope": "realtime", "exp": expires_at}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    return cast(
        dict[str, Any],
        jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]),
    )


def generate_refresh_token() -> str:
    """Create an opaque, high-entropy refresh token (stored hashed server-side)."""
    return secrets.token_urlsafe(48)


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def refresh_token_expiry() -> datetime:
    return datetime.now(UTC) + timedelta(days=get_settings().refresh_token_expire_days)


def _cookie_kwargs(settings: Settings) -> dict[str, Any]:
    kwargs: dict[str, Any] = {
        "httponly": True,
        "secure": settings.session_cookie_secure,
        "samesite": settings.session_cookie_samesite,
        "path": "/",
    }
    if settings.session_cookie_domain:
        kwargs["domain"] = settings.session_cookie_domain
    return kwargs


def set_session_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    settings = get_settings()
    base = _cookie_kwargs(settings)
    response.set_cookie(
        settings.session_cookie_name,
        access_token,
        max_age=settings.access_token_expire_minutes * 60,
        **base,
    )
    response.set_cookie(
        settings.refresh_cookie_name,
        refresh_token,
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        **base,
    )


def clear_session_cookies(response: Response) -> None:
    settings = get_settings()
    base = _cookie_kwargs(settings)
    base.pop("max_age", None)
    response.delete_cookie(settings.session_cookie_name, path="/", domain=settings.session_cookie_domain)
    response.delete_cookie(settings.refresh_cookie_name, path="/", domain=settings.session_cookie_domain)
