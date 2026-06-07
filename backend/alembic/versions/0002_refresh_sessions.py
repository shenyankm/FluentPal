"""add refresh_sessions table

Revision ID: 0002_refresh_sessions
Revises: 0002_pron_assessment_audio
Create Date: 2026-06-06

This revision provides an explicit, idempotent migration path for the
``refresh_sessions`` table backing HttpOnly cookie sessions.

Today's ``0001_initial_v1_schema`` is ``Base.metadata.create_all``-based, so it
already provisions ``refresh_sessions`` from the ORM model. CI also runs
``alembic upgrade head`` against PostgreSQL, which would replay this revision on
top of that create_all output. To stay safe in both worlds, this migration
guards every DDL operation with an inspector check: it creates the table only
when it is missing and drops it only when it is present.

After merging the latest main branch, ``0002_pron_assessment_audio`` is the
current head. This revision follows it so ``alembic upgrade head`` has a single
linear target while the guard remains a no-op safety net for existing
create-all test databases.
"""

import sqlalchemy as sa
from alembic import op

revision = "0002_refresh_sessions"
down_revision = "0002_pron_assessment_audio"
branch_labels = None
depends_on = None

TABLE_NAME = "refresh_sessions"


def upgrade() -> None:
    bind = op.get_bind()
    if sa.inspect(bind).has_table(TABLE_NAME):
        # create_all-based 0001 already provisioned this table; nothing to do.
        return
    op.create_table(
        TABLE_NAME,
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rotated_to", sa.String(length=36), nullable=True),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_refresh_sessions_user_id"), TABLE_NAME, ["user_id"], unique=False)
    op.create_index(op.f("ix_refresh_sessions_token_hash"), TABLE_NAME, ["token_hash"], unique=True)


def downgrade() -> None:
    bind = op.get_bind()
    if not sa.inspect(bind).has_table(TABLE_NAME):
        return
    op.drop_index(op.f("ix_refresh_sessions_token_hash"), table_name=TABLE_NAME)
    op.drop_index(op.f("ix_refresh_sessions_user_id"), table_name=TABLE_NAME)
    op.drop_table(TABLE_NAME)
