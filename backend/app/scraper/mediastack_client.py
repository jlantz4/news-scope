"""
Mediastack API client for fetching news articles.

Calls the ``api.mediastack.com/v1/news`` endpoint and optionally enriches
articles with full-text extraction via ``newspaper3k``.

API docs: https://mediastack.com/documentation
"""
import logging
import re
import time
from datetime import datetime
from typing import Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

MEDIASTACK_BASE_URL = "https://api.mediastack.com/v1"

# Internal source key -> Mediastack source identifier
SOURCE_MAP: dict[str, str] = {
    "cnn": "cnn",
    "fox": "foxnews",
    "nytimes": "nytimes",
    "nypost": "new-york-post",
    "dailycaller": "dailycaller",
    "guardian": "guardian",
    "abcnews": "abc-news",
    "reuters": "reuters",
    "bbc": "bbc",
    "ap": "apnews",
    "washpost": "washington-post",
    "politico": "politico",
}

# Categories the Mediastack API supports
CATEGORIES: list[str] = [
    "general",
    "business",
    "entertainment",
    "health",
    "science",
    "sports",
    "technology",
]

# ---------------------------------------------------------------------------
# Session factory (connection pooling + retry on 5xx)
# ---------------------------------------------------------------------------

_NEWSPAPER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)


def _build_session() -> requests.Session:
    session = requests.Session()
    retry = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[500, 502, 503, 504],
        allowed_methods=["GET"],
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session


_session: Optional[requests.Session] = None


def _get_session() -> requests.Session:
    global _session
    if _session is None:
        _session = _build_session()
    return _session


# ---------------------------------------------------------------------------
# Newspaper3k helpers
# ---------------------------------------------------------------------------


def _fetch_full_text(url: str, timeout: int = 15) -> Optional[str]:
    """Fetch full article text from *url* using newspaper3k."""
    if not url:
        return None
    try:
        from newspaper import Article, Config as NewspaperConfig

        config = NewspaperConfig()
        config.browser_user_agent = _NEWSPAPER_UA
        config.request_timeout = timeout
        config.fetch_images = False

        article = Article(url, config=config)
        article.download()
        article.parse()
        text = (article.text or "").strip()

        if text and len(text) > 200:
            logger.info("newspaper3k extracted %d chars from %s", len(text), url[:80])
            return text
        else:
            logger.warning("newspaper3k got only %d chars from %s", len(text), url[:80])
            return None
    except ImportError:
        logger.error("newspaper3k not installed -- pip install newspaper3k")
    except Exception as exc:
        logger.warning("newspaper3k failed for %s: %s", url[:80], exc)
    return None


def _fetch_author_via_newspaper(url: str, timeout: int = 15) -> Optional[str]:
    """Try to extract an author from *url* using newspaper3k."""
    if not url:
        return None
    try:
        from newspaper import Article, Config as NewspaperConfig

        config = NewspaperConfig()
        config.browser_user_agent = _NEWSPAPER_UA
        config.request_timeout = timeout
        config.fetch_images = False

        article = Article(url, config=config)
        article.download()
        article.parse()

        authors = article.authors
        if authors:
            author_str = ", ".join(a.strip() for a in authors if a.strip())
            if author_str and len(author_str) >= 2:
                return author_str
    except ImportError:
        pass
    except Exception as exc:
        logger.debug("newspaper3k author detection failed for %s: %s", url[:80], exc)
    return None


# ---------------------------------------------------------------------------
# MediastackClient
# ---------------------------------------------------------------------------


class MediastackClient:
    """Client for the Mediastack news API.

    Usage::

        from ..config import get_settings
        settings = get_settings()
        client = MediastackClient(api_key=settings.MEDIASTACK_API_KEY)
        articles = client.fetch(
            sources=["cnn", "fox"],
            keywords="election",
            categories=["general", "business"],
            max_articles=25,
        )
    """

    def __init__(self, api_key: str = "") -> None:
        self.api_key = api_key
        if self.api_key:
            logger.info("Mediastack client initialised (key present)")
        else:
            logger.debug("Mediastack client created without API key")

    # ------------------------------------------------------------------
    # Availability
    # ------------------------------------------------------------------

    def is_available(self) -> bool:
        """Return ``True`` when a non-empty API key has been configured."""
        return bool(self.api_key)

    # ------------------------------------------------------------------
    # Source / category helpers
    # ------------------------------------------------------------------

    @staticmethod
    def get_source_map() -> dict[str, str]:
        return dict(SOURCE_MAP)

    @staticmethod
    def get_categories() -> list[str]:
        return list(CATEGORIES)

    # ------------------------------------------------------------------
    # Core fetch
    # ------------------------------------------------------------------

    def fetch(
        self,
        sources: list[str] | None = None,
        keywords: str | None = None,
        categories: list[str] | None = None,
        max_articles: int = 25,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
        enrich: bool = True,
        languages: list[str] | None = None,
        countries: list[str] | None = None,
        sort: str = "published_desc",
    ) -> list[dict]:
        """Fetch articles from the Mediastack ``/v1/news`` endpoint.

        Args:
            sources: Source keys (from ``SOURCE_MAP``) or raw Mediastack ids.
            keywords: Comma-separated keywords to search for.
            categories: Mediastack category strings (see ``CATEGORIES``).
            max_articles: Maximum articles to return (API max 100 per page).
            from_date: Earliest publish date.
            to_date: Latest publish date.
            enrich: When *True*, attempt newspaper3k enrichment on each URL.
            languages: ISO 639-1 codes (default ``["en"]``).
            countries: ISO 3166-1 alpha-2 country codes.
            sort: ``published_desc`` | ``published_asc`` | ``popularity``.

        Returns:
            List of article dicts in the project's standard format.
        """
        if not self.is_available():
            logger.error("Mediastack API key not configured")
            return []

        # Resolve source keys
        resolved: list[str] = []
        if sources:
            for s in sources:
                resolved.append(SOURCE_MAP.get(s, s))

        params: dict = {
            "access_key": self.api_key,
            "languages": ",".join(languages) if languages else "en",
            "sort": sort,
            "limit": min(max_articles, 100),
        }
        if resolved:
            params["sources"] = ",".join(resolved)
        if keywords:
            params["keywords"] = keywords
        if categories:
            params["categories"] = ",".join(categories)
        if countries:
            params["countries"] = ",".join(countries)
        if from_date:
            params["date"] = from_date.strftime("%Y-%m-%d")
            if to_date:
                params["date"] += f",{to_date.strftime('%Y-%m-%d')}"

        logger.info(
            "Mediastack request: sources=%s, keywords=%s, categories=%s, limit=%d",
            resolved,
            keywords,
            categories,
            max_articles,
        )

        # --- API call with 429 retry ---
        session = _get_session()
        raw_articles: list[dict] = []

        for attempt in range(3):
            try:
                resp = session.get(
                    f"{MEDIASTACK_BASE_URL}/news",
                    params=params,
                    timeout=30,
                )
                if resp.status_code == 429:
                    wait = (attempt + 1) * 5
                    logger.warning("Mediastack 429 rate-limited, retrying in %ds", wait)
                    time.sleep(wait)
                    continue

                if resp.status_code != 200:
                    logger.error("Mediastack HTTP %d: %s", resp.status_code, resp.text[:300])
                    return []

                data = resp.json()
                if "error" in data:
                    err = data["error"]
                    logger.error(
                        "Mediastack API error %s: %s",
                        err.get("code"),
                        err.get("message", "unknown"),
                    )
                    return []

                raw_articles = data.get("data", [])
                break

            except requests.RequestException as exc:
                wait = (attempt + 1) * 4
                logger.warning("Mediastack request error: %s -- retrying in %ds", exc, wait)
                time.sleep(wait)
            except Exception as exc:
                logger.error("Mediastack unexpected error: %s", exc)
                return []

        if not raw_articles:
            logger.info("Mediastack returned 0 articles")
            return []

        # --- Convert & enrich ---
        articles: list[dict] = []
        enriched_count = 0

        for raw in raw_articles:
            converted = self._convert_article(raw)
            if not converted:
                continue

            if enrich:
                url = converted.get("link", "")
                if url:
                    full_text = _fetch_full_text(url)
                    if full_text:
                        converted["full_text"] = full_text
                        converted["full_text_source"] = "newspaper3k"
                        sentences = re.split(r"(?<=[.!?])\s+", full_text.strip())
                        converted["sentences"] = [
                            s.strip() for s in sentences if s.strip()
                        ]
                        enriched_count += 1

                    if not converted.get("author") and url:
                        np_author = _fetch_author_via_newspaper(url)
                        if np_author:
                            converted["author"] = np_author
                            logger.info("newspaper3k detected author: %s", np_author)

            articles.append(converted)

        logger.info(
            "Mediastack: fetched %d articles (%d enriched with newspaper3k)",
            len(articles),
            enriched_count,
        )
        return articles

    # ------------------------------------------------------------------
    # Internal conversion
    # ------------------------------------------------------------------

    def _convert_article(self, raw: dict) -> Optional[dict]:
        """Convert a Mediastack article to the project's standard format."""
        try:
            published_at = raw.get("published_at", "")
            date_iso: Optional[str] = None
            if published_at:
                try:
                    from dateutil import parser as date_parser
                    date_iso = date_parser.parse(published_at).isoformat()
                except (ValueError, TypeError):
                    date_iso = published_at

            api_description = raw.get("description", "") or ""

            article: dict = {
                "title": raw.get("title", ""),
                "author": raw.get("author") or None,
                "date": date_iso,
                "agency": (raw.get("source") or "unknown").capitalize(),
                "link": raw.get("url", ""),
                "api_description": api_description,
                "full_text": api_description,
                "full_text_source": "api",
                "sentences": [],
                "scraped_at": datetime.utcnow().isoformat(),
                "source_type": "mediastack",
                "retrieval_method": "manual",
                "image_url": raw.get("image"),
                "category": raw.get("category"),
                "language": raw.get("language"),
                "country": raw.get("country"),
            }

            if article["full_text"]:
                sentences = re.split(r"(?<=[.!?])\s+", article["full_text"].strip())
                article["sentences"] = [s.strip() for s in sentences if s.strip()]

            return article

        except Exception as exc:
            logger.error("Error converting Mediastack article: %s", exc)
            return None
