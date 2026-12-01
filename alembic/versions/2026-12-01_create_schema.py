"""create schema

Revision ID: 3f1a9c2b7d10
Revises:
Create Date: 2026-12-01

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "3f1a9c2b7d10"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def identity() -> sa.Column[int]:
    return sa.Column("id", sa.Integer(), sa.Identity(), nullable=False)


def money(name: str, nullable: bool = False) -> sa.Column[sa.Numeric]:
    return sa.Column(name, sa.Numeric(14, 2), nullable=nullable)


def flag(name: str) -> sa.Column[bool]:
    return sa.Column(name, sa.Boolean(), server_default=sa.false(), nullable=False)


def currency() -> sa.Column[str]:
    return sa.Column("currency", sa.String(3), server_default="PLN", nullable=False)


def created_at() -> sa.Column[sa.DateTime]:
    return sa.Column("created_at", sa.DateTime(timezone=True), nullable=False)


def document_fk(table: str, ondelete: str = "CASCADE") -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        ["document_id"],
        ["documents.id"],
        name=f"fk_{table}_document_id_documents",
        ondelete=ondelete,
    )


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "documents",
        identity(),
        sa.Column("file_name", sa.Text(), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("doc_type", sa.Text()),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("status_reason", sa.Text()),
        sa.Column("pages", sa.Integer()),
        flag("is_scan"),
        sa.Column("page_texts", postgresql.JSONB()),
        created_at(),
        sa.CheckConstraint(
            "doc_type IN ('contract', 'invoice', 'offer', 'other')",
            name=op.f("ck_documents_doc_type"),
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'processed', 'needs_review', 'failed')",
            name=op.f("ck_documents_status"),
        ),
        sa.PrimaryKeyConstraint("id", name="pk_documents"),
        sa.UniqueConstraint("sha256", name="uq_documents_sha256"),
    )
    op.create_table(
        "invoices",
        sa.Column("document_id", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("number", sa.Text(), nullable=False),
        sa.Column("seller_name", sa.Text(), nullable=False),
        sa.Column("seller_nip", sa.Text()),
        sa.Column("buyer_nip", sa.Text()),
        sa.Column("issue_date", sa.Date(), nullable=False),
        sa.Column("due_date", sa.Date()),
        money("net"),
        money("vat"),
        money("gross"),
        currency(),
        flag("paid"),
        sa.Column("confidence", sa.Float()),
        document_fk("invoices"),
        sa.PrimaryKeyConstraint("document_id", name="pk_invoices"),
    )
    op.create_table(
        "contracts",
        sa.Column("document_id", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("counterparty", sa.Text(), nullable=False),
        sa.Column("counterparty_nip", sa.Text()),
        sa.Column("subject", sa.Text()),
        sa.Column("start_date", sa.Date()),
        sa.Column("end_date", sa.Date()),
        sa.Column("notice_period_days", sa.Integer()),
        flag("auto_renewal"),
        money("value", nullable=True),
        currency(),
        document_fk("contracts"),
        sa.PrimaryKeyConstraint("document_id", name="pk_contracts"),
    )
    op.create_table(
        "chunks",
        identity(),
        sa.Column("document_id", sa.Integer(), nullable=False),
        sa.Column("page", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("embedding", Vector(768), nullable=False),
        sa.Column(
            "tsv",
            postgresql.TSVECTOR(),
            sa.Computed("to_tsvector('simple', text)", persisted=True),
            nullable=False,
        ),
        document_fk("chunks"),
        sa.PrimaryKeyConstraint("id", name="pk_chunks"),
    )
    op.create_index("ix_chunks_document_id", "chunks", ["document_id"])
    op.create_index(
        "ix_chunks_embedding",
        "chunks",
        ["embedding"],
        postgresql_using="hnsw",
        postgresql_ops={"embedding": "vector_cosine_ops"},
    )
    op.create_index("ix_chunks_tsv", "chunks", ["tsv"], postgresql_using="gin")
    op.create_table(
        "llm_calls",
        identity(),
        sa.Column("document_id", sa.Integer()),
        sa.Column("purpose", sa.Text(), nullable=False),
        sa.Column("model", sa.Text(), nullable=False),
        sa.Column("tokens_in", sa.Integer(), nullable=False),
        sa.Column("tokens_out", sa.Integer(), nullable=False),
        sa.Column("cost_usd", sa.Numeric(12, 6), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=False),
        sa.Column("ok", sa.Boolean(), nullable=False),
        created_at(),
        document_fk("llm_calls", ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_llm_calls"),
    )
    op.create_index("ix_llm_calls_document_id", "llm_calls", ["document_id"])


def downgrade() -> None:
    """Downgrade schema."""
    for table in ("llm_calls", "chunks", "contracts", "invoices", "documents"):
        op.drop_table(table)
    op.execute("DROP EXTENSION IF EXISTS vector")
