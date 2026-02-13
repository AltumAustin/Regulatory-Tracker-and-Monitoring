"""RSS/Atom feed parsing helper using atoma."""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional

import atoma


@dataclass
class ParsedEntry:
    title: str
    link: str
    summary: str
    pub_date: Optional[date]
    categories: list[str]


def parse_feed(content: bytes) -> list[ParsedEntry]:
    """Parse RSS or Atom feed bytes, returning a list of ParsedEntry."""
    entries = []

    # Try RSS first, then Atom
    try:
        feed = atoma.parse_rss_bytes(content)
        for item in feed.items:
            title = item.title or ""
            link = item.link or ""
            summary = item.description or ""
            pub_date = None
            if item.pub_date:
                try:
                    pub_date = item.pub_date.date()
                except (ValueError, TypeError, AttributeError):
                    pass
            categories = [c.value for c in (item.categories or [])] if hasattr(item, 'categories') and item.categories else []
            entries.append(ParsedEntry(title=title, link=link, summary=summary, pub_date=pub_date, categories=categories))
        return entries
    except Exception:
        pass

    # Try Atom
    try:
        feed = atoma.parse_atom_bytes(content)
        for entry in feed.entries:
            title = entry.title.value if entry.title else ""
            link = entry.links[0].href if entry.links else ""
            summary = entry.summary.value if entry.summary else (entry.content.value if hasattr(entry, 'content') and entry.content else "")
            pub_date = None
            dt = entry.published or entry.updated
            if dt:
                try:
                    pub_date = dt.date()
                except (ValueError, TypeError, AttributeError):
                    pass
            categories = []
            entries.append(ParsedEntry(title=title, link=link, summary=summary, pub_date=pub_date, categories=categories))
        return entries
    except Exception:
        pass

    return entries
