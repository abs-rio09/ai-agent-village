"""feedback: 👍/👎 on answers and agent results, and the owner's feature ideas (DEV-M9-C)

Revision ID: 0016
Revises: 0015

One new table. A rating belongs to one chat message or one task (one rating each: a partial
UNIQUE index), an idea has no target. Kept when the message or task is deleted (no foreign key):
the export says "(deleted)". Nothing here is a secret.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


def _set_schema_version(version: str) -> None:
    op.execute(
        sa.text("UPDATE app_meta SET value = :v, updated_at = CURRENT_TIMESTAMP WHERE key = 'schema_version'").bindparams(
            v=version
        )
    )


def upgrade() -> None:
    op.create_table(
        "feedback",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("target", sa.String(length=16), nullable=False),
        sa.Column("target_id", sa.Integer(), nullable=True),
        sa.Column("rating", sa.Integer(), nullable=True),
        sa.Column("note", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint("target IN ('chat_message', 'task', 'idea')", name="ck_feedback_target"),
        sa.CheckConstraint(
            "(target = 'idea' AND target_id IS NULL AND rating IS NULL) OR "
            "(target != 'idea' AND target_id IS NOT NULL AND rating IN (-1, 1))",
            name="ck_feedback_shape",
        ),
    )
    op.create_index(
        "uq_feedback_target", "feedback", ["target", "target_id"], unique=True, sqlite_where=sa.text("target != 'idea'")
    )
    _set_schema_version("16")


def downgrade() -> None:
    op.drop_index("uq_feedback_target", table_name="feedback")
    op.drop_table("feedback")
    _set_schema_version("15")
