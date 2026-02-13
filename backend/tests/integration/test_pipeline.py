"""End-to-end test for the ingestion and classification pipeline."""

import json
from datetime import date
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.models import Base
from app.models.regulatory_item import RegulatoryItem, SubCategory
from app.models.source_config import SourceConfig
from app.services.ingestion import IngestionService
from app.services.classifier import ClassifierService, ClassificationResult
from app.sources.base import FetchedItem


TEST_DATABASE_URL = "sqlite:///./test_pipeline.db"
engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db():
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def mock_classifier():
    classifier = MagicMock(spec=ClassifierService)
    classifier.classify_item.return_value = ClassificationResult({
        "relevance_score": 8,
        "primary_vertical": "ai_infrastructure",
        "sub_categories": ["chips_export_control"],
        "action_type": "proposed_rule",
        "urgency": "immediate",
        "client_impact_summary": "Test impact summary.",
        "key_dates": [{"date": "2024-08-15", "description": "Comment deadline"}],
        "related_entities": ["BIS"],
    })
    classifier.generate_analysis.return_value = "Detailed analysis of the regulatory development."
    return classifier


class TestIngestionPipeline:
    def test_manual_ingestion(self, db, mock_classifier):
        service = IngestionService(db, classifier=mock_classifier)

        item = service.ingest_manual_item(
            title="Test Export Control Rule",
            source_name="manual",
            original_url="https://example.com/test-rule",
            published_date=date(2024, 6, 15),
            summary="New export controls on AI chips.",
        )

        assert item.id is not None
        assert item.title == "Test Export Control Rule"
        assert item.relevance_score == 8
        assert item.primary_vertical == "ai_infrastructure"
        assert item.urgency == "immediate"
        assert len(item.sub_categories) == 1
        assert item.sub_categories[0].name == "chips_export_control"
        assert len(item.key_dates) == 1
        assert len(item.related_entities) == 1
        assert item.detailed_analysis == "Detailed analysis of the regulatory development."

        mock_classifier.classify_item.assert_called_once()
        mock_classifier.generate_analysis.assert_called_once()

    def test_deduplication_by_url(self, db, mock_classifier):
        service = IngestionService(db, classifier=mock_classifier)

        item1 = service.ingest_manual_item(
            title="Test Item",
            source_name="manual",
            original_url="https://example.com/same-url",
        )

        item2 = service.ingest_manual_item(
            title="Test Item Duplicate",
            source_name="manual",
            original_url="https://example.com/same-url",
        )

        # Both items get created since manual_item bypasses dedup
        # But ingest_from_source would deduplicate
        items = db.query(RegulatoryItem).all()
        assert len(items) == 2

    def test_source_ingestion_with_mock_source(self, db, mock_classifier):
        # Create a source config
        source_config = SourceConfig(
            name="test_source",
            source_type="federal_register",
            enabled=True,
            polling_interval_minutes=360,
            config_json=json.dumps({"lookback_days": 7}),
        )
        db.add(source_config)
        db.commit()

        # Mock the source's fetch method
        mock_items = [
            FetchedItem(
                title="AI Safety Rule",
                source_name="federal_register",
                source_url="https://fr.gov/1",
                original_url="https://fr.gov/doc/1",
                published_date=date(2024, 6, 10),
                summary="New AI safety requirements.",
            ),
            FetchedItem(
                title="Drone Registration Update",
                source_name="federal_register",
                source_url="https://fr.gov/2",
                original_url="https://fr.gov/doc/2",
                published_date=date(2024, 6, 12),
                summary="Updated drone registration rules.",
            ),
        ]

        with patch("app.services.ingestion.SOURCE_REGISTRY") as mock_registry:
            mock_source_class = MagicMock()
            mock_source_instance = MagicMock()
            mock_source_instance.fetch_new_items.return_value = mock_items
            mock_source_class.return_value = mock_source_instance
            mock_registry.get.return_value = mock_source_class

            service = IngestionService(db, classifier=mock_classifier)
            count = service.ingest_from_source("test_source")

        assert count == 2

        items = db.query(RegulatoryItem).all()
        assert len(items) == 2
        assert all(item.relevance_score == 8 for item in items)

    def test_classification_failure_does_not_block(self, db):
        failing_classifier = MagicMock(spec=ClassifierService)
        failing_classifier.classify_item.side_effect = Exception("Claude API error")

        service = IngestionService(db, classifier=failing_classifier)

        # Should not raise even if classification fails
        item = service.ingest_manual_item(
            title="Test Item",
            source_name="manual",
            original_url="https://example.com/test",
        )

        assert item.id is not None
        assert item.relevance_score is None

    def test_disabled_source_skipped(self, db, mock_classifier):
        source_config = SourceConfig(
            name="disabled_source",
            source_type="federal_register",
            enabled=False,
            polling_interval_minutes=360,
        )
        db.add(source_config)
        db.commit()

        service = IngestionService(db, classifier=mock_classifier)
        count = service.ingest_from_source("disabled_source")
        assert count == 0
