from datetime import date, timedelta
from typing import Optional

import structlog

from app.sources.base import Source, FetchedItem

logger = structlog.get_logger()

SEARCH_QUERIES = [
    "artificial intelligence copyright",
    "autonomous vehicle liability",
    "AI discrimination",
    "algorithmic bias",
    "machine learning patent",
    "robotics product liability",
    "drone regulation",
    "facial recognition",
    "AI trade secret",
]


class CourtListenerSource(Source):
    """Fetches litigation data from CourtListener/RECAP API."""

    BASE_URL = "https://www.courtlistener.com/api/rest/v4"

    @property
    def source_name(self) -> str:
        return "courtlistener"

    def fetch_new_items(self) -> list[FetchedItem]:
        items = []
        api_key = self.config.get("api_key", "")
        lookback_days = self.config.get("lookback_days", 7)
        start_date = date.today() - timedelta(days=lookback_days)

        logger.info("fetching_courtlistener", start_date=start_date.isoformat())

        headers = {}
        if api_key:
            headers["Authorization"] = f"Token {api_key}"

        for query in SEARCH_QUERIES:
            try:
                params = {
                    "q": query,
                    "filed_after": start_date.isoformat(),
                    "order_by": "score desc",
                    "type": "o",  # opinions
                }

                data = self._get_json(
                    f"{self.BASE_URL}/search/",
                    params=params,
                    headers=headers,
                )

                for result in data.get("results", [])[:10]:
                    item = self._parse_result(result)
                    if item:
                        items.append(item)

            except Exception as e:
                logger.warning("courtlistener_search_error", query=query, error=str(e))

        # Deduplicate
        seen = set()
        unique = []
        for item in items:
            if item.original_url not in seen:
                seen.add(item.original_url)
                unique.append(item)

        logger.info("courtlistener_fetch_complete", total_items=len(unique))
        return unique

    def _parse_result(self, result: dict) -> Optional[FetchedItem]:
        case_name = result.get("caseName", "") or result.get("case_name", "")
        if not case_name:
            return None

        pub_date = None
        date_filed = result.get("dateFiled") or result.get("date_filed")
        if date_filed:
            try:
                pub_date = date.fromisoformat(date_filed[:10])
            except (ValueError, TypeError):
                pass

        absolute_url = result.get("absolute_url", "")
        url = f"https://www.courtlistener.com{absolute_url}" if absolute_url else ""

        court = result.get("court", "") or result.get("court_id", "")
        docket_number = result.get("docketNumber", "") or result.get("docket_number", "")

        metadata = {
            "court": court,
            "docket_number": docket_number,
            "citation": result.get("citation", []),
            "judge": result.get("judge", ""),
            "suit_nature": result.get("suitNature", "") or result.get("suit_nature", ""),
        }

        return FetchedItem(
            title=case_name,
            source_name=self.source_name,
            source_url=url,
            original_url=url,
            published_date=pub_date,
            summary=result.get("snippet", ""),
            metadata=metadata,
        )
