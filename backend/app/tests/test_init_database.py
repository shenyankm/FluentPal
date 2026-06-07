import asyncio
import os
from dataclasses import dataclass

import backend.app.db.session as session_module
import pytest
from backend.app.db.session import init_database
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import create_async_engine


@dataclass
class _FakeSettings:
    auto_migrate: bool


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
