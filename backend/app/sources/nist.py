from datetime import date
from typing import Optional

import structlog
from bs4 import BeautifulSoup

from app.sources.base import Source, FetchedItem
from app.sources.rss_parser import parse_feed

logger = structlog.get_logger()

NIST_FEEDS = [
    {
        "name": "NIST AI RMF",
        "url": "https://www.nist.gov/news-events/news/search?combine=artificial+intelligence&field_nist_org_target_id%5B%5D=All&items_per_page=25&type=rss",
    },
    {
        "name": "NIST Publications",
        "url": "https://csrc.nist.gov/publications/rss",
    },
]


class NISTSource(Source):
    """Fetches NIST AI standards and framework updates."""

    @property
    def source_name(self) -> str:
        return "nist"

    def fetch_new_items(self) -> list[FetchedItem]:
        items = []

        logger.info("fetching_nist")

        for feed_config in NIST_FEEDS:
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
                logger.warning("nist_feed_error", feed=feed_config["name"], error=str(e))

        # Also try scraping the NIST AI page
        items.extend(self._scrape_nist_ai_page())

        # Deduplicate
        seen = set()
        unique = []
        for item in items:
            if item.original_url not in seen:
                seen.add(item.original_url)
                unique.append(item)

        logger.info("nist_fetch_complete", total_items=len(unique))
        return unique

    def _scrape_nist_ai_page(self) -> list[FetchedItem]:
        items = []
        try:
            response = self._get("https://www.nist.gov/artificial-intelligence")
            soup = BeautifulSoup(response.text, "lxml")

            for article in soup.select(".views-row, .news-item"):
                title_el = article.select_one("h3 a, h2 a, .field--name-title a")
                if not title_el:
                    continue

                title = title_el.get_text(strip=True)
                href = title_el.get("href", "")
                if not href.startswith("http"):
                    href = f"https://www.nist.gov{href}"

                date_el = article.select_one("time, .date-display-single")
                pub_date = None
                if date_el:
                    dt = date_el.get("datetime", "")
                    try:
                        pub_date = date.fromisoformat(dt[:10])
                    except (ValueError, TypeError):
                        pass

                summary_el = article.select_one(".field--name-body, .field--name-field-description")
                summary = summary_el.get_text(strip=True) if summary_el else ""

                items.append(FetchedItem(
                    title=title,
                    source_name=self.source_name,
                    source_url=href,
                    original_url=href,
                    published_date=pub_date,
                    summary=summary,
                    metadata={"source_type": "nist_ai_page"},
                ))

        except Exception as e:
            logger.warning("nist_scrape_error", error=str(e))

        return items
