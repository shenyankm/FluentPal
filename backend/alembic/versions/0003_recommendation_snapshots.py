"""add recommendation_snapshots table

Revision ID: 0003_recommendation_snapshots
Revises: 0002_session_report_status
Create Date: 2026-06-07

Adds the ``recommendation_snapshots`` table that persists adaptive next-step
recommendations derived from practice evidence (see issue #21).

Why the inspector guard is required
-----------------------------------
On this branch ``0001_initial_v1_schema`` is ``create_all``-aware and some test
databases are provisioned directly from ``Base.metadata``. By the time this
revision runs the table may already exist, so an unconditional ``create_table``
would fail with a duplicate-table error. We therefore inspect the live database
and only create (or drop) the table when its presence requires it, keeping the
migration idempotent across both the linear CI path and create-all databases.

``0002_session_report_status`` is the current single head, so this revision
follows it to keep ``alembic upgrade head`` linear with one target.
"""

import sqlalchemy as sa
from alembic import op

revision = "0003_recommendation_snapshots"
down_revision = "0002_session_report_status"
branch_labels = None
depends_on = None

TABLE = "recommendation_snapshots"
INDEX = "ix_recommendation_snapshots_user_id"


def _has_table(bind: sa.engine.Connection) -> bool:
    return sa.inspect(bind).has_table(TABLE)


def upgrade() -> None:
    bind = op.get_bind()
    if _has_table(bind):
        return
    op.create_table(
        TABLE,
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("source", sa.String(length=30), nullable=False),
        sa.Column("evidence_signature", sa.String(length=64), nullable=False),
        sa.Column("headline", sa.String(length=200), nullable=False),
        sa.Column("scenarios", sa.JSON(), nullable=False),
        sa.Column("phrase_drills", sa.JSON(), nullable=False),
        sa.Column("review_tasks", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f(INDEX), TABLE, ["user_id"], unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    if not _has_table(bind):
        return
    op.drop_index(op.f(INDEX), table_name=TABLE)
    op.drop_table(TABLE)
