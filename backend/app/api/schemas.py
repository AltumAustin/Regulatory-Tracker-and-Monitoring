from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field


# --- Regulatory Item Schemas ---

class SubCategoryOut(BaseModel):
    id: int
    name: str

    model_config = {"from_attributes": True}


class KeyDateOut(BaseModel):
    id: int
    date: date
    description: str

    model_config = {"from_attributes": True}


class RelatedEntityOut(BaseModel):
    id: int
    name: str
    entity_type: Optional[str] = None

    model_config = {"from_attributes": True}


class TagOut(BaseModel):
    id: int
    name: str

    model_config = {"from_attributes": True}


class RegulatoryItemOut(BaseModel):
    id: int
    title: str
    source_name: str
    source_url: Optional[str] = None
    original_url: Optional[str] = None
    published_date: Optional[date] = None
    ingested_at: datetime
    relevance_score: Optional[float] = None
    primary_vertical: Optional[str] = None
    action_type: Optional[str] = None
    urgency: Optional[str] = None
    client_impact_summary: Optional[str] = None
    detailed_analysis: Optional[str] = None
    status: str
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    notes: Optional[str] = None
    sub_categories: list[SubCategoryOut] = []
    key_dates: list[KeyDateOut] = []
    related_entities: list[RelatedEntityOut] = []
    tags: list[TagOut] = []

    model_config = {"from_attributes": True}


class RegulatoryItemListOut(BaseModel):
    items: list[RegulatoryItemOut]
    total: int
    page: int
    page_size: int


class RegulatoryItemUpdate(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None
    relevance_score: Optional[float] = None
    reviewed_by: Optional[str] = None


class ManualItemCreate(BaseModel):
    title: str
    source_name: str
    original_url: str
    published_date: Optional[date] = None
    full_text: Optional[str] = None
    summary: Optional[str] = None


# --- Source Config Schemas ---

class SourceConfigOut(BaseModel):
    id: int
    name: str
    source_type: str
    enabled: bool
    polling_interval_minutes: int
    last_fetched: Optional[datetime] = None
    last_success: Optional[datetime] = None
    last_error: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class SourceConfigUpdate(BaseModel):
    enabled: Optional[bool] = None
    polling_interval_minutes: Optional[int] = None


# --- Briefing Schemas ---

class BriefingItemOut(BaseModel):
    id: int
    regulatory_item_id: int
    display_order: int
    editor_note: Optional[str] = None
    regulatory_item: RegulatoryItemOut

    model_config = {"from_attributes": True}


class BriefingEditionOut(BaseModel):
    id: int
    edition_number: int
    date_range_start: date
    date_range_end: date
    published_at: Optional[datetime] = None
    executive_summary: Optional[str] = None
    created_at: datetime
    items: list[BriefingItemOut] = []

    model_config = {"from_attributes": True}


class BriefingEditionListOut(BaseModel):
    editions: list[BriefingEditionOut]
    total: int


class BriefingCreateRequest(BaseModel):
    date_range_start: date
    date_range_end: date
    item_ids: list[int]
    editor_notes: Optional[dict[int, str]] = None


# --- Analytics Schemas ---

class AnalyticsOverview(BaseModel):
    total_items: int
    items_by_vertical: dict[str, int]
    items_by_urgency: dict[str, int]
    items_by_source: dict[str, int]
    items_by_action_type: dict[str, int]
    recent_items_count: int
    avg_relevance_score: Optional[float] = None


# --- Health Check ---

class HealthCheck(BaseModel):
    status: str
    sources_checked: int
    items_total: int
    items_last_24h: int
    errors_last_24h: int


# --- Calendar ---

class CalendarEvent(BaseModel):
    id: int
    date: date
    description: str
    regulatory_item_id: int
    regulatory_item_title: str
    urgency: Optional[str] = None
