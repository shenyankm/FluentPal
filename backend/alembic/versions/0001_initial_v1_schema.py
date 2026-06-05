"""initial v1 schema

Revision ID: 0001_initial_v1_schema
Revises:
Create Date: 2026-06-05
"""

from alembic import op
from backend.app.db.models import Base

revision = "0001_initial_v1_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
