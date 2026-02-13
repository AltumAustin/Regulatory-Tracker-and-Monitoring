from datetime import date, timedelta
from typing import Optional

import structlog

from app.sources.base import Source, FetchedItem

logger = structlog.get_logger()

SEARCH_TERMS = [
    "artificial intelligence",
    "autonomous vehicle",
    "autonomous systems",
    "robotics",
    "unmanned aircraft",
    "drone",
    "machine learning",
    "semiconductor",
    "export control",
]


class RegulationsGovSource(Source):
    """Fetches open comment periods from Regulations.gov API."""

    BASE_URL = "https://api.regulations.gov/v4"

    @property
    def source_name(self) -> str:
        return "regulations_gov"

    def fetch_new_items(self) -> list[FetchedItem]:
        items = []
        api_key = self.config.get("api_key", "")
        lookback_days = self.config.get("lookback_days", 14)

        logger.info("fetching_regulations_gov")

        for term in SEARCH_TERMS:
            try:
                params = {
                    "filter[searchTerm]": term,
                    "filter[documentType]": "Proposed Rule,Rule,Notice",
                    "filter[postedDate][ge]": (date.today() - timedelta(days=lookback_days)).isoformat(),
                    "sort": "-postedDate",
                    "page[size]": 25,
                }
                headers = {}
                if api_key:
                    headers["X-Api-Key"] = api_key

                data = self._get_json(f"{self.BASE_URL}/documents", params=params, headers=headers)

                for doc in data.get("data", []):
                    item = self._parse_document(doc)
                    if item:
                        items.append(item)

            except Exception as e:
                logger.warning("regulations_gov_search_error", term=term, error=str(e))

        # Deduplicate
        seen = set()
        unique = []
        for item in items:
            if item.original_url not in seen:
                seen.add(item.original_url)
                unique.append(item)

        logger.info("regulations_gov_fetch_complete", total_items=len(unique))
        return unique

    def _parse_document(self, doc: dict) -> Optional[FetchedItem]:
        attrs = doc.get("attributes", {})
        title = attrs.get("title", "")
        if not title:
            return None

        doc_id = doc.get("id", "")
        pub_date = None
        if attrs.get("postedDate"):
            try:
                pub_date = date.fromisoformat(attrs["postedDate"][:10])
            except (ValueError, TypeError):
                pass

        comment_end = attrs.get("commentEndDate")
        metadata = {
            "document_id": doc_id,
            "document_type": attrs.get("documentType"),
            "agency_id": attrs.get("agencyId"),
            "docket_id": attrs.get("docketId"),
            "comment_end_date": comment_end,
            "comment_start_date": attrs.get("commentStartDate"),
        }

        return FetchedItem(
            title=title,
            source_name=self.source_name,
            source_url=f"https://www.regulations.gov/document/{doc_id}",
            original_url=f"https://www.regulations.gov/document/{doc_id}",
            published_date=pub_date,
            summary=attrs.get("abstract", "") or attrs.get("summary", ""),
            metadata=metadata,
        )
