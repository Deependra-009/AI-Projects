"""add pgvector embeddings

Revision ID: 20260828_0002
Revises: 20260828_0001
Create Date: 2026-08-28
"""

import sqlalchemy as sa
from alembic import op

revision = "20260828_0002"
down_revision = "20260828_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("ALTER TABLE document_chunks ADD COLUMN embedding vector(1536)")
    op.add_column("document_chunks", sa.Column("embedding_model", sa.String(120)))
    op.execute(
        "CREATE INDEX ix_document_chunks_embedding_cosine "
        "ON document_chunks USING hnsw (embedding vector_cosine_ops)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_document_chunks_embedding_cosine")
    op.drop_column("document_chunks", "embedding_model")
    op.execute("ALTER TABLE document_chunks DROP COLUMN embedding")
