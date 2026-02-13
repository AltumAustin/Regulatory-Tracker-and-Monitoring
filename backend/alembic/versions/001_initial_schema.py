"""Initial schema

Revision ID: 001
Revises:
Create Date: 2026-02-13

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Regulatory Items
    op.create_table(
        "regulatory_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(1000), nullable=False),
        sa.Column("source_name", sa.String(200), nullable=False),
        sa.Column("source_url", sa.String(2000), nullable=True),
        sa.Column("original_url", sa.String(2000), nullable=True),
        sa.Column("published_date", sa.Date(), nullable=True),
        sa.Column("ingested_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("content_hash", sa.String(64), nullable=True),
        sa.Column("full_text", sa.Text(), nullable=True),
        sa.Column("relevance_score", sa.Float(), nullable=True),
        sa.Column("primary_vertical", sa.String(50), nullable=True),
        sa.Column("action_type", sa.String(50), nullable=True),
        sa.Column("urgency", sa.String(20), nullable=True),
        sa.Column("client_impact_summary", sa.Text(), nullable=True),
        sa.Column("detailed_analysis", sa.Text(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="new"),
        sa.Column("reviewed_by", sa.String(200), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
    )
    op.create_index("ix_regulatory_items_published_date", "regulatory_items", ["published_date"])
    op.create_index("ix_regulatory_items_relevance_score", "regulatory_items", ["relevance_score"])
    op.create_index("ix_regulatory_items_primary_vertical", "regulatory_items", ["primary_vertical"])
    op.create_index("ix_regulatory_items_urgency", "regulatory_items", ["urgency"])
    op.create_index("ix_regulatory_items_status", "regulatory_items", ["status"])
    op.create_index("ix_regulatory_items_source_name", "regulatory_items", ["source_name"])
    op.create_index("ix_regulatory_items_content_hash", "regulatory_items", ["content_hash"])

    # Sub Categories
    op.create_table(
        "sub_categories",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False, unique=True),
    )

    # Key Dates
    op.create_table(
        "key_dates",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("regulatory_item_id", sa.Integer(), sa.ForeignKey("regulatory_items.id", ondelete="CASCADE"), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("description", sa.String(500), nullable=False),
    )
    op.create_index("ix_key_dates_date", "key_dates", ["date"])

    # Related Entities
    op.create_table(
        "related_entities",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(300), nullable=False, unique=True),
        sa.Column("entity_type", sa.String(100), nullable=True),
    )

    # Tags
    op.create_table(
        "tags",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False, unique=True),
    )

    # Association tables
    op.create_table(
        "regulatory_item_subcategories",
        sa.Column("regulatory_item_id", sa.Integer(), sa.ForeignKey("regulatory_items.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("sub_category_id", sa.Integer(), sa.ForeignKey("sub_categories.id", ondelete="CASCADE"), primary_key=True),
    )

    op.create_table(
        "regulatory_item_entities",
        sa.Column("regulatory_item_id", sa.Integer(), sa.ForeignKey("regulatory_items.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("related_entity_id", sa.Integer(), sa.ForeignKey("related_entities.id", ondelete="CASCADE"), primary_key=True),
    )

    op.create_table(
        "regulatory_item_tags",
        sa.Column("regulatory_item_id", sa.Integer(), sa.ForeignKey("regulatory_items.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("tag_id", sa.Integer(), sa.ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
    )

    # Source Configs
    op.create_table(
        "source_configs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False, unique=True),
        sa.Column("source_type", sa.String(100), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("polling_interval_minutes", sa.Integer(), nullable=False, server_default="360"),
        sa.Column("last_fetched", sa.DateTime(), nullable=True),
        sa.Column("last_success", sa.DateTime(), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("config_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now()),
    )

    # Briefing Editions
    op.create_table(
        "briefing_editions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("edition_number", sa.Integer(), nullable=False, unique=True),
        sa.Column("date_range_start", sa.Date(), nullable=False),
        sa.Column("date_range_end", sa.Date(), nullable=False),
        sa.Column("published_at", sa.DateTime(), nullable=True),
        sa.Column("executive_summary", sa.Text(), nullable=True),
        sa.Column("content_markdown", sa.Text(), nullable=True),
        sa.Column("content_html", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )

    # Briefing Items
    op.create_table(
        "briefing_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("briefing_edition_id", sa.Integer(), sa.ForeignKey("briefing_editions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("regulatory_item_id", sa.Integer(), sa.ForeignKey("regulatory_items.id", ondelete="CASCADE"), nullable=False),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("editor_note", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("briefing_items")
    op.drop_table("briefing_editions")
    op.drop_table("source_configs")
    op.drop_table("regulatory_item_tags")
    op.drop_table("regulatory_item_entities")
    op.drop_table("regulatory_item_subcategories")
    op.drop_table("tags")
    op.drop_table("related_entities")
    op.drop_table("key_dates")
    op.drop_table("sub_categories")
    op.drop_table("regulatory_items")
