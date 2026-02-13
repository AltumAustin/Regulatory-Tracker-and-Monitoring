from datetime import date, datetime, timedelta
from typing import Optional

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, cast, String
from sqlalchemy.orm import Session

from app.models.base import get_db
from app.models.regulatory_item import (
    RegulatoryItem,
    SubCategory,
    KeyDate,
    RelatedEntity,
    Tag,
    regulatory_item_subcategories,
    regulatory_item_tags,
)
from app.models.source_config import SourceConfig
from app.models.briefing import BriefingEdition, BriefingItem
from app.services.ingestion import IngestionService
from app.services.briefing import BriefingService
from app.api.schemas import (
    RegulatoryItemOut,
    RegulatoryItemListOut,
    RegulatoryItemUpdate,
    ManualItemCreate,
    SourceConfigOut,
    SourceConfigUpdate,
    BriefingEditionOut,
    BriefingEditionListOut,
    BriefingCreateRequest,
    AnalyticsOverview,
    HealthCheck,
    CalendarEvent,
)

logger = structlog.get_logger()

router = APIRouter()


# --- Regulatory Items ---

@router.get("/items", response_model=RegulatoryItemListOut)
def list_items(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    source: Optional[str] = None,
    vertical: Optional[str] = None,
    urgency: Optional[str] = None,
    status: Optional[str] = None,
    action_type: Optional[str] = None,
    min_relevance: Optional[float] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    search: Optional[str] = None,
    sub_category: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(RegulatoryItem)

    if source:
        query = query.filter(RegulatoryItem.source_name == source)
    if vertical:
        query = query.filter(RegulatoryItem.primary_vertical == vertical)
    if urgency:
        query = query.filter(RegulatoryItem.urgency == urgency)
    if status:
        query = query.filter(RegulatoryItem.status == status)
    if action_type:
        query = query.filter(RegulatoryItem.action_type == action_type)
    if min_relevance is not None:
        query = query.filter(RegulatoryItem.relevance_score >= min_relevance)
    if date_from:
        query = query.filter(RegulatoryItem.published_date >= date_from)
    if date_to:
        query = query.filter(RegulatoryItem.published_date <= date_to)
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            or_(
                RegulatoryItem.title.ilike(search_term),
                RegulatoryItem.client_impact_summary.ilike(search_term),
                RegulatoryItem.detailed_analysis.ilike(search_term),
            )
        )
    if sub_category:
        query = query.join(regulatory_item_subcategories).join(SubCategory).filter(
            SubCategory.name == sub_category
        )

    total = query.count()
    items = (
        query.order_by(RegulatoryItem.published_date.desc().nullslast(), RegulatoryItem.ingested_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return RegulatoryItemListOut(items=items, total=total, page=page, page_size=page_size)


@router.get("/items/{item_id}", response_model=RegulatoryItemOut)
def get_item(item_id: int, db: Session = Depends(get_db)):
    item = db.get(RegulatoryItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@router.patch("/items/{item_id}", response_model=RegulatoryItemOut)
def update_item(item_id: int, update: RegulatoryItemUpdate, db: Session = Depends(get_db)):
    item = db.get(RegulatoryItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    if update.status is not None:
        item.status = update.status
    if update.notes is not None:
        item.notes = update.notes
    if update.relevance_score is not None:
        item.relevance_score = update.relevance_score
    if update.reviewed_by is not None:
        item.reviewed_by = update.reviewed_by
        item.reviewed_at = datetime.utcnow()

    db.commit()
    db.refresh(item)
    return item


@router.post("/items/manual", response_model=RegulatoryItemOut)
def create_manual_item(data: ManualItemCreate, db: Session = Depends(get_db)):
    service = IngestionService(db)
    try:
        item = service.ingest_manual_item(
            title=data.title,
            source_name=data.source_name,
            original_url=data.original_url,
            published_date=data.published_date,
            full_text=data.full_text,
            summary=data.summary,
        )
        return item
    except Exception as e:
        logger.error("manual_ingestion_error", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


# --- Tags ---

@router.post("/items/{item_id}/tags/{tag_name}", response_model=RegulatoryItemOut)
def add_tag(item_id: int, tag_name: str, db: Session = Depends(get_db)):
    item = db.get(RegulatoryItem,item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    tag = db.query(Tag).filter(Tag.name == tag_name).first()
    if not tag:
        tag = Tag(name=tag_name)
        db.add(tag)
        db.flush()

    if tag not in item.tags:
        item.tags.append(tag)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/items/{item_id}/tags/{tag_name}", response_model=RegulatoryItemOut)
def remove_tag(item_id: int, tag_name: str, db: Session = Depends(get_db)):
    item = db.get(RegulatoryItem,item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    tag = db.query(Tag).filter(Tag.name == tag_name).first()
    if tag and tag in item.tags:
        item.tags.remove(tag)
    db.commit()
    db.refresh(item)
    return item


# --- Sources ---

@router.get("/sources", response_model=list[SourceConfigOut])
def list_sources(db: Session = Depends(get_db)):
    return db.query(SourceConfig).order_by(SourceConfig.name).all()


@router.get("/sources/{source_id}", response_model=SourceConfigOut)
def get_source(source_id: int, db: Session = Depends(get_db)):
    source = db.get(SourceConfig,source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    return source


@router.patch("/sources/{source_id}", response_model=SourceConfigOut)
def update_source(source_id: int, update: SourceConfigUpdate, db: Session = Depends(get_db)):
    source = db.get(SourceConfig,source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")

    if update.enabled is not None:
        source.enabled = update.enabled
    if update.polling_interval_minutes is not None:
        source.polling_interval_minutes = update.polling_interval_minutes

    db.commit()
    db.refresh(source)
    return source


@router.post("/sources/{source_id}/fetch")
def trigger_fetch(source_id: int, db: Session = Depends(get_db)):
    source = db.get(SourceConfig,source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")

    service = IngestionService(db)
    try:
        count = service.ingest_from_source(source.name)
        return {"status": "ok", "items_ingested": count}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# --- Briefings ---

@router.get("/briefings", response_model=BriefingEditionListOut)
def list_briefings(db: Session = Depends(get_db)):
    editions = db.query(BriefingEdition).order_by(BriefingEdition.edition_number.desc()).all()
    return BriefingEditionListOut(editions=editions, total=len(editions))


@router.get("/briefings/{edition_id}", response_model=BriefingEditionOut)
def get_briefing(edition_id: int, db: Session = Depends(get_db)):
    edition = db.get(BriefingEdition,edition_id)
    if not edition:
        raise HTTPException(status_code=404, detail="Briefing not found")
    return edition


@router.get("/briefings/{edition_id}/markdown")
def get_briefing_markdown(edition_id: int, db: Session = Depends(get_db)):
    edition = db.get(BriefingEdition,edition_id)
    if not edition:
        raise HTTPException(status_code=404, detail="Briefing not found")
    return {"markdown": edition.content_markdown}


@router.get("/briefings/{edition_id}/html")
def get_briefing_html(edition_id: int, db: Session = Depends(get_db)):
    edition = db.get(BriefingEdition,edition_id)
    if not edition:
        raise HTTPException(status_code=404, detail="Briefing not found")
    from fastapi.responses import HTMLResponse
    return HTMLResponse(content=edition.content_html or "")


@router.post("/briefings", response_model=BriefingEditionOut)
def create_briefing(request: BriefingCreateRequest, db: Session = Depends(get_db)):
    service = BriefingService(db)
    try:
        edition = service.create_briefing(
            date_range_start=request.date_range_start,
            date_range_end=request.date_range_end,
            item_ids=request.item_ids,
            editor_notes=request.editor_notes,
        )
        return edition
    except Exception as e:
        logger.error("briefing_creation_error", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/briefings/{edition_id}/publish", response_model=BriefingEditionOut)
def publish_briefing(edition_id: int, db: Session = Depends(get_db)):
    service = BriefingService(db)
    try:
        return service.publish_briefing(edition_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# --- Calendar ---

@router.get("/calendar", response_model=list[CalendarEvent])
def get_calendar_events(
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    db: Session = Depends(get_db),
):
    if not date_from:
        date_from = date.today()
    if not date_to:
        date_to = date.today() + timedelta(days=90)

    key_dates = (
        db.query(KeyDate)
        .join(RegulatoryItem)
        .filter(KeyDate.date >= date_from, KeyDate.date <= date_to)
        .order_by(KeyDate.date)
        .all()
    )

    return [
        CalendarEvent(
            id=kd.id,
            date=kd.date,
            description=kd.description,
            regulatory_item_id=kd.regulatory_item_id,
            regulatory_item_title=kd.regulatory_item.title,
            urgency=kd.regulatory_item.urgency,
        )
        for kd in key_dates
    ]


# --- Analytics ---

@router.get("/analytics", response_model=AnalyticsOverview)
def get_analytics(db: Session = Depends(get_db)):
    total = db.query(RegulatoryItem).count()

    by_vertical = dict(
        db.query(RegulatoryItem.primary_vertical, func.count(RegulatoryItem.id))
        .group_by(RegulatoryItem.primary_vertical)
        .all()
    )

    by_urgency = dict(
        db.query(RegulatoryItem.urgency, func.count(RegulatoryItem.id))
        .group_by(RegulatoryItem.urgency)
        .all()
    )

    by_source = dict(
        db.query(RegulatoryItem.source_name, func.count(RegulatoryItem.id))
        .group_by(RegulatoryItem.source_name)
        .all()
    )

    by_action = dict(
        db.query(RegulatoryItem.action_type, func.count(RegulatoryItem.id))
        .group_by(RegulatoryItem.action_type)
        .all()
    )

    recent = (
        db.query(RegulatoryItem)
        .filter(RegulatoryItem.ingested_at >= datetime.utcnow() - timedelta(days=7))
        .count()
    )

    avg_score = db.query(func.avg(RegulatoryItem.relevance_score)).scalar()

    return AnalyticsOverview(
        total_items=total,
        items_by_vertical={k or "unknown": v for k, v in by_vertical.items()},
        items_by_urgency={k or "unknown": v for k, v in by_urgency.items()},
        items_by_source={k or "unknown": v for k, v in by_source.items()},
        items_by_action_type={k or "unknown": v for k, v in by_action.items()},
        recent_items_count=recent,
        avg_relevance_score=round(avg_score, 1) if avg_score else None,
    )


# --- Health ---

@router.get("/health", response_model=HealthCheck)
def health_check(db: Session = Depends(get_db)):
    sources_count = db.query(SourceConfig).count()
    items_total = db.query(RegulatoryItem).count()

    cutoff = datetime.utcnow() - timedelta(hours=24)
    items_24h = db.query(RegulatoryItem).filter(RegulatoryItem.ingested_at >= cutoff).count()

    errors_24h = (
        db.query(SourceConfig)
        .filter(
            SourceConfig.last_error.isnot(None),
            SourceConfig.last_fetched >= cutoff,
        )
        .count()
    )

    return HealthCheck(
        status="ok",
        sources_checked=sources_count,
        items_total=items_total,
        items_last_24h=items_24h,
        errors_last_24h=errors_24h,
    )
