"""unified schema with PostgreSQL 16 and Alembic

Revision ID: 0001_unified_schema
Revises:
Create Date: 2026-12-19
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0001_unified_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "taxonomy_term",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("org_id", sa.Uuid(), nullable=False),
        sa.Column("site_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_by", sa.String(length=64), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_taxonomy_term_org_id", "taxonomy_term", ["org_id"], unique=False)
    op.create_index("ix_taxonomy_term_code", "taxonomy_term", ["code"], unique=False)
    op.create_index(
        "uq_taxonomy_term_org_code_live",
        "taxonomy_term",
        ["org_id", "code"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.create_table(
        "taxonomy_proposal",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("org_id", sa.Uuid(), nullable=False),
        sa.Column("site_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_by", sa.String(length=64), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("term_code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("decided_by", sa.String(length=64), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_taxonomy_proposal_org_id", "taxonomy_proposal", ["org_id"], unique=False
    )
    op.create_index(
        "ix_taxonomy_proposal_term_code",
        "taxonomy_proposal",
        ["term_code"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_taxonomy_proposal_term_code", table_name="taxonomy_proposal")
    op.drop_index("ix_taxonomy_proposal_org_id", table_name="taxonomy_proposal")
    op.drop_table("taxonomy_proposal")
    op.drop_index("uq_taxonomy_term_org_code_live", table_name="taxonomy_term")
    op.drop_index("ix_taxonomy_term_code", table_name="taxonomy_term")
    op.drop_index("ix_taxonomy_term_org_id", table_name="taxonomy_term")
    op.drop_table("taxonomy_term")
