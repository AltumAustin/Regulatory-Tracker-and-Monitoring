from datetime import datetime, date
from typing import Optional

from sqlalchemy import String, Integer, Text, DateTime, Date, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class BriefingEdition(Base):
    __tablename__ = "briefing_editions"

    id: Mapped[int] = mapped_column(primary_key=True)
    edition_number: Mapped[int] = mapped_column(Integer, unique=True)
    date_range_start: Mapped[date] = mapped_column(Date)
    date_range_end: Mapped[date] = mapped_column(Date)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    executive_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    content_markdown: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    content_html: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    items: Mapped[list["BriefingItem"]] = relationship(
        back_populates="briefing_edition", cascade="all, delete-orphan", lazy="selectin"
    )


class BriefingItem(Base):
    __tablename__ = "briefing_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    briefing_edition_id: Mapped[int] = mapped_column(ForeignKey("briefing_editions.id", ondelete="CASCADE"))
    regulatory_item_id: Mapped[int] = mapped_column(ForeignKey("regulatory_items.id", ondelete="CASCADE"))
    display_order: Mapped[int] = mapped_column(Integer, default=0)
    editor_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    briefing_edition: Mapped["BriefingEdition"] = relationship(back_populates="items")
    regulatory_item: Mapped["RegulatoryItem"] = relationship(back_populates="briefing_items")


from app.models.regulatory_item import RegulatoryItem  # noqa: E402
