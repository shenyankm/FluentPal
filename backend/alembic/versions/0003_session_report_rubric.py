"""add rubric-aware scoring columns to session_reports

Revision ID: 0003_session_report_rubric
Revises: 0002_session_report_status
Create Date: 2026-06-07

This revision adds the rubric-aware report columns (issue #22) to
``session_reports``:

* ``rubric_id``               - the scenario rubric applied (``NULL`` when the
                                generic fallback ran),
* ``rubric_dimension_scores`` - per-dimension scores with evidence snippets,
* ``goal_completions``        - per-goal completion status with evidence,
* ``phrase_usage``            - target-phrase usage detection.

Inspector guards (idempotency)
------------------------------
As with ``0002_session_report_status``, the ``0001_initial_v1_schema`` revision
is ``create_all``-based and builds the whole schema from ``Base.metadata`` (which
already includes these columns). CI runs ``alembic upgrade head`` against a
database whose ``session_reports`` table already has the columns, so we inspect
the live table and only add a column when it is missing (and only drop it when
present). This keeps the migration safe on both fresh Postgres and the existing
create-all test databases.
"""

import sqlalchemy as sa
from alembic import op

revision = "0003_session_report_rubric"
down_revision = "0002_session_report_status"
branch_labels = None
depends_on = None

TABLE = "session_reports"


def _existing_columns(bind: sa.engine.Connection) -> set[str]:
    inspector = sa.inspect(bind)
    return {column["name"] for column in inspector.get_columns(TABLE)}


def upgrade() -> None:
    bind = op.get_bind()
    columns = _existing_columns(bind)

    if "rubric_id" not in columns:
        op.add_column(TABLE, sa.Column("rubric_id", sa.String(length=36), nullable=True))
    if "rubric_dimension_scores" not in columns:
        op.add_column(TABLE, sa.Column("rubric_dimension_scores", sa.JSON(), nullable=True))
    if "goal_completions" not in columns:
        op.add_column(TABLE, sa.Column("goal_completions", sa.JSON(), nullable=True))
    if "phrase_usage" not in columns:
        op.add_column(TABLE, sa.Column("phrase_usage", sa.JSON(), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    columns = _existing_columns(bind)

    if "phrase_usage" in columns:
        op.drop_column(TABLE, "phrase_usage")
    if "goal_completions" in columns:
        op.drop_column(TABLE, "goal_completions")
    if "rubric_dimension_scores" in columns:
        op.drop_column(TABLE, "rubric_dimension_scores")
    if "rubric_id" in columns:
        op.drop_column(TABLE, "rubric_id")
