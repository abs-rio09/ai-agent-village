"""chat: conversations and their messages (M6 Chat, docs/ASSISTANT.md §4)

Revision ID: 0011
Revises: 0010

- `conversation`: one chat of the Chairman with the Village Assistant (title, timestamps).
- `chat_message`: one line of a conversation. `role` is user | assistant | system; `provider`
  names who answered (only "demo" exists today, D-AI-01 is pending). `agent_id` / `task_id` link
  an answer to the agent it went to and the task it created; both are SET NULL on delete, so a
  removed agent or task never removes the chat history. Deleting a conversation removes its
  messages (CASCADE). Index (conversation_id, created_at) for reading a conversation in order.

The name is `chat_message`, not `message`: `agent_message` (agent-to-agent, M3) already exists.
No existing table is touched.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0011"
down_revision = "0010"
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
        "conversation",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_conversation_updated_at", "conversation", ["updated_at"])
    op.create_table(
        "chat_message",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "conversation_id", sa.Integer, sa.ForeignKey("conversation.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("role", sa.String(16), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("provider", sa.String(32), nullable=True),
        sa.Column("agent_id", sa.Integer, sa.ForeignKey("agent.id", ondelete="SET NULL"), nullable=True),
        sa.Column("task_id", sa.Integer, sa.ForeignKey("task.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.CheckConstraint("role IN ('user', 'assistant', 'system')", name="ck_chat_message_role"),
    )
    op.create_index("ix_chat_message_conversation_created", "chat_message", ["conversation_id", "created_at"])
    op.create_index("ix_chat_message_task_id", "chat_message", ["task_id"])
    _set_schema_version("11")


def downgrade() -> None:
    op.drop_index("ix_chat_message_task_id", table_name="chat_message")
    op.drop_index("ix_chat_message_conversation_created", table_name="chat_message")
    op.drop_table("chat_message")
    op.drop_index("ix_conversation_updated_at", table_name="conversation")
    op.drop_table("conversation")
    _set_schema_version("10")
