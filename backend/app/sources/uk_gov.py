from datetime import date
from typing import Optional

import structlog
from bs4 import BeautifulSoup

from app.sources.base import Source, FetchedItem
from app.sources.rss_parser import parse_feed

logger = structlog.get_logger()

UK_FEEDS = [
    {
        "name": "DSIT AI Regulation",
        "url": "https://www.gov.uk/search/all.atom?organisations%5B%5D=department-for-science-innovation-and-technology&keywords=artificial+intelligence",
    },
    {
        "name": "ICO AI Guidance",
        "url": "https://www.gov.uk/search/all.atom?organisations%5B%5D=information-commissioner-s-office&keywords=artificial+intelligence",
    },
]

AI_KEYWORDS = [
    "artificial intelligence",
    "ai regulation",
    "autonomous",
    "robotics",
    "machine learning",
    "algorithmic",
    "foundation model",
    "ai safety",
]


class UKGovSource(Source):
    """Fetches UK government AI regulation updates."""

    @property
    def source_name(self) -> str:
        return "uk_gov"

    def fetch_new_items(self) -> list[FetchedItem]:
        items = []

        logger.info("fetching_uk_gov")

        for feed_config in UK_FEEDS:
            try:
                response = self._get(feed_config["url"])
                entries = parse_feed(response.content)
                for entry in entries:
                    if not entry.title:
                        continue
                    summary = BeautifulSoup(entry.summary, "lxml").get_text(strip=True) if entry.summary else ""
                    items.append(FetchedItem(
                        title=entry.title,
                        source_name=self.source_name,
                        source_url=entry.link,
                        original_url=entry.link,
                        published_date=entry.pub_date,
                        summary=summary,
                        metadata={"feed_name": feed_config["name"]},
                    ))
            except Exception as e:
                logger.warning("uk_gov_feed_error", feed=feed_config["name"], error=str(e))

        # Deduplicate
        seen = set()
        unique = []
        for item in items:
            if item.original_url not in seen:
                seen.add(item.original_url)
                unique.append(item)

        logger.info("uk_gov_fetch_complete", total_items=len(unique))
        return unique

