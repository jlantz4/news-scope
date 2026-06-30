"""
NewsAPI client for fetching articles from newsapi.org.

Wraps the ``newsapi-python`` SDK and optionally enriches articles with
full-text extraction via ``newspaper3k``.
"""
import logging
import re
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Newspaper3k helpers
# ---------------------------------------------------------------------------

_NEWSPAPER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)


def _fetch_full_text(url: str, timeout: int = 15) -> Optional[str]:
    """Fetch the full article text from *url* using newspaper3k.

    Returns the extracted text when it exceeds 200 characters, otherwise
    ``None``.
    """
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
            logger.warning(
                "newspaper3k got only %d chars from %s -- too short, discarding",
                len(text),
                url[:80],
            )
            return None
    except ImportError:
        logger.error("newspaper3k is not installed. Install with: pip install newspaper3k")
    except Exception as exc:
        logger.warning("newspaper3k failed for %s: %s: %s", url[:80], type(exc).__name__, exc)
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
# NewsAPIClient
# ---------------------------------------------------------------------------


class NewsAPIClient:
    """Client for interacting with the NewsAPI service (newsapi.org).

    Usage::

        from ..config import get_settings
        settings = get_settings()
        client = NewsAPIClient(api_key=settings.NEWSAPI_KEY)
        articles = client.fetch(max_articles=20, enrich=True)
    """

    def __init__(self, api_key: str = "") -> None:
        self.api_key = api_key
        self._client = None

        if self.api_key:
            try:
                from newsapi import NewsApiClient
                self._client = NewsApiClient(api_key=self.api_key)
                logger.info("NewsAPI client initialised successfully")
            except ImportError:
                logger.warning(
                    "newsapi-python package not installed. "
                    "Install with: pip install newsapi-python"
                )
            except Exception as exc:
                logger.error("Error initialising NewsAPI client: %s", exc)

    # ------------------------------------------------------------------
    # Availability
    # ------------------------------------------------------------------

    def is_available(self) -> bool:
        """Return ``True`` when the underlying SDK client is ready."""
        return self._client is not None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def fetch(
        self,
        sources: list[str] | None = None,
        keywords: str | None = None,
        max_articles: int = 20,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
        enrich: bool = True,
    ) -> list[dict]:
        """Fetch articles from NewsAPI.

        Tries ``/v2/top-headlines`` first; falls back to ``/v2/everything``
        when *sources* or date-range parameters are supplied.

        Args:
            sources: NewsAPI source IDs (e.g. ``["cnn", "bbc-news"]``).
            keywords: Free-text search query.
            max_articles: Maximum articles to return (API max 100).
            from_date: Start date.
            to_date: End date.
            enrich: When *True*, use newspaper3k to fetch full article text.

        Returns:
            List of article dicts in the project's standard format.
        """
        if not self.is_available():
            logger.error("NewsAPI client not available")
            return []

        try:
            params: dict = {
                "page_size": min(max_articles, 100),
                "language": "en",
            }
            if sources:
                params["sources"] = ",".join(sources)
            if keywords:
                params["q"] = keywords
            if from_date:
                params["from_param"] = from_date.strftime("%Y-%m-%d")
            if to_date:
                params["to"] = to_date.strftime("%Y-%m-%d")

            # Decide endpoint
            use_everything = bool(sources or from_date or to_date)

            if use_everything:
                response = self._client.get_everything(**params)
            else:
                # top-headlines doesn't support date ranges
                params.pop("from_param", None)
                params.pop("to", None)
                params["country"] = "us"
                response = self._client.get_top_headlines(**params)

            if response.get("status") != "ok":
                logger.error(
                    "NewsAPI error: %s", response.get("message", "Unknown error")
                )
                return []

            # Convert & optionally enrich
            articles: list[dict] = []
            enriched_count = 0
            for raw in response.get("articles", []):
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
                "Fetched %d articles from NewsAPI (%d enriched with newspaper3k)",
                len(articles),
                enriched_count,
            )
            return articles

        except Exception as exc:
            logger.error("Error fetching articles from NewsAPI: %s", exc)
            return []

    # ------------------------------------------------------------------
    # Internal conversion
    # ------------------------------------------------------------------

    def _convert_article(self, raw: dict) -> Optional[dict]:
        """Convert a raw NewsAPI article dict to the project's standard format."""
        try:
            source = raw.get("source", {})
            agency = source.get("name", "Unknown")

            published_at = raw.get("publishedAt", "")
            date: Optional[str] = None
            if published_at:
                try:
                    date = datetime.fromisoformat(
                        published_at.replace("Z", "+00:00")
                    ).isoformat()
                except (ValueError, TypeError):
                    date = published_at

            api_description = raw.get("description", "") or ""
            api_content = raw.get("content", "") or ""

            article: dict = {
                "title": raw.get("title", ""),
                "author": raw.get("author") or None,
                "date": date,
                "agency": agency,
                "link": raw.get("url", ""),
                "api_description": api_description,
                "api_content": api_content,
                "full_text": api_description or api_content,
                "full_text_source": "api",
                "sentences": [],
                "scraped_at": datetime.utcnow().isoformat(),
                "source_type": "newsapi",
                "retrieval_method": "manual",
                "image_url": raw.get("urlToImage"),
            }

            if article["full_text"]:
                sentences = re.split(r"(?<=[.!?])\s+", article["full_text"].strip())
                article["sentences"] = [s.strip() for s in sentences if s.strip()]

            return article

        except Exception as exc:
            logger.error("Error converting NewsAPI article: %s", exc)
            return None
