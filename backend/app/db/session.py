import asyncio
import sys
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from backend.app.core.config import get_settings

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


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


async def init_database() -> None:
    """Bootstrap the database for local/dev runs.

    Production deployments apply migrations out of band and set
    ``AUTO_MIGRATE=false`` so application startup never mutates the schema.
    """
    from backend.app.db import models  # noqa: F401

    if not get_settings().auto_migrate:
        return
    await asyncio.to_thread(_run_migrations_sync)
