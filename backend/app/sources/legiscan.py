from datetime import date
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
    "machine learning",
    "facial recognition",
    "algorithmic",
]

PRIORITY_STATES = ["CA", "NY", "TX", "CO", "IL", "VA", "WA"]


class LegiScanSource(Source):
    """Fetches state legislation from LegiScan API."""

    BASE_URL = "https://api.legiscan.com"

    @property
    def source_name(self) -> str:
        return "legiscan"

    def fetch_new_items(self) -> list[FetchedItem]:
        items = []
        api_key = self.config.get("api_key", "")
        if not api_key:
            logger.warning("legiscan_no_api_key")
            return []

        logger.info("fetching_legiscan")

        for term in SEARCH_TERMS:
            try:
                params = {
                    "key": api_key,
                    "op": "search",
                    "query": term,
                    "year": 2,  # current + last session
                }

                data = self._get_json(self.BASE_URL, params=params)
                search_result = data.get("searchresult", {})

                for key, bill in search_result.items():
                    if key in ("status", "summary"):
                        continue
                    if not isinstance(bill, dict):
                        continue
                    item = self._parse_bill(bill)
                    if item:
                        items.append(item)

            except Exception as e:
                logger.warning("legiscan_search_error", term=term, error=str(e))

        # Deduplicate
        seen = set()
        unique = []
        for item in items:
            if item.original_url not in seen:
                seen.add(item.original_url)
                unique.append(item)

        logger.info("legiscan_fetch_complete", total_items=len(unique))
        return unique

    def _parse_bill(self, bill: dict) -> Optional[FetchedItem]:
        title = bill.get("title", "")
        if not title:
            return None

        state = bill.get("state", "")
        bill_number = bill.get("bill_number", "")

        pub_date = None
        if bill.get("last_action_date"):
            try:
                pub_date = date.fromisoformat(bill["last_action_date"])
            except (ValueError, TypeError):
                pass

        url = bill.get("url", f"https://legiscan.com/gaits/search?state={state}&keyword={bill_number}")

        metadata = {
            "state": state,
            "bill_number": bill_number,
            "bill_id": bill.get("bill_id"),
            "change_hash": bill.get("change_hash"),
            "relevance": bill.get("relevance"),
            "last_action": bill.get("last_action"),
            "priority_state": state in PRIORITY_STATES,
        }

        return FetchedItem(
            title=f"[{state}] {bill_number}: {title}",
            source_name=self.source_name,
            source_url=url,
            original_url=url,
            published_date=pub_date,
            summary=bill.get("last_action", ""),
            metadata=metadata,
        )
