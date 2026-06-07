"""merge rubric and recommendation heads

Revision ID: 0004_merge_heads
Revises: 0004_merge_feature_heads
Create Date: 2026-06-07

PRs #130 and #131 were developed in parallel and each added a ``0003_*``
revision on top of ``0002_session_report_status``, leaving two heads on
``main``. Two independent no-op merge revisions were then created to fix
that: ``0004_merge_feature_heads`` (committed directly to ``main``) and
this one (merged via #132). Because both pointed at the same two ``0003_*``
parents, the history ended up with two heads again. This revision is now
rechained onto ``0004_merge_feature_heads`` so the graph is linear with a
single head. Neither revision performs schema operations, and both remain
in history so databases stamped at either merge point keep resolving.
"""

revision = "0004_merge_heads"
down_revision = "0004_merge_feature_heads"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """No schema changes; this revision only merges the two heads."""


def downgrade() -> None:
    """No schema changes to revert."""
