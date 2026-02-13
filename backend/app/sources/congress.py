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
    "drone",
    "unmanned aircraft",
    "machine learning",
    "semiconductor",
    "data center",
    "algorithmic",
    "foundation model",
    "export control chip",
]


class CongressSource(Source):
    """Fetches bills and resolutions from Congress.gov API."""

    BASE_URL = "https://api.congress.gov/v3"

    @property
    def source_name(self) -> str:
        return "congress"

    def fetch_new_items(self) -> list[FetchedItem]:
        items = []
        api_key = self.config.get("api_key", "")
        lookback_days = self.config.get("lookback_days", 7)
        start_date = date.today() - timedelta(days=lookback_days)

        logger.info("fetching_congress", start_date=start_date.isoformat())

        for term in SEARCH_TERMS:
            try:
                params = {
                    "query": term,
                    "fromDateTime": f"{start_date.isoformat()}T00:00:00Z",
                    "limit": 25,
                    "sort": "date+desc",
                }
                if api_key:
                    params["api_key"] = api_key

                data = self._get_json(f"{self.BASE_URL}/bill", params=params)

                for bill in data.get("bills", []):
                    item = self._parse_bill(bill)
                    if item:
                        items.append(item)

            except Exception as e:
                logger.warning("congress_search_error", term=term, error=str(e))

        # Deduplicate
        seen = set()
        unique = []
        for item in items:
            if item.original_url not in seen:
                seen.add(item.original_url)
                unique.append(item)

        logger.info("congress_fetch_complete", total_items=len(unique))
        return unique

    def _parse_bill(self, bill: dict) -> Optional[FetchedItem]:
        title = bill.get("title", "")
        if not title:
            return None

        bill_type = bill.get("type", "")
        bill_number = bill.get("number", "")
        congress = bill.get("congress", "")

        pub_date = None
        if bill.get("updateDate"):
            try:
                pub_date = date.fromisoformat(bill["updateDate"][:10])
            except (ValueError, TypeError):
                pass

        url = bill.get("url", f"https://www.congress.gov/bill/{congress}th-congress/{bill_type.lower()}-bill/{bill_number}")

        metadata = {
            "congress": congress,
            "bill_type": bill_type,
            "bill_number": bill_number,
            "latest_action": bill.get("latestAction", {}),
            "sponsors": bill.get("sponsors", []),
        }

        return FetchedItem(
            title=f"{bill_type}{bill_number}: {title}",
            source_name=self.source_name,
            source_url=url,
            original_url=url,
            published_date=pub_date,
            summary=bill.get("latestAction", {}).get("text", ""),
            metadata=metadata,
        )
