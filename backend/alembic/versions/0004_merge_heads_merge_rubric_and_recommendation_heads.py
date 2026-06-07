"""merge rubric and recommendation heads

Revision ID: 0004_merge_heads
Revises: 0003_session_report_rubric, 0003_recommendation_snapshots
Create Date: 2026-06-07

PRs #130 and #131 were developed in parallel and each added a ``0003_*``
revision on top of ``0002_session_report_status``. After both merged, the
migration history had two heads, so ``alembic upgrade head`` aborted with
"Multiple head revisions are present" and the Backend runtime/coverage CI
jobs failed on ``main``. This no-op merge revision joins the two branches
back into a single head so ``upgrade head`` is unambiguous again. Both
parent migrations are inspector-guarded and idempotent, so databases that
already applied either branch upgrade through this merge point cleanly.
"""

revision = "0004_merge_heads"
down_revision = ("0003_session_report_rubric", "0003_recommendation_snapshots")
branch_labels = None
depends_on = None


def upgrade() -> None:
    """No schema changes; this revision only merges the two heads."""


def downgrade() -> None:
    """No schema changes to revert."""
