from datetime import date
from typing import Optional

import structlog
from bs4 import BeautifulSoup

from app.sources.base import Source, FetchedItem
from app.sources.rss_parser import parse_feed

logger = structlog.get_logger()


class GenericRSSSource(Source):
    """Generic RSS/Atom feed source for standards bodies and other feeds.

    Can be configured for IEEE, ISO/IEC, ASTM, NCSL, or any other RSS source.
    """

    @property
    def source_name(self) -> str:
        return self.config.get("source_name", "generic_rss")

    def fetch_new_items(self) -> list[FetchedItem]:
        items = []
        feeds = self.config.get("feeds", [])
        keywords = self.config.get("keywords", [])

        logger.info("fetching_generic_rss", source=self.source_name, num_feeds=len(feeds))

        for feed_url in feeds:
            try:
                response = self._get(feed_url)
                entries = parse_feed(response.content)
                for entry in entries:
                    if not entry.title:
                        continue
                    summary = BeautifulSoup(entry.summary, "lxml").get_text(strip=True) if entry.summary else ""
                    item = FetchedItem(
                        title=entry.title,
                        source_name=self.source_name,
                        source_url=entry.link,
                        original_url=entry.link,
                        published_date=entry.pub_date,
                        summary=summary,
                        metadata={"categories": entry.categories},
                    )
                    if not keywords or self._matches_keywords(item, keywords):
                        items.append(item)
            except Exception as e:
                logger.warning("generic_rss_feed_error", url=feed_url, error=str(e))

        # Deduplicate
        seen = set()
        unique = []
        for item in items:
            if item.original_url not in seen:
                seen.add(item.original_url)
                unique.append(item)

        logger.info("generic_rss_fetch_complete", source=self.source_name, total_items=len(unique))
        return unique

    def _matches_keywords(self, item: FetchedItem, keywords: list[str]) -> bool:
        text = f"{item.title} {item.summary or ''}".lower()
        return any(kw.lower() in text for kw in keywords)
