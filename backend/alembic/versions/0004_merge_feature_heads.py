"""merge recommendation and rubric report heads

Revision ID: 0004_merge_feature_heads
Revises: 0003_recommendation_snapshots, 0003_session_report_rubric
Create Date: 2026-06-07

This merge revision resolves the parallel Alembic heads created by the
recommendation snapshots and rubric report scoring feature branches. It has no
schema operations; both parent revisions own their respective schema changes.
"""

revision = "0004_merge_feature_heads"
down_revision = ("0003_recommendation_snapshots", "0003_session_report_rubric")
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
