import asyncio
import os
from dataclasses import dataclass

import backend.app.db.session as session_module
import pytest
from backend.app.db.session import init_database
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine


@dataclass
class _FakeSettings:
    auto_migrate: bool


async def _create_table(engine: AsyncEngine, name: str) -> None:
    async with engine.begin() as conn:
        await conn.execute(text(f"CREATE TABLE {name} (id INTEGER PRIMARY KEY)"))


def test_init_database_fails_fast_when_schema_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """An empty database with AUTO_MIGRATE=false raises an actionable error.

    Regression guard for issue #54: startup previously entered seeding and
    crashed with a raw UndefinedTable traceback when the schema was not
    migrated. ``init_database`` must now fail fast with a single-line message.
    """
    schema = "empty_schema_test"
    sync_engine = create_engine(os.environ["DATABASE_URL"], isolation_level="AUTOCOMMIT", future=True)
    with sync_engine.connect() as connection:
        connection.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    sync_engine.dispose()

    engine = create_async_engine(os.environ["DATABASE_URL"], future=True, connect_args={"options": f"-csearch_path={schema}"})
    monkeypatch.setattr(session_module, "engine", engine)
    monkeypatch.setattr(session_module, "get_settings", lambda: _FakeSettings(auto_migrate=False))

    async def _run() -> None:
        try:
            with pytest.raises(RuntimeError) as excinfo:
                await init_database()
            message = str(excinfo.value)
            assert "schema is not migrated" in message
            assert "alembic upgrade head" in message
            assert "AUTO_MIGRATE=true" in message
            assert "\n" not in message
        finally:
            await engine.dispose()
            cleanup_engine = create_engine(os.environ["DATABASE_URL"], isolation_level="AUTOCOMMIT", future=True)
            with cleanup_engine.connect() as connection:
                connection.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
            cleanup_engine.dispose()

    asyncio.run(_run())


def test_init_database_rejects_pre_alembic_schema(monkeypatch: pytest.MonkeyPatch) -> None:
    """A legacy DB (app tables, no alembic_version) fails fast.

    Regression guard for issue #73: databases provisioned before Alembic was
    adopted have the app tables but no ``alembic_version`` row. With
    AUTO_MIGRATE=true, running migrations replayed 0001 and crashed with a raw
    DuplicateTable error (and uvicorn hid the traceback). ``init_database``
    must now detect that state and raise a single actionable line instead.
    """
    engine = create_async_engine("sqlite+aiosqlite://", future=True)
    monkeypatch.setattr(session_module, "engine", engine)
    monkeypatch.setattr(session_module, "get_settings", lambda: _FakeSettings(auto_migrate=True))

    async def _run() -> None:
        try:
            await _create_table(engine, "users")
            with pytest.raises(RuntimeError) as excinfo:
                await init_database()
            message = str(excinfo.value)
            assert "predates Alembic migrations" in message
            assert "alembic stamp head" in message
            assert "\n" not in message
        finally:
            await engine.dispose()

    asyncio.run(_run())


def test_init_database_logs_migration_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    """A migration failure on the AUTO_MIGRATE=true path is logged.

    Regression guard for issue #73: uvicorn's startup handler swallowed the
    traceback (exit code 3) so the operator saw no cause. ``init_database``
    must log the error before re-raising.
    """
    engine = create_async_engine("sqlite+aiosqlite://", future=True)
    monkeypatch.setattr(session_module, "engine", engine)
    monkeypatch.setattr(session_module, "get_settings", lambda: _FakeSettings(auto_migrate=True))

    def _boom() -> None:
        raise RuntimeError("migration exploded")

    monkeypatch.setattr(session_module, "_run_migrations_sync", _boom)

    logged: list[tuple[str, dict[str, object]]] = []

    def _capture(event: str, **kwargs: object) -> None:
        logged.append((event, kwargs))

    monkeypatch.setattr(session_module.logger, "error", _capture)

    async def _run() -> None:
        try:
            with pytest.raises(RuntimeError, match="migration exploded"):
                await init_database()
            assert logged, "migration failure was not logged"
            event, kwargs = logged[0]
            assert event == "database migration failed"
            assert kwargs.get("exc_info") is True
        finally:
            await engine.dispose()

    asyncio.run(_run())
