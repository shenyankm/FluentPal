from typing import Any

from fastapi import HTTPException, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import AudioAsset, AuditLog, ConversationTurn, PracticeSession, User
from backend.app.schemas import APIEnvelope


def envelope(data: Any = None, message: str = "ok") -> APIEnvelope:
    return APIEnvelope(data=data, message=message)


async def scalars_all(db: AsyncSession, stmt: Any) -> list[Any]:
    return list((await db.execute(stmt)).scalars().all())


async def scalar_first(db: AsyncSession, stmt: Any) -> Any | None:
    return (await db.execute(stmt)).scalars().first()


async def count_rows(db: AsyncSession, model: type[Any], *where: Any) -> int:
    stmt = select(func.count()).select_from(model)
    if where:
        stmt = stmt.where(*where)
    return int(await db.scalar(stmt) or 0)


async def ensure_session_owner(db: AsyncSession, session_id: str, user: User) -> PracticeSession:
    session = await db.get(PracticeSession, session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="session_not_found")
    if session.user_id != user.id and user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="session_forbidden")
    return session


async def ensure_audio_owner(db: AsyncSession, asset_id: str, user: User) -> AudioAsset:
    asset = await db.get(AudioAsset, asset_id)
    if asset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="audio_asset_not_found")
    if asset.user_id != user.id and user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="audio_asset_forbidden")
    return asset


async def next_turn_index(db: AsyncSession, session_id: str) -> int:
    value = await db.scalar(select(func.max(ConversationTurn.turn_index)).where(ConversationTurn.session_id == session_id))
    return int(value or 0) + 1


def serialize_many(items: list[Any], schema: type[BaseModel]) -> list[dict[str, Any]]:
    return [schema.model_validate(item).model_dump(mode="json") for item in items]


def add_audit(db: AsyncSession, actor: User | None, action: str, target_type: str | None = None, target_id: str | None = None, metadata: dict[str, Any] | None = None) -> None:
    db.add(
        AuditLog(
            actor_user_id=actor.id if actor else None,
            action=action,
            target_type=target_type,
            target_id=target_id,
            metadata_json=metadata or {},
        )
    )
