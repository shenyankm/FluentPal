"""recommendation snapshots

Persist adaptive learning recommendation snapshots so the dashboard can render
stable, explainable next steps derived from practice evidence (reports,
corrections, mistakes, vocabulary, daily tasks, and user goals).

Each snapshot stores the ranked recommendation ``items`` plus the ``signals``
counts used to derive them, keeping recommendations reproducible and auditable
between regenerations.

Revision ID: 0002_recommendation_snapshots
Revises: 0002_session_report_status
Create Date: 2026-06-07
"""

import sqlalchemy as sa
from alembic import op

revision = "0002_recommendation_snapshots"
down_revision = "0002_session_report_status"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "recommendation_snapshots",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("source", sa.String(length=30), nullable=False),
        sa.Column("signals", sa.JSON(), nullable=False),
        sa.Column("items", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_recommendation_snapshots_user_id"), "recommendation_snapshots", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_recommendation_snapshots_user_id"), table_name="recommendation_snapshots")
    op.drop_table("recommendation_snapshots")
