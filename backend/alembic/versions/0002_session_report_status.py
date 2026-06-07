"""add status, error, attempts to session_reports

Revision ID: 0002_session_report_status
Revises: 0002_pron_assessment_audio
Create Date: 2026-06-06

This revision adds the async-report-job columns (``status``, ``error``,
``attempts``) to ``session_reports``.

Why the inspector guards are required
-------------------------------------
On *this* branch the ``0001_initial_v1_schema`` revision is ``create_all``-based:
it builds the whole schema from ``Base.metadata``, which already includes these
columns. CI runs ``alembic upgrade head`` against PostgreSQL, so by the time
this revision runs the columns already exist and an unconditional ``add_column``
would fail with a duplicate-column error. We therefore inspect the live table
and only add a column when it is missing (and only drop it when present).

After merging the latest main branch, ``0002_pron_assessment_audio`` is the
current head. This revision follows it so ``alembic upgrade head`` has a single
linear target while the guards keep the migration idempotent across existing
create-all test databases.
"""

import sqlalchemy as sa
from alembic import op

revision = "0002_session_report_status"
down_revision = "0002_pron_assessment_audio"
branch_labels = None
depends_on = None

TABLE = "session_reports"


def _existing_columns(bind: sa.engine.Connection) -> set[str]:
    inspector = sa.inspect(bind)
    return {column["name"] for column in inspector.get_columns(TABLE)}


def upgrade() -> None:
    bind = op.get_bind()
    columns = _existing_columns(bind)

    if "status" not in columns:
        op.add_column(
            TABLE,
            sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
        )
    if "error" not in columns:
        op.add_column(TABLE, sa.Column("error", sa.Text(), nullable=True))
    if "attempts" not in columns:
        op.add_column(
            TABLE,
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        )


def downgrade() -> None:
    bind = op.get_bind()
    columns = _existing_columns(bind)

    if "attempts" in columns:
        op.drop_column(TABLE, "attempts")
    if "error" in columns:
        op.drop_column(TABLE, "error")
    if "status" in columns:
        op.drop_column(TABLE, "status")
