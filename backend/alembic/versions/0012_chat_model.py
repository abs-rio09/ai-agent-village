"""chat_message.model: which Ollama model wrote an answer (D-AI-01 revised, DEV-M7-B)

Revision ID: 0012
Revises: 0011

One nullable column, added with op.add_column (no table rebuild). NULL for the user's messages,
for Demo answers and for every answer written before this revision. The chat badge reads
"Ollama · <model> (local)" from it.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def _set_schema_version(version: str) -> None:
    op.execute(
        sa.text("UPDATE app_meta SET value = :v, updated_at = CURRENT_TIMESTAMP WHERE key = 'schema_version'").bindparams(
            v=version
        )
    )


def upgrade() -> None:
    op.add_column("chat_message", sa.Column("model", sa.String(128), nullable=True))
    _set_schema_version("12")


def downgrade() -> None:
    op.execute("ALTER TABLE chat_message DROP COLUMN model")
    _set_schema_version("11")
