"""
Abstract base scraper for NewsScope.

Provides shared infrastructure: HTTP session management, retry logic,
text cleaning, and robust cascading author extraction used by all
concrete scraper implementations.
"""
import abc
import json
import logging
import re
import time
from datetime import datetime
from functools import wraps
from typing import Callable, Optional

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)

DEFAULT_HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;"
        "q=0.9,image/webp,*/*;q=0.8"
    ),
    "Accept-Language": "en-US,en;q=0.5",
}

# ---------------------------------------------------------------------------
# Retry decorator
# ---------------------------------------------------------------------------

RETRY_MAX_ATTEMPTS = 4
RETRY_BACKOFF_SECONDS = [2, 4, 8, 16]  # exponential: 2s, 4s, 8s, 16s


def retry_with_backoff(
    max_attempts: int = RETRY_MAX_ATTEMPTS,
    backoff_schedule: list[float] | None = None,
    retryable_exceptions: tuple[type[Exception], ...] = (
        requests.exceptions.RequestException,
        ConnectionError,
        TimeoutError,
    ),
) -> Callable:
    """Decorator that retries a function with exponential backoff.

    Args:
        max_attempts: Total number of attempts (including the first).
        backoff_schedule: List of wait times in seconds between retries.
            If shorter than ``max_attempts - 1``, the last value is reused.
        retryable_exceptions: Exception types that trigger a retry.

    Returns:
        Decorated function.
    """
    schedule = backoff_schedule or RETRY_BACKOFF_SECONDS

    def decorator(fn: Callable) -> Callable:
        @wraps(fn)
        def wrapper(*args, **kwargs):
            last_exc: Exception | None = None
            for attempt in range(max_attempts):
                try:
                    return fn(*args, **kwargs)
                except retryable_exceptions as exc:
                    last_exc = exc
                    if attempt < max_attempts - 1:
                        wait = schedule[min(attempt, len(schedule) - 1)]
                        logger.warning(
                            "%s failed (attempt %d/%d): %s -- retrying in %.1fs",
                            fn.__qualname__,
                            attempt + 1,
                            max_attempts,
                            exc,
                            wait,
                        )
                        time.sleep(wait)
                    else:
                        logger.error(
                            "%s failed after %d attempts: %s",
                            fn.__qualname__,
                            max_attempts,
                            exc,
                        )
            raise last_exc  # type: ignore[misc]

        return wrapper

    return decorator


# ---------------------------------------------------------------------------
# Author-extraction helpers (module-level so they can be reused elsewhere)
# ---------------------------------------------------------------------------


def _clean_author(raw: str) -> Optional[str]:
    """Normalise an author string: strip prefixes, excess whitespace, junk.

    Returns ``None`` if the result is clearly not an author name.
    """
    if not raw:
        return None
    text = re.sub(r"\s+", " ", raw).strip()
    # Remove common prefixes
    text = re.sub(r"^(By|Written by|Author[:\s])\s*", "", text, flags=re.I).strip()
    # Reject if it looks like a non-author string
    if not text or len(text) < 2 or len(text) > 200:
        return None
    # Reject URLs and timestamps
    if re.match(r"^https?://", text) or re.match(r"^\d{4}-\d{2}-\d{2}", text):
        return None
    return text


def _extract_jsonld_author(soup: BeautifulSoup) -> Optional[str]:
    """Extract author from JSON-LD structured data.

    Handles single-object and array payloads, ``@graph`` wrappers, and
    ``author`` fields that are strings, dicts, or lists of dicts.
    """
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "")
        except (json.JSONDecodeError, TypeError):
            continue

        objects = data if isinstance(data, list) else [data]
        for obj in objects:
            if not isinstance(obj, dict):
                continue
            # Handle @graph (WordPress / Yoast, etc.)
            if "@graph" in obj and isinstance(obj["@graph"], list):
                objects.extend(obj["@graph"])
                continue

            obj_type = obj.get("@type", "")
            if isinstance(obj_type, list):
                obj_type = " ".join(obj_type)
            if not re.search(
                r"Article|NewsArticle|ReportageNewsArticle|BlogPosting|WebPage",
                obj_type,
                re.I,
            ):
                continue

            author_field = obj.get("author")
            if not author_field:
                continue

            if isinstance(author_field, str):
                cleaned = _clean_author(author_field)
                if cleaned:
                    return cleaned
            elif isinstance(author_field, dict):
                cleaned = _clean_author(author_field.get("name", ""))
                if cleaned:
                    return cleaned
            elif isinstance(author_field, list):
                names: list[str] = []
                for a in author_field:
                    if isinstance(a, dict):
                        n = _clean_author(a.get("name", ""))
                        if n:
                            names.append(n)
                    elif isinstance(a, str):
                        n = _clean_author(a)
                        if n:
                            names.append(n)
                if names:
                    return ", ".join(names)
    return None


# ---------------------------------------------------------------------------
# BaseScraper
# ---------------------------------------------------------------------------


class BaseScraper(abc.ABC):
    """Abstract base class for all NewsScope scrapers.

    Provides:
    - Pre-configured ``requests.Session`` with Chrome UA.
    - ``fetch_page()`` for downloading and parsing HTML.
    - ``clean_text()`` and ``split_into_sentences()`` utilities.
    - ``extract_author_robust()`` cascading author extraction.
    """

    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)

    # ------------------------------------------------------------------
    # HTTP helpers
    # ------------------------------------------------------------------

    @retry_with_backoff()
    def fetch_page(self, url: str, timeout: int = 30) -> Optional[BeautifulSoup]:
        """Fetch a web page and return a ``BeautifulSoup`` object.

        Decorated with exponential-backoff retry (4 attempts, 2/4/8/16 s).

        Args:
            url: URL to fetch.
            timeout: Request timeout in seconds.

        Returns:
            Parsed HTML as a ``BeautifulSoup`` instance, or ``None`` on
            non-retryable failure.
        """
        response = self.session.get(url, timeout=timeout)
        response.raise_for_status()
        return BeautifulSoup(response.content, "lxml")

    # ------------------------------------------------------------------
    # Text utilities
    # ------------------------------------------------------------------

    @staticmethod
    def clean_text(text: str) -> str:
        """Collapse whitespace and strip leading/trailing spaces."""
        if not text:
            return ""
        return re.sub(r"\s+", " ", text).strip()

    @staticmethod
    def split_into_sentences(text: str) -> list[str]:
        """Split *text* on sentence-ending punctuation."""
        if not text:
            return []
        sentences = re.split(r"(?<=[.!?])\s+", text.strip())
        return [s.strip() for s in sentences if s.strip()]

    # ------------------------------------------------------------------
    # Author extraction
    # ------------------------------------------------------------------

    def extract_author_robust(self, soup: BeautifulSoup) -> Optional[str]:
        """Cascading author extraction used as a fallback by all scrapers.

        Strategies (in order):
        1. JSON-LD structured data
        2. Meta tags (author, byl, article:author, dc.creator,
           twitter:creator, sailthru.author)
        3. Common byline / author CSS class selectors
        4. ``<a rel="author">`` links
        5. ``<address>`` inside ``<article>``
        """
        # --- 1. JSON-LD ---
        author = _extract_jsonld_author(soup)
        if author:
            return author

        # --- 2. Meta tags ---
        meta_selectors = [
            {"name": "author"},
            {"name": "byl"},
            {"property": "article:author"},
            {"name": "dc.creator"},
            {"name": "twitter:creator"},
            {"name": "sailthru.author"},
        ]
        for attrs in meta_selectors:
            tag = soup.find("meta", attrs=attrs)
            if tag:
                author = _clean_author(tag.get("content", ""))
                if author:
                    return author

        # --- 3. Byline / author elements ---
        byline_selectors = [
            ("span", re.compile(r"byline|author", re.I)),
            ("a", re.compile(r"author|byline", re.I)),
            ("div", re.compile(r"byline", re.I)),
            ("p", re.compile(r"byline", re.I)),
        ]
        for tag_name, class_pattern in byline_selectors:
            el = soup.find(tag_name, class_=class_pattern)
            if el:
                author = _clean_author(el.get_text())
                if author:
                    return author

        # --- 4. <a rel="author"> ---
        rel_author = soup.find("a", {"rel": "author"})
        if rel_author:
            author = _clean_author(rel_author.get_text())
            if author:
                return author

        # --- 5. <address> inside <article> ---
        article_el = soup.find("article")
        if article_el:
            addr = article_el.find("address")
            if addr:
                author = _clean_author(addr.get_text())
                if author:
                    return author

        return None

    # ------------------------------------------------------------------
    # Abstract interface
    # ------------------------------------------------------------------

    @abc.abstractmethod
    def scrape(
        self,
        sources: list[str] | None = None,
        max_articles: int = 10,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
    ) -> list[dict]:
        """Scrape articles and return a list of article dicts.

        Args:
            sources: Optional list of source keys to limit scraping.
            max_articles: Maximum number of articles to return (per source
                where applicable).
            from_date: Only include articles on or after this date.
            to_date: Only include articles on or before this date.

        Returns:
            List of article dictionaries in the project's standard format.
        """
        ...
