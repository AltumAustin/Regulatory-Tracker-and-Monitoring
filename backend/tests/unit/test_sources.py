"""Unit tests for source module parsing logic."""

from datetime import date

from app.sources.base import FetchedItem
from app.sources.federal_register import FederalRegisterSource
from app.sources.congress import CongressSource
from app.sources.regulations_gov import RegulationsGovSource
from app.sources.legiscan import LegiScanSource
from app.sources.sec_edgar import SECEdgarSource
from app.sources.generic_rss import GenericRSSSource


class TestFetchedItem:
    def test_content_hash_consistency(self):
        item1 = FetchedItem(
            title="Test Item",
            source_name="test",
            source_url="https://example.com",
            original_url="https://example.com/item",
        )
        item2 = FetchedItem(
            title="Test Item",
            source_name="test",
            source_url="https://example.com",
            original_url="https://example.com/item",
        )
        assert item1.content_hash == item2.content_hash

    def test_content_hash_differs_on_title(self):
        item1 = FetchedItem(
            title="Test Item A",
            source_name="test",
            source_url="https://example.com",
            original_url="https://example.com/item",
        )
        item2 = FetchedItem(
            title="Test Item B",
            source_name="test",
            source_url="https://example.com",
            original_url="https://example.com/item",
        )
        assert item1.content_hash != item2.content_hash

    def test_content_hash_differs_on_url(self):
        item1 = FetchedItem(
            title="Test Item",
            source_name="test",
            source_url="https://example.com",
            original_url="https://example.com/item1",
        )
        item2 = FetchedItem(
            title="Test Item",
            source_name="test",
            source_url="https://example.com",
            original_url="https://example.com/item2",
        )
        assert item1.content_hash != item2.content_hash


class TestFederalRegisterSource:
    def test_source_name(self):
        source = FederalRegisterSource()
        assert source.source_name == "federal_register"

    def test_parse_document(self):
        source = FederalRegisterSource()
        doc = {
            "title": "Proposed Rule on AI Safety",
            "abstract": "This proposed rule would establish safety standards for AI systems.",
            "document_number": "2024-12345",
            "html_url": "https://www.federalregister.gov/d/2024-12345",
            "publication_date": "2024-06-15",
            "type": "Proposed Rule",
            "agencies": [{"name": "Federal Trade Commission"}],
            "action": "Proposed rule",
            "dates": "Comments due July 15, 2024",
            "comments_close_on": "2024-07-15",
            "effective_on": None,
        }

        item = source._parse_document(doc)
        assert item is not None
        assert item.title == "Proposed Rule on AI Safety"
        assert item.source_name == "federal_register"
        assert item.published_date == date(2024, 6, 15)
        assert "safety standards" in item.summary
        assert item.metadata["document_number"] == "2024-12345"
        assert "Federal Trade Commission" in item.metadata["agencies"]

    def test_parse_document_no_title(self):
        source = FederalRegisterSource()
        doc = {"title": "", "html_url": "https://example.com"}
        assert source._parse_document(doc) is None

    def test_parse_document_invalid_date(self):
        source = FederalRegisterSource()
        doc = {
            "title": "Test Document",
            "html_url": "https://example.com",
            "publication_date": "invalid-date",
        }
        item = source._parse_document(doc)
        assert item is not None
        assert item.published_date is None


class TestCongressSource:
    def test_source_name(self):
        source = CongressSource()
        assert source.source_name == "congress"

    def test_parse_bill(self):
        source = CongressSource()
        bill = {
            "title": "Artificial Intelligence Research and Development Act",
            "type": "HR",
            "number": "1234",
            "congress": "118",
            "updateDate": "2024-06-01T12:00:00Z",
            "url": "https://www.congress.gov/bill/118th-congress/house-bill/1234",
            "latestAction": {"text": "Referred to the Committee on Science"},
            "sponsors": [{"name": "Rep. Smith"}],
        }

        item = source._parse_bill(bill)
        assert item is not None
        assert "HR1234" in item.title
        assert item.published_date == date(2024, 6, 1)
        assert item.metadata["congress"] == "118"


class TestRegulationsGovSource:
    def test_source_name(self):
        source = RegulationsGovSource()
        assert source.source_name == "regulations_gov"

    def test_parse_document(self):
        source = RegulationsGovSource()
        doc = {
            "id": "FDA-2024-N-0001",
            "attributes": {
                "title": "Request for Comments on AI in Medical Devices",
                "documentType": "Notice",
                "agencyId": "FDA",
                "docketId": "FDA-2024-N-0001",
                "postedDate": "2024-06-10",
                "commentEndDate": "2024-08-10",
                "abstract": "The FDA seeks public comments on AI medical devices.",
            },
        }

        item = source._parse_document(doc)
        assert item is not None
        assert item.title == "Request for Comments on AI in Medical Devices"
        assert item.published_date == date(2024, 6, 10)
        assert item.metadata["agency_id"] == "FDA"
        assert "regulations.gov" in item.original_url


class TestLegiScanSource:
    def test_source_name(self):
        source = LegiScanSource()
        assert source.source_name == "legiscan"

    def test_parse_bill(self):
        source = LegiScanSource()
        bill = {
            "title": "An Act Concerning Artificial Intelligence",
            "state": "CA",
            "bill_number": "SB-1047",
            "bill_id": 12345,
            "last_action_date": "2024-06-15",
            "last_action": "Passed committee vote",
            "url": "https://legiscan.com/CA/bill/SB1047",
        }

        item = source._parse_bill(bill)
        assert item is not None
        assert "[CA]" in item.title
        assert "SB-1047" in item.title
        assert item.metadata["priority_state"] is True

    def test_parse_bill_non_priority_state(self):
        source = LegiScanSource()
        bill = {
            "title": "AI Regulation Act",
            "state": "MT",
            "bill_number": "HB-100",
            "last_action_date": "2024-06-15",
        }
        item = source._parse_bill(bill)
        assert item is not None
        assert item.metadata["priority_state"] is False


class TestSECEdgarSource:
    def test_source_name(self):
        source = SECEdgarSource()
        assert source.source_name == "sec_edgar"

    def test_is_relevant(self):
        source = SECEdgarSource()
        relevant_item = FetchedItem(
            title="SEC Guidance on Artificial Intelligence Disclosures",
            source_name="sec_edgar",
            source_url="https://sec.gov/test",
            original_url="https://sec.gov/test",
            summary="New guidance on AI and machine learning disclosure requirements.",
        )
        assert source._is_relevant(relevant_item) is True

        irrelevant_item = FetchedItem(
            title="SEC Proposes Changes to Form 10-K Filing Requirements",
            source_name="sec_edgar",
            source_url="https://sec.gov/test2",
            original_url="https://sec.gov/test2",
            summary="Amendments to annual report filing deadlines.",
        )
        assert source._is_relevant(irrelevant_item) is False


class TestGenericRSSSource:
    def test_source_name_from_config(self):
        source = GenericRSSSource(config={"source_name": "ieee"})
        assert source.source_name == "ieee"

    def test_default_source_name(self):
        source = GenericRSSSource()
        assert source.source_name == "generic_rss"

    def test_matches_keywords(self):
        source = GenericRSSSource()
        item = FetchedItem(
            title="New Autonomous Vehicle Safety Standard",
            source_name="test",
            source_url="https://example.com",
            original_url="https://example.com",
            summary="Standard for testing autonomous driving systems.",
        )
        assert source._matches_keywords(item, ["autonomous", "robotics"]) is True
        assert source._matches_keywords(item, ["nuclear", "chemical"]) is False
