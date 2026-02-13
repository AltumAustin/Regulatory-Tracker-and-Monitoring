from datetime import date
from typing import Optional

import structlog
from bs4 import BeautifulSoup

from app.sources.base import Source, FetchedItem
from app.sources.rss_parser import parse_feed

logger = structlog.get_logger()

EURLEX_SEARCH_TERMS = [
    "artificial intelligence",
    "AI Act",
    "autonomous systems",
    "robotics regulation",
    "machine learning",
]


class EURLexSource(Source):
    """Fetches EU regulatory items from EUR-Lex and EU AI Office."""

    EU_AI_OFFICE_URL = "https://digital-strategy.ec.europa.eu/en/policies/ai-office"

    @property
    def source_name(self) -> str:
        return "eurlex"

    def fetch_new_items(self) -> list[FetchedItem]:
        items = []

        logger.info("fetching_eurlex")

        # EUR-Lex RSS search
        items.extend(self._fetch_eurlex_rss())

        # EU AI Office scrape
        items.extend(self._fetch_eu_ai_office())

        # Deduplicate
        seen = set()
        unique = []
        for item in items:
            if item.original_url not in seen:
                seen.add(item.original_url)
                unique.append(item)

        logger.info("eurlex_fetch_complete", total_items=len(unique))
        return unique

    def _fetch_eurlex_rss(self) -> list[FetchedItem]:
        items = []
        for term in EURLEX_SEARCH_TERMS:
            try:
                rss_url = f"https://eur-lex.europa.eu/search.html?type=quick&text={term}&qid=&FM_CODED=REG,DEC,DIR&DD_YEAR=&DD_MONTH=&sortCol=DD&sortOrder=desc&page=1&locale=en&rss=true"
                response = self._get(rss_url)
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
                        metadata={"source_type": "eurlex_rss"},
                    ))
            except Exception as e:
                logger.warning("eurlex_rss_error", term=term, error=str(e))
        return items

    def _fetch_eu_ai_office(self) -> list[FetchedItem]:
        items = []
        try:
            response = self._get(self.EU_AI_OFFICE_URL)
            soup = BeautifulSoup(response.text, "lxml")

            # Look for news/update links
            for article in soup.select("article, .node--type-news, .views-row"):
                title_el = article.select_one("h2, h3, .field--name-title")
                link_el = article.select_one("a[href]")
                date_el = article.select_one("time, .field--name-created")

                if title_el and link_el:
                    title = title_el.get_text(strip=True)
                    href = link_el.get("href", "")
                    if not href.startswith("http"):
                        href = f"https://digital-strategy.ec.europa.eu{href}"

                    pub_date = None
                    if date_el:
                        date_str = date_el.get("datetime", "") or date_el.get_text(strip=True)
                        try:
                            pub_date = date.fromisoformat(date_str[:10])
                        except (ValueError, TypeError):
                            pass

                    items.append(FetchedItem(
                        title=title,
                        source_name=self.source_name,
                        source_url=href,
                        original_url=href,
                        published_date=pub_date,
                        metadata={"source_type": "eu_ai_office"},
                    ))

        except Exception as e:
            logger.warning("eu_ai_office_scrape_error", error=str(e))

        return items
