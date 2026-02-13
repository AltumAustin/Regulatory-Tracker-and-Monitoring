import json
from datetime import date, datetime, timedelta
from typing import Optional

import structlog

from app.sources.base import Source, FetchedItem

logger = structlog.get_logger()

# Agencies relevant to AI infrastructure and autonomous systems
RELEVANT_AGENCIES = [
    "federal-aviation-administration",
    "national-highway-traffic-safety-administration",
    "occupational-safety-and-health-administration",
    "consumer-product-safety-commission",
    "food-and-drug-administration",
    "bureau-of-industry-and-security",
    "federal-trade-commission",
    "national-institute-of-standards-and-technology",
    "defense-department",
    "energy-department",
    "commerce-department",
    "patent-and-trademark-office",
]

RELEVANT_DOCUMENT_TYPES = ["PRORULE", "RULE", "NOTICE"]

# Keywords for filtering
AI_KEYWORDS = [
    "artificial intelligence",
    "machine learning",
    "autonomous",
    "robotics",
    "drone",
    "unmanned",
    "automated",
    "algorithm",
    "neural network",
    "computer vision",
    "data center",
    "semiconductor",
    "chips",
    "export control",
    "ai safety",
    "foundation model",
    "large language model",
]


class FederalRegisterSource(Source):
    """Fetches regulatory items from the Federal Register API."""

    BASE_URL = "https://www.federalregister.gov/api/v1"

    @property
    def source_name(self) -> str:
        return "federal_register"

    def fetch_new_items(self) -> list[FetchedItem]:
        items = []
        lookback_days = self.config.get("lookback_days", 7)
        start_date = date.today() - timedelta(days=lookback_days)

        logger.info("fetching_federal_register", start_date=start_date.isoformat())

        try:
            # Fetch by relevant agencies
            agency_items = self._fetch_by_agencies(start_date)
            items.extend(agency_items)

            # Fetch by keyword search
            keyword_items = self._fetch_by_keywords(start_date)
            items.extend(keyword_items)

            # Deduplicate by URL
            seen_urls = set()
            unique_items = []
            for item in items:
                if item.original_url not in seen_urls:
                    seen_urls.add(item.original_url)
                    unique_items.append(item)

            logger.info(
                "federal_register_fetch_complete",
                total_items=len(unique_items),
                from_agencies=len(agency_items),
                from_keywords=len(keyword_items),
            )
            return unique_items

        except Exception as e:
            logger.error("federal_register_fetch_failed", error=str(e))
            raise

    def _fetch_by_agencies(self, start_date: date) -> list[FetchedItem]:
        items = []
        params = {
            "conditions[agencies][]": RELEVANT_AGENCIES,
            "conditions[type][]": RELEVANT_DOCUMENT_TYPES,
            "conditions[publication_date][gte]": start_date.isoformat(),
            "per_page": 100,
            "order": "newest",
            "fields[]": [
                "title",
                "abstract",
                "document_number",
                "html_url",
                "publication_date",
                "type",
                "agencies",
                "full_text_xml_url",
                "action",
                "dates",
                "comments_close_on",
                "effective_on",
            ],
        }

        try:
            data = self._get_json(f"{self.BASE_URL}/documents", params=params)
            results = data.get("results", [])

            for doc in results:
                item = self._parse_document(doc)
                if item:
                    items.append(item)

            # Handle pagination
            next_url = data.get("next_page_url")
            page = 1
            while next_url and page < 10:
                page += 1
                data = self._get_json(next_url)
                for doc in data.get("results", []):
                    item = self._parse_document(doc)
                    if item:
                        items.append(item)
                next_url = data.get("next_page_url")

        except Exception as e:
            logger.warning("federal_register_agency_fetch_error", error=str(e))

        return items

    def _fetch_by_keywords(self, start_date: date) -> list[FetchedItem]:
        items = []
        search_terms = self.config.get("keywords", AI_KEYWORDS)

        for term in search_terms:
            params = {
                "conditions[term]": term,
                "conditions[publication_date][gte]": start_date.isoformat(),
                "per_page": 20,
                "order": "newest",
                "fields[]": [
                    "title",
                    "abstract",
                    "document_number",
                    "html_url",
                    "publication_date",
                    "type",
                    "agencies",
                    "action",
                    "dates",
                    "comments_close_on",
                    "effective_on",
                ],
            }

            try:
                data = self._get_json(f"{self.BASE_URL}/documents", params=params)
                for doc in data.get("results", []):
                    item = self._parse_document(doc)
                    if item:
                        items.append(item)
            except Exception as e:
                logger.warning("federal_register_keyword_search_error", term=term, error=str(e))

        return items

    def _parse_document(self, doc: dict) -> Optional[FetchedItem]:
        title = doc.get("title", "")
        if not title:
            return None

        agencies = doc.get("agencies", [])
        agency_names = [a.get("name", "") for a in agencies if isinstance(a, dict)]

        metadata = {
            "document_number": doc.get("document_number"),
            "type": doc.get("type"),
            "agencies": agency_names,
            "action": doc.get("action"),
            "dates": doc.get("dates"),
            "comments_close_on": doc.get("comments_close_on"),
            "effective_on": doc.get("effective_on"),
        }

        pub_date = None
        if doc.get("publication_date"):
            try:
                pub_date = date.fromisoformat(doc["publication_date"])
            except (ValueError, TypeError):
                pass

        return FetchedItem(
            title=title,
            source_name=self.source_name,
            source_url=f"{self.BASE_URL}/documents/{doc.get('document_number', '')}",
            original_url=doc.get("html_url", ""),
            published_date=pub_date,
            full_text=None,
            summary=doc.get("abstract", ""),
            metadata=metadata,
        )
