"""Integration tests for the FastAPI endpoints using SQLite in-memory database."""

import json
from datetime import date, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.models import Base
from app.models.regulatory_item import (
    RegulatoryItem,
    SubCategory,
    KeyDate,
    RelatedEntity,
)
from app.models.source_config import SourceConfig
from app.models.briefing import BriefingEdition
from app.models.base import get_db
from app.main import app


# Use SQLite in-memory for tests
TEST_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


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
def client():
    return TestClient(app)


@pytest.fixture
def sample_item(db: Session) -> RegulatoryItem:
    item = RegulatoryItem(
        title="Test Regulatory Item",
        source_name="federal_register",
        original_url="https://example.com/test",
        published_date=date(2024, 6, 15),
        relevance_score=8.0,
        primary_vertical="ai_infrastructure",
        action_type="proposed_rule",
        urgency="immediate",
        client_impact_summary="Test impact summary for AI infrastructure companies.",
        status="new",
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@pytest.fixture
def sample_source(db: Session) -> SourceConfig:
    source = SourceConfig(
        name="test_source",
        source_type="federal_register",
        enabled=True,
        polling_interval_minutes=360,
        config_json=json.dumps({"lookback_days": 7}),
    )
    db.add(source)
    db.commit()
    db.refresh(source)
    return source


class TestItemEndpoints:
    def test_list_items_empty(self, client):
        response = client.get("/api/items")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert data["items"] == []

    def test_list_items(self, client, sample_item):
        response = client.get("/api/items")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert data["items"][0]["title"] == "Test Regulatory Item"

    def test_list_items_filter_by_source(self, client, sample_item):
        response = client.get("/api/items?source=federal_register")
        assert response.status_code == 200
        assert response.json()["total"] == 1

        response = client.get("/api/items?source=congress")
        assert response.status_code == 200
        assert response.json()["total"] == 0

    def test_list_items_filter_by_vertical(self, client, sample_item):
        response = client.get("/api/items?vertical=ai_infrastructure")
        assert response.status_code == 200
        assert response.json()["total"] == 1

    def test_list_items_filter_by_urgency(self, client, sample_item):
        response = client.get("/api/items?urgency=immediate")
        assert response.status_code == 200
        assert response.json()["total"] == 1

    def test_list_items_filter_by_min_relevance(self, client, sample_item):
        response = client.get("/api/items?min_relevance=7")
        assert response.status_code == 200
        assert response.json()["total"] == 1

        response = client.get("/api/items?min_relevance=9")
        assert response.status_code == 200
        assert response.json()["total"] == 0

    def test_list_items_search(self, client, sample_item):
        response = client.get("/api/items?search=infrastructure")
        assert response.status_code == 200
        assert response.json()["total"] == 1

        response = client.get("/api/items?search=nonexistent")
        assert response.status_code == 200
        assert response.json()["total"] == 0

    def test_get_item(self, client, sample_item):
        response = client.get(f"/api/items/{sample_item.id}")
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Test Regulatory Item"
        assert data["relevance_score"] == 8.0

    def test_get_item_not_found(self, client):
        response = client.get("/api/items/999")
        assert response.status_code == 404

    def test_update_item(self, client, sample_item):
        response = client.patch(
            f"/api/items/{sample_item.id}",
            json={"status": "reviewed", "notes": "Looks important"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "reviewed"
        assert data["notes"] == "Looks important"

    def test_update_item_score(self, client, sample_item):
        response = client.patch(
            f"/api/items/{sample_item.id}",
            json={"relevance_score": 10.0},
        )
        assert response.status_code == 200
        assert response.json()["relevance_score"] == 10.0

    def test_add_and_remove_tag(self, client, sample_item):
        # Add tag
        response = client.post(f"/api/items/{sample_item.id}/tags/urgent")
        assert response.status_code == 200
        assert any(t["name"] == "urgent" for t in response.json()["tags"])

        # Remove tag
        response = client.delete(f"/api/items/{sample_item.id}/tags/urgent")
        assert response.status_code == 200
        assert not any(t["name"] == "urgent" for t in response.json()["tags"])


class TestSourceEndpoints:
    def test_list_sources(self, client, sample_source):
        response = client.get("/api/sources")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["name"] == "test_source"

    def test_update_source(self, client, sample_source):
        response = client.patch(
            f"/api/sources/{sample_source.id}",
            json={"enabled": False},
        )
        assert response.status_code == 200
        assert response.json()["enabled"] is False

    def test_get_source_not_found(self, client):
        response = client.get("/api/sources/999")
        assert response.status_code == 404


class TestAnalyticsEndpoint:
    def test_analytics(self, client, sample_item):
        response = client.get("/api/analytics")
        assert response.status_code == 200
        data = response.json()
        assert data["total_items"] == 1
        assert "ai_infrastructure" in data["items_by_vertical"]


class TestHealthEndpoint:
    def test_health(self, client):
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"


class TestCalendarEndpoint:
    def test_calendar(self, client, db, sample_item):
        kd = KeyDate(
            regulatory_item_id=sample_item.id,
            date=date.today(),
            description="Comment period closes",
        )
        db.add(kd)
        db.commit()

        response = client.get("/api/calendar")
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1
        assert data[0]["description"] == "Comment period closes"
