import asyncio
from collections.abc import AsyncGenerator
from typing import Any

import structlog
from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from backend.app.core.config import get_settings
from backend.app.core.event_loop import assert_compatible_event_loop, configure_windows_event_loop_policy

configure_windows_event_loop_policy()

logger = structlog.get_logger(__name__)


class Base(DeclarativeBase):
    pass


def _async_database_url() -> str:
    url = get_settings().database_url
    if url.startswith("sqlite+aiosqlite://") or url.startswith("postgresql+psycopg://"):
        return url
    if url.startswith("sqlite://"):
        return url.replace("sqlite://", "sqlite+aiosqlite://", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


engine = create_async_engine(_async_database_url(), future=True, pool_pre_ping=True)
AsyncSessionLocal = async_sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as db:
        yield db


def _run_migrations_sync() -> None:
    """Apply Alembic migrations up to head.

    The schema is owned by reviewed Alembic revisions, not runtime metadata
    creation. This keeps local/dev startup runnable while using the same
    migrations that production applies through ``alembic upgrade head``.
    """
    from pathlib import Path

    from alembic import command
    from alembic.config import Config

    backend_root = Path(__file__).resolve().parents[2]
    alembic_cfg = Config(str(backend_root / "alembic.ini"))
    # ``alembic/env.py`` derives the real connection URL from application
    # settings, so the URL is not configured here.
    alembic_cfg.set_main_option("script_location", str(backend_root / "alembic"))
    command.upgrade(alembic_cfg, "head")


async def _ensure_not_pre_alembic() -> None:
    """Reject databases provisioned before Alembic was adopted.

    Prototype builds (pre-PR #48) created the schema with
    ``Base.metadata.create_all`` and never recorded an ``alembic_version``
    row. Running ``alembic upgrade head`` against such a database replays
    ``0001_initial_v1_schema`` and dies with a raw ``DuplicateTable`` error.
    Detect that state (core ``users`` table present but no ``alembic_version``
    table) and fail fast with a single actionable line instead of letting the
    duplicate-table traceback escape mid-migration.
    """

    def _legacy_state(sync_conn: Any) -> bool:
        inspector = inspect(sync_conn)
        return inspector.has_table("users") and not inspector.has_table("alembic_version")

    async with engine.connect() as conn:
        is_legacy = await conn.run_sync(_legacy_state)
    if is_legacy:
        raise RuntimeError("database schema predates Alembic migrations - run 'alembic stamp head' (schema matches 0001) or reset the database")


async def _ensure_schema_present() -> None:
    """Verify the migrated schema exists before the app touches it.

    When ``AUTO_MIGRATE=false`` startup must not mutate the schema, so an
    unmigrated (empty) database would otherwise surface as a raw
    ``UndefinedTable`` traceback the first time seeding queries ``users``.
    Detect that case early and raise a single actionable error instead.
    """

    def _has_users_table(sync_conn: Any) -> bool:
        return bool(inspect(sync_conn).has_table("users"))

    async with engine.connect() as conn:
        has_users = await conn.run_sync(_has_users_table)
    if not has_users:
        raise RuntimeError("database schema is not migrated - run 'alembic upgrade head' or set AUTO_MIGRATE=true")


async def init_database() -> None:
    """Bootstrap the database for local/dev runs.

    Production deployments apply migrations out of band and set
    ``AUTO_MIGRATE=false`` so application startup never mutates the schema.
    """
    from backend.app.db import models  # noqa: F401

    assert_compatible_event_loop()
    if not get_settings().auto_migrate:
        await _ensure_schema_present()
        return
    await _ensure_not_pre_alembic()
    try:
        await asyncio.to_thread(_run_migrations_sync)
    except Exception:
        # uvicorn's startup handler swallows the traceback and exits with code
        # 3, so the migration failure is otherwise invisible. Log it before
        # re-raising so the operator sees the real cause.
        logger.error("database migration failed", exc_info=True)
        raise
