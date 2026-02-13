import enum
from datetime import datetime, date
from typing import Optional

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Float,
    DateTime,
    Date,
    Enum,
    ForeignKey,
    Table,
    Index,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class PrimaryVertical(str, enum.Enum):
    AI_INFRASTRUCTURE = "ai_infrastructure"
    AUTONOMOUS_SYSTEMS = "autonomous_systems"
    BOTH = "both"
    TANGENTIAL = "tangential"


class ActionType(str, enum.Enum):
    PROPOSED_RULE = "proposed_rule"
    FINAL_RULE = "final_rule"
    LEGISLATION = "legislation"
    GUIDANCE = "guidance"
    ENFORCEMENT = "enforcement"
    LITIGATION = "litigation"
    STANDARD = "standard"
    COMMENT_PERIOD = "comment_period"
    EXECUTIVE_ACTION = "executive_action"
    OTHER = "other"


class Urgency(str, enum.Enum):
    IMMEDIATE = "immediate"
    MONITOR = "monitor"
    BACKGROUND = "background"


class ItemStatus(str, enum.Enum):
    NEW = "new"
    REVIEWED = "reviewed"
    ARCHIVED = "archived"
    FLAGGED = "flagged"


# Association tables
regulatory_item_subcategories = Table(
    "regulatory_item_subcategories",
    Base.metadata,
    Column("regulatory_item_id", Integer, ForeignKey("regulatory_items.id", ondelete="CASCADE"), primary_key=True),
    Column("sub_category_id", Integer, ForeignKey("sub_categories.id", ondelete="CASCADE"), primary_key=True),
)

regulatory_item_entities = Table(
    "regulatory_item_entities",
    Base.metadata,
    Column("regulatory_item_id", Integer, ForeignKey("regulatory_items.id", ondelete="CASCADE"), primary_key=True),
    Column("related_entity_id", Integer, ForeignKey("related_entities.id", ondelete="CASCADE"), primary_key=True),
)

regulatory_item_tags = Table(
    "regulatory_item_tags",
    Base.metadata,
    Column("regulatory_item_id", Integer, ForeignKey("regulatory_items.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", Integer, ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
)


class RegulatoryItem(Base):
    __tablename__ = "regulatory_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(1000))
    source_name: Mapped[str] = mapped_column(String(200))
    source_url: Mapped[Optional[str]] = mapped_column(String(2000), nullable=True)
    original_url: Mapped[Optional[str]] = mapped_column(String(2000), nullable=True)
    published_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    ingested_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    content_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    full_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Classification fields
    relevance_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    primary_vertical: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    action_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    urgency: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    client_impact_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    detailed_analysis: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Workflow fields
    status: Mapped[str] = mapped_column(String(20), default=ItemStatus.NEW.value)
    reviewed_by: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    sub_categories: Mapped[list["SubCategory"]] = relationship(
        secondary=regulatory_item_subcategories, back_populates="regulatory_items", lazy="selectin"
    )
    key_dates: Mapped[list["KeyDate"]] = relationship(back_populates="regulatory_item", cascade="all, delete-orphan", lazy="selectin")
    related_entities: Mapped[list["RelatedEntity"]] = relationship(
        secondary=regulatory_item_entities, back_populates="regulatory_items", lazy="selectin"
    )
    tags: Mapped[list["Tag"]] = relationship(
        secondary=regulatory_item_tags, back_populates="regulatory_items", lazy="selectin"
    )
    briefing_items: Mapped[list["BriefingItem"]] = relationship(back_populates="regulatory_item")

    __table_args__ = (
        Index("ix_regulatory_items_published_date", "published_date"),
        Index("ix_regulatory_items_relevance_score", "relevance_score"),
        Index("ix_regulatory_items_primary_vertical", "primary_vertical"),
        Index("ix_regulatory_items_urgency", "urgency"),
        Index("ix_regulatory_items_status", "status"),
        Index("ix_regulatory_items_source_name", "source_name"),
    )


class SubCategory(Base):
    __tablename__ = "sub_categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)

    regulatory_items: Mapped[list["RegulatoryItem"]] = relationship(
        secondary=regulatory_item_subcategories, back_populates="sub_categories"
    )


class KeyDate(Base):
    __tablename__ = "key_dates"

    id: Mapped[int] = mapped_column(primary_key=True)
    regulatory_item_id: Mapped[int] = mapped_column(ForeignKey("regulatory_items.id", ondelete="CASCADE"))
    date: Mapped[date] = mapped_column(Date)
    description: Mapped[str] = mapped_column(String(500))

    regulatory_item: Mapped["RegulatoryItem"] = relationship(back_populates="key_dates")

    __table_args__ = (
        Index("ix_key_dates_date", "date"),
    )


class RelatedEntity(Base):
    __tablename__ = "related_entities"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(300), unique=True)
    entity_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    regulatory_items: Mapped[list["RegulatoryItem"]] = relationship(
        secondary=regulatory_item_entities, back_populates="related_entities"
    )


class Tag(Base):
    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)

    regulatory_items: Mapped[list["RegulatoryItem"]] = relationship(
        secondary=regulatory_item_tags, back_populates="tags"
    )


# Avoid circular import
from app.models.briefing import BriefingItem  # noqa: E402
