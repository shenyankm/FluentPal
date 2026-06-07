"""add audio columns to pronunciation_assessments

Revision ID: 0002_pron_assessment_audio
Revises: 0001_initial_v1_schema
Create Date: 2026-06-06

Adds ``audio_asset_id``, ``source`` and ``provider`` to the
``pronunciation_assessments`` table for the audio-driven assessment feature.

Why the inspector guards:
Revision ``0001_initial_v1_schema`` creates ``pronunciation_assessments``
without these three columns, so this revision performs the real ``ALTER``
DDL that adds them. The inspector guards add each column only when it is
missing and drop it only when present, keeping the revision idempotent and
correct even against an earlier ``Base.metadata.create_all``-based 0001
(where the columns already exist and the revision becomes a no-op).
"""

import sqlalchemy as sa
from alembic import op

revision = "0002_pron_assessment_audio"
down_revision = "0001_initial_v1_schema"
branch_labels = None
depends_on = None

TABLE = "pronunciation_assessments"


FK_NAME = "fk_pronunciation_assessments_audio_asset_id_audio_assets"


def _existing_columns() -> set[str]:
    inspector = sa.inspect(op.get_bind())
    if not inspector.has_table(TABLE):
        return set()
    return {column["name"] for column in inspector.get_columns(TABLE)}


def _audio_asset_fk_name() -> str | None:
    """Return the actual FK constraint name on ``audio_asset_id``.

    The constraint name differs between this migration (``FK_NAME``) and the
    create_all-based 0001 (auto-generated). Looking it up keeps downgrade
    correct under both head shapes.
    """

    inspector = sa.inspect(op.get_bind())
    if not inspector.has_table(TABLE):
        return None
    for fk in inspector.get_foreign_keys(TABLE):
        if fk.get("constrained_columns") == ["audio_asset_id"]:
            return fk.get("name") or None
    return None


def upgrade() -> None:
    existing = _existing_columns()
    if not existing:
        # Table is created by a later explicit-schema 0001 with the columns
        # already present, or the table does not exist yet; nothing to do.
        return
    # ``batch_alter_table`` keeps the column/FK additions portable: PostgreSQL
    # emits plain ``ALTER TABLE`` statements while SQLite (used by the test
    # suite) falls back to its copy-and-move strategy, which is the only way to
    # add a foreign key to an existing SQLite table.
    with op.batch_alter_table(TABLE) as batch_op:
        if "audio_asset_id" not in existing:
            batch_op.add_column(
                sa.Column("audio_asset_id", sa.String(length=36), nullable=True),
            )
            batch_op.create_foreign_key(
                FK_NAME,
                "audio_assets",
                ["audio_asset_id"],
                ["id"],
                ondelete="SET NULL",
            )
        if "source" not in existing:
            batch_op.add_column(
                sa.Column("source", sa.String(length=20), nullable=False, server_default="text"),
            )
        if "provider" not in existing:
            batch_op.add_column(
                sa.Column("provider", sa.String(length=40), nullable=True),
            )


def downgrade() -> None:
    existing = _existing_columns()
    fk_name = _audio_asset_fk_name() if "audio_asset_id" in existing else None
    with op.batch_alter_table(TABLE) as batch_op:
        if "provider" in existing:
            batch_op.drop_column("provider")
        if "source" in existing:
            batch_op.drop_column("source")
        if "audio_asset_id" in existing:
            if fk_name is not None:
                batch_op.drop_constraint(fk_name, type_="foreignkey")
            batch_op.drop_column("audio_asset_id")
