import hashlib
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional

import httpx
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

logger = structlog.get_logger()


@dataclass
class FetchedItem:
    """Standardized item returned by all source modules."""
    title: str
    source_name: str
    source_url: str
    original_url: str
    published_date: Optional[date] = None
    full_text: Optional[str] = None
    summary: Optional[str] = None
    metadata: dict = field(default_factory=dict)

    @property
    def content_hash(self) -> str:
        content = f"{self.title}|{self.original_url}|{self.full_text or ''}"
        return hashlib.sha256(content.encode()).hexdigest()


class Source(ABC):
    """Base class for all regulatory source modules."""

    def __init__(self, config: Optional[dict] = None):
        self.config = config or {}
        self.client = httpx.Client(
            timeout=30.0,
            headers={"User-Agent": "AltumLegal-RegTracker/1.0"},
            follow_redirects=True,
        )

    @property
    @abstractmethod
    def source_name(self) -> str:
        """Unique identifier for this source."""

    @abstractmethod
    def fetch_new_items(self) -> list[FetchedItem]:
        """Fetch new items from the source. Returns list of FetchedItem."""

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=2, max=30),
        retry=retry_if_exception_type((httpx.HTTPError, httpx.TimeoutException)),
        before_sleep=lambda retry_state: logger.warning(
            "retrying_request",
            attempt=retry_state.attempt_number,
        ),
    )
    def _get(self, url: str, params: Optional[dict] = None, headers: Optional[dict] = None) -> httpx.Response:
        """Make an HTTP GET request with retry logic."""
        response = self.client.get(url, params=params, headers=headers)
        response.raise_for_status()
        return response

    def _get_json(self, url: str, params: Optional[dict] = None, headers: Optional[dict] = None) -> dict:
        """Make an HTTP GET request and return JSON."""
        response = self._get(url, params=params, headers=headers)
        return response.json()

    def close(self):
        self.client.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
