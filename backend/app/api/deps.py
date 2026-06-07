from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.config import get_settings
from backend.app.core.security import decode_access_token
from backend.app.db.models import User
from backend.app.db.session import get_db

bearer = HTTPBearer(auto_error=False)


def _extract_access_token(request: Request, credentials: HTTPAuthorizationCredentials | None) -> str | None:
    """Prefer the HttpOnly session cookie, then fall back to a bearer header.

    Cookie-based sessions are the primary credential; the bearer fallback keeps
    programmatic clients and tests working during the migration.
    """
    cookie_token = request.cookies.get(get_settings().session_cookie_name)
    if cookie_token:
        return cookie_token
    if credentials is not None:
        return credentials.credentials
    return None


async def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    token = _extract_access_token(request, credentials)
    if token is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="missing_token")
    try:
        payload = decode_access_token(token)
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid_token") from exc
    # REST endpoints only accept session-scoped tokens. Realtime-scoped tokens are
    # minted for the WebSocket handshake and must never grant REST API access.
    if payload.get("scope") != "session":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid_token_scope")
    user = await db.get(User, payload.get("sub"))
    if user is None or user.status != "active":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="user_not_found")
    return user


def require_admin(user: Annotated[User, Depends(get_current_user)]) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="admin_required")
    return user
