from __future__ import annotations

import os
import re
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import OperationalError

TEST_DATABASE_URL = "postgresql+psycopg://fluentpal:fluentpal@localhost:5432/fluentpal_test"
_SAFE_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

os.environ.setdefault("DATABASE_URL", TEST_DATABASE_URL)
os.environ.setdefault("AUTO_MIGRATE", "false")
os.environ.setdefault("JWT_SECRET", "test-secret")
os.environ.setdefault("STORAGE_ROOT", ".tmp/storage")

for key in [
    "DASHSCOPE_API_KEY",
    "ALIYUN_OSS_ENDPOINT",
    "ALIYUN_OSS_BUCKET",
    "ALIYUN_OSS_ACCESS_KEY_ID",
    "ALIYUN_OSS_ACCESS_KEY_SECRET",
]:
    os.environ[key] = ""


def _sync_database_url(raw_url: str) -> str:
    if raw_url.startswith("postgresql+asyncpg://"):
        return raw_url.replace("postgresql+asyncpg://", "postgresql+psycopg://", 1)
    if raw_url.startswith("postgresql://"):
        return raw_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return raw_url


def _validated_test_url() -> URL:
    url = make_url(_sync_database_url(os.environ["DATABASE_URL"]))
    if url.get_backend_name() != "postgresql":
        pytest.exit(
            "Backend tests require PostgreSQL. Start `docker compose -f infra/docker-compose.yml up postgres` or set DATABASE_URL to a local PostgreSQL test database.",
            returncode=4,
        )
    database = url.database or ""
    if not database.endswith("_test") and os.environ.get("FLUENTPAL_ALLOW_TEST_DB_RESET") != "1":
        pytest.exit(
            f"Refusing to reset non-test database `{database}`. Use a database name ending in `_test` or set FLUENTPAL_ALLOW_TEST_DB_RESET=1.",
            returncode=4,
        )
    if not _SAFE_IDENTIFIER.fullmatch(database):
        pytest.exit(f"Unsafe PostgreSQL test database name `{database}`.", returncode=4)
    os.environ["DATABASE_URL"] = url.render_as_string(hide_password=False)
    return url


def _reset_schema(url: URL) -> None:
    engine = create_engine(url, isolation_level="AUTOCOMMIT", future=True)
    try:
        with engine.connect() as connection:
            connection.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
            connection.execute(text("CREATE SCHEMA public"))
    finally:
        engine.dispose()


def _run_migrations() -> None:
    backend_root = Path(__file__).resolve().parents[2]
    alembic_cfg = Config(str(backend_root / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(backend_root / "alembic"))
    command.upgrade(alembic_cfg, "head")


def pytest_sessionstart(session: pytest.Session) -> None:
    del session
    url = _validated_test_url()
    try:
        _reset_schema(url)
    except OperationalError as exc:
        pytest.exit(
            "PostgreSQL test database is unavailable. Start Docker PostgreSQL with `docker compose -f infra/docker-compose.yml up postgres` "
            "or point DATABASE_URL at an existing local PostgreSQL test database.\n"
            f"Connection error: {exc}",
            returncode=4,
        )
    _run_migrations()
