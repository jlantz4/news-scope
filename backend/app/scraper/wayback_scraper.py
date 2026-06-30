"""
Wayback Machine scraper for retrieving archived news articles.

Uses the Wayback CDX API (``web.archive.org/cdx/search/cdx``) to discover
archived snapshots, then fetches and parses them with BeautifulSoup.
Optionally delegates to source-specific parsers when available.
"""
import logging
import re
import time
from datetime import datetime
from typing import Optional
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from dateutil import parser as date_parser
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .base import BaseScraper, _clean_author, _extract_jsonld_author
from .news_scraper import SCRAPER_REGISTRY, get_scraper

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)

# Map source keys -> base domains for CDX queries
SOURCE_URLS: dict[str, str] = {
    "cnn": "cnn.com",
    "fox": "foxnews.com",
    "msnbc": "msnbc.com",
    "nytimes": "nytimes.com",
    "nbc": "nbcnews.com",
    "nypost": "nypost.com",
    "breitbart": "breitbart.com",
    "newsmax": "newsmax.com",
}

# Retry / back-off configuration
CDX_MAX_RETRIES = 4
CDX_BACKOFF_BASE = 5        # seconds, multiplied by attempt number
PAGE_FETCH_DELAY = 1.5      # polite delay between archived-page fetches
CDX_REQUEST_TIMEOUT = 45    # seconds per CDX HTTP request

# Transient errors that warrant a retry
_RETRYABLE_EXCEPTIONS = (
    ConnectionResetError,
    ConnectionError,
    ConnectionAbortedError,
    requests.exceptions.ConnectionError,
    requests.exceptions.ChunkedEncodingError,
    requests.exceptions.ReadTimeout,
    requests.exceptions.Timeout,
)

# ---------------------------------------------------------------------------
# HTTP session factory
# ---------------------------------------------------------------------------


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
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update({"User-Agent": USER_AGENT})
    return session


_session: Optional[requests.Session] = None


def _get_session() -> requests.Session:
    global _session
    if _session is None:
        _session = _build_session()
    return _session


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _ts(dt: datetime) -> str:
    """Format *dt* as a Wayback CDX timestamp (``yyyyMMddHHmmss``)."""
    return dt.strftime("%Y%m%d%H%M%S")


def _is_retryable(exc: BaseException) -> bool:
    """Return ``True`` when *exc* looks like a transient network problem."""
    if isinstance(exc, _RETRYABLE_EXCEPTIONS):
        return True
    msg = str(exc).lower()
    retryable_phrases = [
        "429", "too many requests",
        "connection", "reset", "aborted",
        "timeout", "timed out",
        "broken", "forcibly closed",
    ]
    return any(phrase in msg for phrase in retryable_phrases)


def _is_article_url(url: str, source: str) -> bool:
    """Heuristic: does *url* look like a news article (not a homepage/category)?"""
    path = urlparse(url).path.rstrip("/")
    if not path or path.count("/") < 2:
        return False
    skip = [
        "/video/", "/videos/", "/gallery/", "/slideshow/",
        "/category/", "/tag/", "/author/", "/person/",
        "/search", "/login", "/register", "/subscribe",
        ".jpg", ".png", ".gif", ".mp4", ".pdf", ".xml", ".json",
        "/rss", "/feed", "/sitemap",
    ]
    path_lower = path.lower()
    return not any(pat in path_lower for pat in skip)


def _fetch_archived_page(archive_url: str) -> Optional[BeautifulSoup]:
    """Fetch an archived page from the Wayback Machine and return parsed HTML."""
    session = _get_session()
    for attempt in range(3):
        try:
            resp = session.get(archive_url, timeout=30)
            if resp.status_code == 429:
                wait = (attempt + 1) * 5
                logger.warning("429 fetching archived page, waiting %ds", wait)
                time.sleep(wait)
                continue
            resp.raise_for_status()
            return BeautifulSoup(resp.content, "lxml")
        except _RETRYABLE_EXCEPTIONS as exc:
            wait = (attempt + 1) * 4
            logger.warning(
                "Transient error fetching %s: %s -- retrying in %ds",
                archive_url, exc, wait,
            )
            time.sleep(wait)
        except requests.RequestException as exc:
            logger.error("Error fetching archived page %s: %s", archive_url, exc)
            return None
    logger.error("Failed to fetch archived page after retries: %s", archive_url)
    return None


# ---------------------------------------------------------------------------
# CDX API query
# ---------------------------------------------------------------------------


def _cdx_query(
    domain: str,
    start_ts: Optional[str],
    end_ts: Optional[str],
    max_rows: int,
) -> list[list[str]]:
    """Query the Wayback CDX API directly via HTTP.

    Returns a list of CDX rows (each a list of field-value strings):
    ``[urlkey, timestamp, original, mimetype, statuscode, digest, length]``.
    """
    session = _get_session()
    params: dict = {
        "url": domain,
        "matchType": "prefix",
        "output": "json",
        "limit": str(max_rows),
        "filter": ["statuscode:200", "mimetype:text/html"],
        "collapse": "urlkey",
        "fl": "urlkey,timestamp,original,mimetype,statuscode,digest,length",
    }
    if start_ts:
        params["from"] = start_ts
    if end_ts:
        params["to"] = end_ts

    cdx_url = "https://web.archive.org/cdx/search/cdx"

    for attempt in range(CDX_MAX_RETRIES):
        try:
            resp = session.get(cdx_url, params=params, timeout=CDX_REQUEST_TIMEOUT)
            if resp.status_code == 429:
                wait = CDX_BACKOFF_BASE * (attempt + 1)
                logger.warning(
                    "CDX 429, backing off %ds (attempt %d/%d)",
                    wait, attempt + 1, CDX_MAX_RETRIES,
                )
                time.sleep(wait)
                continue
            resp.raise_for_status()
            data = resp.json()
            # First row is the header
            if data and len(data) > 1:
                return data[1:]
            return []
        except _RETRYABLE_EXCEPTIONS as exc:
            wait = CDX_BACKOFF_BASE * (attempt + 1)
            logger.warning(
                "CDX transient error: %s -- retrying in %ds (attempt %d/%d)",
                exc, wait, attempt + 1, CDX_MAX_RETRIES,
            )
            time.sleep(wait)
        except Exception as exc:
            logger.error("CDX query failed: %s", exc)
            return []

    logger.error("CDX query: max retries exceeded")
    return []


# ---------------------------------------------------------------------------
# Snapshot discovery
# ---------------------------------------------------------------------------


def discover_snapshots(
    source: str,
    from_date: Optional[datetime] = None,
    to_date: Optional[datetime] = None,
    max_results: int = 20,
    query: Optional[str] = None,
) -> list[dict]:
    """Query the CDX API for archived snapshots of a news source.

    Args:
        source: Source key (e.g. ``"cnn"``) or full URL.
        from_date: Start of date range.
        to_date: End of date range.
        max_results: Maximum snapshots to return.
        query: Optional path keyword filter.

    Returns:
        List of dicts with ``archive_url``, ``original``, ``timestamp``,
        ``datetime_timestamp``.
    """
    if source in SOURCE_URLS:
        domain = SOURCE_URLS[source]
    elif source.startswith("http"):
        domain = urlparse(source).netloc
    else:
        domain = source

    start_ts = _ts(from_date) if from_date else None
    end_ts = _ts(to_date) if to_date else None
    fetch_limit = max_results * 3

    logger.info(
        "Wayback CDX query: domain=%s, start=%s, end=%s, limit=%d",
        domain, start_ts, end_ts, max_results,
    )

    rows = _cdx_query(domain, start_ts, end_ts, fetch_limit)

    results: list[dict] = []
    for row in rows:
        if len(row) < 3:
            continue
        timestamp = row[1]
        original = row[2]

        if not _is_article_url(original, source):
            continue
        if query and query.lower() not in original.lower():
            continue

        archive_url = f"https://web.archive.org/web/{timestamp}/{original}"
        try:
            dt = datetime.strptime(timestamp[:14], "%Y%m%d%H%M%S")
            dt_iso = dt.isoformat()
        except ValueError:
            dt_iso = None

        results.append({
            "archive_url": archive_url,
            "original": original,
            "timestamp": timestamp,
            "datetime_timestamp": dt_iso,
        })
        if len(results) >= max_results:
            break

    logger.info(
        "Wayback CDX returned %d article snapshots for %s", len(results), source
    )
    return results


# ---------------------------------------------------------------------------
# Generic article parser (for sources without a dedicated scraper)
# ---------------------------------------------------------------------------


def _generic_parse(
    soup: BeautifulSoup,
    url: str,
    source: str,
) -> Optional[dict]:
    """Best-effort article extraction from an archived HTML page."""
    agency = source.upper() if source in SOURCE_URLS else source

    data: dict = {
        "link": url,
        "agency": agency,
        "author": None,
        "date": None,
        "title": None,
        "full_text": None,
        "sentences": [],
        "scraped_at": datetime.utcnow().isoformat(),
        "source_type": "wayback",
    }

    # Title
    h1 = soup.find("h1")
    if h1:
        data["title"] = re.sub(r"\s+", " ", h1.get_text()).strip()
    elif soup.title:
        data["title"] = soup.title.get_text().strip()

    # Author
    data["author"] = _extract_jsonld_author(soup)
    if not data["author"]:
        for attrs in [
            {"name": "author"},
            {"name": "byl"},
            {"property": "article:author"},
            {"name": "dc.creator"},
        ]:
            tag = soup.find("meta", attrs=attrs)
            if tag:
                author = _clean_author(tag.get("content", ""))
                if author:
                    data["author"] = author
                    break
    if not data["author"]:
        el = soup.find(class_=re.compile(r"author|byline", re.I))
        if el:
            data["author"] = _clean_author(el.get_text())
    if not data["author"]:
        rel = soup.find("a", {"rel": "author"})
        if rel:
            data["author"] = _clean_author(rel.get_text())

    # Date
    time_tag = soup.find("time", attrs={"datetime": True})
    if time_tag:
        try:
            data["date"] = date_parser.parse(time_tag["datetime"]).isoformat()
        except (ValueError, TypeError):
            pass
    if not data["date"]:
        meta_date = soup.find("meta", {"property": "article:published_time"})
        if meta_date:
            try:
                data["date"] = date_parser.parse(meta_date["content"]).isoformat()
            except (ValueError, TypeError):
                pass

    # Body text
    paragraphs: list[str] = []
    body = soup.find("article") or soup.find(
        class_=re.compile(r"article.?body|story.?body|post.?content", re.I)
    )
    if body:
        for p in body.find_all("p"):
            text = re.sub(r"\s+", " ", p.get_text()).strip()
            if text and len(text) > 20:
                paragraphs.append(text)
    if not paragraphs:
        for p in soup.find_all("p"):
            text = re.sub(r"\s+", " ", p.get_text()).strip()
            if text and len(text) > 50:
                paragraphs.append(text)

    data["full_text"] = " ".join(paragraphs)
    if data["full_text"]:
        data["sentences"] = [
            s.strip()
            for s in re.split(r"(?<=[.!?])\s+", data["full_text"])
            if s.strip()
        ]

    if data["full_text"] and len(data["full_text"]) > 100:
        return data
    return None


# ---------------------------------------------------------------------------
# WaybackScraper
# ---------------------------------------------------------------------------


class WaybackScraper(BaseScraper):
    """Scraper that retrieves archived articles from the Internet Archive.

    Usage::

        scraper = WaybackScraper()
        articles = scraper.scrape(
            sources=["cnn", "fox"],
            max_articles=10,
            from_date=datetime(2024, 1, 1),
            to_date=datetime(2024, 6, 30),
        )
    """

    def scrape(
        self,
        sources: list[str] | None = None,
        max_articles: int = 10,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
        query: Optional[str] = None,
        progress_callback=None,
    ) -> list[dict]:
        """Discover and scrape archived articles.

        For each source, queries the CDX API to find snapshots, then fetches
        and parses each archived page.  Uses the source-specific parser from
        ``news_scraper`` when available; falls back to a generic parser.

        Args:
            sources: Source keys (e.g. ``["cnn"]``).  Defaults to all in
                ``SOURCE_URLS``.
            max_articles: Maximum articles **per source**.
            from_date: Earliest archive timestamp.
            to_date: Latest archive timestamp.
            query: Optional URL-path keyword filter passed to ``discover_snapshots``.
            progress_callback: Optional ``callable(current, total, message)``.

        Returns:
            List of article dicts with Wayback-specific metadata.
        """
        target_sources = sources or list(SOURCE_URLS.keys())
        all_articles: list[dict] = []

        for src in target_sources:
            logger.info("Wayback scrape: source=%s", src)
            snapshots = discover_snapshots(
                source=src,
                from_date=from_date,
                to_date=to_date,
                max_results=max_articles * 2,
                query=query,
            )
            if not snapshots:
                logger.info("No Wayback snapshots found for %s", src)
                continue

            scraper_inst = get_scraper(src) if src in SCRAPER_REGISTRY else None
            articles: list[dict] = []

            for idx, snap in enumerate(snapshots):
                if len(articles) >= max_articles:
                    break

                if progress_callback:
                    progress_callback(
                        idx + 1,
                        len(snapshots),
                        f"Fetching archived article {idx + 1}/{len(snapshots)}",
                    )

                archive_url = snap["archive_url"]
                original_url = snap["original"]

                # Polite delay between fetches
                if idx > 0:
                    time.sleep(PAGE_FETCH_DELAY)

                soup = _fetch_archived_page(archive_url)
                if not soup:
                    continue

                article: Optional[dict] = None

                # Try source-specific parser first
                if scraper_inst:
                    article = self._parse_with_scraper(scraper_inst, soup, original_url)

                # Fall back to generic parser
                if not article:
                    article = _generic_parse(soup, original_url, src)

                if article:
                    article["source_type"] = "wayback"
                    article["retrieval_method"] = "manual"
                    article["wayback_url"] = archive_url
                    article["wayback_timestamp"] = snap.get("datetime_timestamp")
                    articles.append(article)

            logger.info(
                "Scraped %d articles from Wayback Machine for %s",
                len(articles), src,
            )
            all_articles.extend(articles)

        return all_articles

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_with_scraper(
        scraper_inst,
        soup: BeautifulSoup,
        original_url: str,
    ) -> Optional[dict]:
        """Use a source-specific scraper to parse pre-fetched HTML.

        Temporarily replaces ``fetch_page`` so the scraper uses our
        already-downloaded soup instead of making a live HTTP request.
        """
        original_fetch = scraper_inst.fetch_page

        def mock_fetch(url, **kwargs):
            return soup

        try:
            scraper_inst.fetch_page = mock_fetch
            return scraper_inst.scrape_article(original_url)
        except Exception as exc:
            logger.error(
                "Source-specific parse failed for %s: %s", original_url, exc
            )
            return None
        finally:
            scraper_inst.fetch_page = original_fetch
