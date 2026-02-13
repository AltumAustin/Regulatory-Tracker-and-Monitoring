from datetime import date
from typing import Optional

import atoma
import structlog

from app.sources.base import Source, FetchedItem

logger = structlog.get_logger()

SEC_RSS_FEEDS = [
    {
        "name": "SEC Proposed Rules",
        "feed_url": "https://www.sec.gov/rss/news/press.xml",
    },
    {
        "name": "SEC Press Releases",
        "feed_url": "https://www.sec.gov/rss/news/press.xml",
    },
]

AI_KEYWORDS = [
    "artificial intelligence",
    "machine learning",
    "autonomous",
    "robotics",
    "algorithm",
    "ai ",
    "data center",
    "semiconductor",
    "chips",
]


class SECEdgarSource(Source):
    """Fetches SEC guidance and rules from EDGAR RSS feeds."""

    @property
    def source_name(self) -> str:
        return "sec_edgar"

    def fetch_new_items(self) -> list[FetchedItem]:
        items = []

        logger.info("fetching_sec_edgar")

        for feed_config in SEC_RSS_FEEDS:
            try:
                response = self._get(feed_config["feed_url"])
                feed = atoma.parse_rss_bytes(response.content)
                for entry in feed.items:
                    item = self._parse_entry(entry)
                    if item and self._is_relevant(item):
                        items.append(item)
            except Exception as e:
                logger.warning("sec_edgar_feed_error", feed=feed_config["name"], error=str(e))

        # Deduplicate
        seen = set()
        unique = []
        for item in items:
            if item.original_url not in seen:
                seen.add(item.original_url)
                unique.append(item)

        logger.info("sec_edgar_fetch_complete", total_items=len(unique))
        return unique

    def _parse_entry(self, entry) -> Optional[FetchedItem]:
        title = entry.title or ""
        if not title:
            return None

        pub_date = None
        if entry.pub_date:
            try:
                pub_date = entry.pub_date.date()
            except (ValueError, TypeError, AttributeError):
                pass

        link = entry.link or ""
        summary = entry.description or ""

        return FetchedItem(
            title=title,
            source_name=self.source_name,
            source_url=link,
            original_url=link,
            published_date=pub_date,
            summary=summary,
            metadata={"categories": [c.value for c in (entry.categories or [])]},
        )

    def _is_relevant(self, item: FetchedItem) -> bool:
        text = f"{item.title} {item.summary or ''}".lower()
        return any(kw in text for kw in AI_KEYWORDS)
