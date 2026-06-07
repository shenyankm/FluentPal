"""rubric-aware session report scoring

Add columns that let a session report reflect the selected scenario's active
rubric: per-dimension scores with evidence, goal completion statuses, and
target-phrase usage. Existing generic ``dimension_scores`` are preserved, so
reports for scenarios without an active rubric keep working unchanged.

Revision ID: 0002_rubric_report_scoring
Revises: 0002_session_report_status
Create Date: 2026-06-07
"""

import sqlalchemy as sa
from alembic import op

revision = "0002_rubric_report_scoring"
down_revision = "0002_session_report_status"
branch_labels = None
depends_on = None


_FK_NAME = "fk_session_reports_rubric_id_rubrics"


def upgrade() -> None:
    op.add_column("session_reports", sa.Column("rubric_id", sa.String(length=36), nullable=True))
    op.add_column("session_reports", sa.Column("rubric_scores", sa.JSON(), nullable=False, server_default="[]"))
    op.add_column("session_reports", sa.Column("goal_completion", sa.JSON(), nullable=False, server_default="[]"))
    op.add_column("session_reports", sa.Column("target_phrase_usage", sa.JSON(), nullable=False, server_default="[]"))
    # SQLite cannot add a foreign key to an existing table via ALTER, and it
    # does not enforce the constraint without a rebuild. Production targets
    # PostgreSQL, so the referential constraint is applied there.
    if op.get_bind().dialect.name != "sqlite":
        op.create_foreign_key(_FK_NAME, "session_reports", "rubrics", ["rubric_id"], ["id"], ondelete="SET NULL")


def downgrade() -> None:
    if op.get_bind().dialect.name != "sqlite":
        op.drop_constraint(_FK_NAME, "session_reports", type_="foreignkey")
    op.drop_column("session_reports", "target_phrase_usage")
    op.drop_column("session_reports", "goal_completion")
    op.drop_column("session_reports", "rubric_scores")
    op.drop_column("session_reports", "rubric_id")
