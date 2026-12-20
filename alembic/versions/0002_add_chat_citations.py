"""Add chat_citations table for persisted assistant source attribution.

Revision ID: 0002_add_chat_citations
Revises: 0001_initial_schema
Create Date: 2026-12-18 22:05:00
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002_add_chat_citations"
down_revision: Union[str, Sequence[str], None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    existing_tables = set(sa.inspect(bind).get_table_names())
    if "chat_citations" in existing_tables:
        return

    op.create_table(
        "chat_citations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("message_id", sa.Integer(), nullable=False),
        sa.Column("document_id", sa.Integer(), nullable=False),
        sa.Column("document_name", sa.String(length=255), nullable=False),
        sa.Column("page", sa.Integer(), nullable=True),
        sa.Column("chunk_id", sa.String(length=64), nullable=True),
        sa.Column("excerpt", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["message_id"], ["chat_messages.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_chat_citations_id", "chat_citations", ["id"], unique=False)
    op.create_index("ix_chat_citations_message_id", "chat_citations", ["message_id"], unique=False)
    op.create_index("ix_chat_citations_document_id", "chat_citations", ["document_id"], unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    existing_tables = set(sa.inspect(bind).get_table_names())
    if "chat_citations" not in existing_tables:
        return

    op.drop_index("ix_chat_citations_document_id", table_name="chat_citations")
    op.drop_index("ix_chat_citations_message_id", table_name="chat_citations")
    op.drop_index("ix_chat_citations_id", table_name="chat_citations")
    op.drop_table("chat_citations")
