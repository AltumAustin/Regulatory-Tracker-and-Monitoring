import json
from datetime import datetime, date
from typing import Optional

import structlog
from sqlalchemy.orm import Session

from app.models.regulatory_item import (
    RegulatoryItem,
    SubCategory,
    KeyDate,
    RelatedEntity,
    ItemStatus,
)
from app.models.source_config import SourceConfig
from app.sources.base import FetchedItem, Source
from app.sources import SOURCE_REGISTRY
from app.services.classifier import ClassifierService, ClassificationResult

logger = structlog.get_logger()


class IngestionService:
    """Handles ingesting items from sources, deduplication, and classification."""

    def __init__(self, db: Session, classifier: Optional[ClassifierService] = None):
        self.db = db
        self.classifier = classifier or ClassifierService()

    def ingest_from_source(self, source_name: str) -> int:
        """Run a source module, ingest new items, and classify them.

        Returns count of new items ingested.
        """
        source_config = (
            self.db.query(SourceConfig)
            .filter(SourceConfig.name == source_name)
            .first()
        )

        if not source_config:
            logger.error("source_config_not_found", source=source_name)
            return 0

        if not source_config.enabled:
            logger.info("source_disabled", source=source_name)
            return 0

        config = json.loads(source_config.config_json or "{}")
        source_class = SOURCE_REGISTRY.get(source_config.source_type)
        if not source_class:
            logger.error("source_type_not_found", source_type=source_config.source_type)
            return 0

        source = source_class(config=config)
        count = 0

        try:
            fetched_items = source.fetch_new_items()
            source_config.last_fetched = datetime.utcnow()

            for fetched in fetched_items:
                if self._is_duplicate(fetched):
                    continue

                item = self._create_item(fetched)
                self.db.add(item)
                self.db.flush()

                # Classify the item
                try:
                    result = self._classify_item(item, fetched)
                    self._apply_classification(item, result)
                except Exception as e:
                    logger.warning("classification_failed", item_id=item.id, error=str(e))

                count += 1

            source_config.last_success = datetime.utcnow()
            source_config.last_error = None
            self.db.commit()

            logger.info("ingestion_complete", source=source_name, new_items=count)

        except Exception as e:
            source_config.last_error = str(e)
            source_config.last_fetched = datetime.utcnow()
            self.db.commit()
            logger.error("ingestion_failed", source=source_name, error=str(e))
            raise

        finally:
            source.close()

        return count

    def ingest_manual_item(
        self,
        title: str,
        source_name: str,
        original_url: str,
        published_date: Optional[date] = None,
        full_text: Optional[str] = None,
        summary: Optional[str] = None,
    ) -> RegulatoryItem:
        """Manually ingest an item (from the dashboard interface)."""
        fetched = FetchedItem(
            title=title,
            source_name=source_name,
            source_url=original_url,
            original_url=original_url,
            published_date=published_date,
            full_text=full_text,
            summary=summary,
        )

        item = self._create_item(fetched)
        self.db.add(item)
        self.db.flush()

        try:
            result = self._classify_item(item, fetched)
            self._apply_classification(item, result)
        except Exception as e:
            logger.warning("manual_item_classification_failed", error=str(e))

        self.db.commit()
        return item

    def _is_duplicate(self, fetched: FetchedItem) -> bool:
        """Check if item already exists by content hash or URL."""
        existing = (
            self.db.query(RegulatoryItem)
            .filter(
                (RegulatoryItem.content_hash == fetched.content_hash)
                | (RegulatoryItem.original_url == fetched.original_url)
            )
            .first()
        )
        return existing is not None

    def _create_item(self, fetched: FetchedItem) -> RegulatoryItem:
        return RegulatoryItem(
            title=fetched.title,
            source_name=fetched.source_name,
            source_url=fetched.source_url,
            original_url=fetched.original_url,
            published_date=fetched.published_date,
            content_hash=fetched.content_hash,
            full_text=fetched.full_text,
            client_impact_summary=fetched.summary,
            status=ItemStatus.NEW.value,
        )

    def _classify_item(self, item: RegulatoryItem, fetched: FetchedItem) -> ClassificationResult:
        summary_text = fetched.summary or fetched.full_text or item.title
        return self.classifier.classify_item(
            title=item.title,
            source=item.source_name,
            published_date=str(item.published_date or "Unknown"),
            summary=summary_text[:3000],
        )

    def _apply_classification(self, item: RegulatoryItem, result: ClassificationResult) -> None:
        item.relevance_score = result.relevance_score
        item.primary_vertical = result.primary_vertical
        item.action_type = result.action_type
        item.urgency = result.urgency
        item.client_impact_summary = result.client_impact_summary

        # Add sub-categories
        for cat_name in result.sub_categories:
            cat = self.db.query(SubCategory).filter(SubCategory.name == cat_name).first()
            if not cat:
                cat = SubCategory(name=cat_name)
                self.db.add(cat)
                self.db.flush()
            item.sub_categories.append(cat)

        # Add key dates
        for kd in result.key_dates:
            try:
                key_date = KeyDate(
                    regulatory_item_id=item.id,
                    date=date.fromisoformat(kd["date"]),
                    description=kd["description"],
                )
                self.db.add(key_date)
            except (ValueError, KeyError) as e:
                logger.warning("invalid_key_date", error=str(e))

        # Add related entities
        for entity_name in result.related_entities:
            entity = self.db.query(RelatedEntity).filter(RelatedEntity.name == entity_name).first()
            if not entity:
                entity = RelatedEntity(name=entity_name)
                self.db.add(entity)
                self.db.flush()
            item.related_entities.append(entity)

        # Generate detailed analysis for high-relevance items
        if result.relevance_score >= 7:
            try:
                text = item.full_text or item.client_impact_summary or item.title
                item.detailed_analysis = self.classifier.generate_analysis(text[:5000])
            except Exception as e:
                logger.warning("analysis_generation_failed", item_id=item.id, error=str(e))
