"""
BeautifulSoup scrapers for 8 major news sources.

Each source has a dedicated class that inherits from ``BaseScraper`` and
provides source-specific link discovery and article parsing logic.  The
``NewsScraper`` facade exposes a single ``scrape()`` entry-point that
delegates to the appropriate per-source class.
"""
import logging
import re
from datetime import datetime
from typing import Optional

from bs4 import BeautifulSoup
from dateutil import parser as date_parser

from .base import BaseScraper, _clean_author, _extract_jsonld_author

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Per-source scrapers
# ---------------------------------------------------------------------------


class _SourceScraper(BaseScraper):
    """Thin intermediate class shared by all per-source scrapers.

    Subclasses must set ``BASE_URL`` and ``AGENCY``, and implement
    ``get_article_links()`` and ``scrape_article()``.
    """

    BASE_URL: str = ""
    AGENCY: str = ""

    # -- shared helpers used by every scrape_article() implementation -------

    def _init_article_data(self, url: str) -> dict:
        """Return a skeleton article dict pre-populated with common fields."""
        return {
            "link": url,
            "agency": self.AGENCY,
            "author": None,
            "date": None,
            "title": None,
            "full_text": None,
            "sentences": [],
            "scraped_at": datetime.utcnow().isoformat(),
            "source_type": "scraped",
            "retrieval_method": "manual",
            "parser_used": self.__class__.__name__,
            "fallback_depth": 0,
            "is_partial": False,
            "has_author": False,
            "has_date": False,
            "missing_fields": [],
        }

    def _extract_title(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract article title from ``<h1>`` or ``og:title`` meta tag."""
        h1 = soup.find("h1")
        if h1:
            return self.clean_text(h1.get_text())
        og = soup.find("meta", {"property": "og:title"})
        if og:
            return self.clean_text(og.get("content", ""))
        return None

    def _extract_date_time_tag(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract date from ``<time datetime=...>``."""
        time_tag = soup.find("time")
        if time_tag:
            dt_attr = time_tag.get("datetime")
            if dt_attr:
                try:
                    return date_parser.parse(dt_attr).isoformat()
                except (ValueError, TypeError):
                    pass
        return None

    def _extract_date_meta(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract date from ``article:published_time`` meta tag."""
        meta = soup.find("meta", {"property": "article:published_time"})
        if meta:
            try:
                return date_parser.parse(meta.get("content", "")).isoformat()
            except (ValueError, TypeError):
                pass
        return None

    def _extract_date_from_url(self, url: str) -> Optional[str]:
        """Extract date from a URL containing ``/YYYY/MM/DD/``."""
        m = re.search(r"/(\d{4})/(\d{2})/(\d{2})/", url)
        if m:
            try:
                return datetime(
                    int(m.group(1)), int(m.group(2)), int(m.group(3))
                ).isoformat()
            except ValueError:
                pass
        return None

    def _extract_body(
        self,
        soup: BeautifulSoup,
        container_selector: Optional[tuple[str, dict]] = None,
    ) -> str:
        """Extract body paragraphs from the page.

        Tries ``container_selector`` first, then ``<article>``, then all
        ``<p>`` tags as a last resort.

        Args:
            soup: Parsed HTML.
            container_selector: Optional ``(tag, attrs_dict)`` pair for the
                primary content container (e.g. ``("div", {"class": re.compile(...)})``).

        Returns:
            Joined paragraph text.
        """
        paragraphs: list[str] = []

        # Strategy 1: caller-specified container
        article_body: Optional[BeautifulSoup] = None
        if container_selector:
            tag, attrs = container_selector
            article_body = soup.find(tag, attrs)

        # Strategy 2: <article>
        if not article_body:
            article_body = soup.find("article")

        if article_body:
            for p in article_body.find_all("p"):
                text = self.clean_text(p.get_text())
                if text and len(text) > 20:
                    paragraphs.append(text)

        # Strategy 3: all <p> tags
        if not paragraphs:
            for p in soup.find_all("p"):
                text = self.clean_text(p.get_text())
                if text and len(text) > 50:
                    paragraphs.append(text)

        return " ".join(paragraphs)

    def _finalize(self, article_data: dict) -> Optional[dict]:
        """Populate computed fields and return *None* if content is too thin."""
        article_data["has_author"] = article_data["author"] is not None
        article_data["has_date"] = article_data["date"] is not None
        missing: list[str] = []
        if not article_data["has_author"]:
            missing.append("author")
        if not article_data["has_date"]:
            missing.append("date")
        if not article_data["title"]:
            missing.append("title")
        article_data["missing_fields"] = missing
        article_data["is_partial"] = bool(missing)

        if article_data["full_text"] and len(article_data["full_text"]) > 100:
            return article_data
        return None

    # -- abstract interface for the facade ----------------------------------

    def get_article_links(self, section_url: Optional[str] = None) -> list[str]:
        raise NotImplementedError

    def scrape_article(self, url: str) -> Optional[dict]:
        raise NotImplementedError

    # BaseScraper.scrape() — not used directly on per-source scrapers
    def scrape(
        self,
        sources: list[str] | None = None,
        max_articles: int = 10,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
    ) -> list[dict]:
        raise NotImplementedError("Use NewsScraper.scrape() instead.")


# ---------------------------------------------------------------------------
# CNN
# ---------------------------------------------------------------------------


class CNNScraper(_SourceScraper):
    BASE_URL = "https://www.cnn.com"
    AGENCY = "CNN"

    def get_article_links(self, section_url: Optional[str] = None) -> list[str]:
        url = section_url or self.BASE_URL
        soup = self.fetch_page(url)
        if not soup:
            return []
        links: set[str] = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if re.search(r"/\d{4}/\d{2}/\d{2}/", href):
                if href.startswith("/"):
                    href = self.BASE_URL + href
                if href.startswith(self.BASE_URL):
                    links.add(href)
        return list(links)[:20]

    def scrape_article(self, url: str) -> Optional[dict]:
        soup = self.fetch_page(url)
        if not soup:
            return None
        data = self._init_article_data(url)
        data["title"] = self._extract_title(soup)

        # Author: CNN-specific selectors, then robust fallback
        tag = soup.find("span", class_=re.compile(r"byline", re.I))
        if not tag:
            tag = soup.find("a", class_=re.compile(r"author", re.I))
        if tag:
            data["author"] = _clean_author(tag.get_text())
        if not data["author"]:
            data["author"] = self.extract_author_robust(soup)

        # Date
        data["date"] = (
            self._extract_date_time_tag(soup)
            or self._extract_date_from_url(url)
            or self._extract_date_meta(soup)
        )

        data["full_text"] = self._extract_body(soup)
        data["sentences"] = self.split_into_sentences(data["full_text"])
        return self._finalize(data)


# ---------------------------------------------------------------------------
# FOX News
# ---------------------------------------------------------------------------


class FOXScraper(_SourceScraper):
    BASE_URL = "https://www.foxnews.com"
    AGENCY = "FOX News"

    def get_article_links(self, section_url: Optional[str] = None) -> list[str]:
        url = section_url or self.BASE_URL
        soup = self.fetch_page(url)
        if not soup:
            return []
        links: set[str] = set()
        sections = ("/politics/", "/us/", "/media/", "/opinion/")
        skip = ("/video/", "/category/", "/person/", "#")
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if any(s in href for s in sections):
                if href.startswith("/"):
                    href = self.BASE_URL + href
                if href.startswith(self.BASE_URL) and not any(x in href for x in skip):
                    links.add(href)
        return list(links)[:20]

    def scrape_article(self, url: str) -> Optional[dict]:
        soup = self.fetch_page(url)
        if not soup:
            return None
        data = self._init_article_data(url)
        data["title"] = self._extract_title(soup)

        tag = soup.find("span", class_=re.compile(r"author", re.I))
        if not tag:
            tag = soup.find("a", {"rel": "author"})
        if tag:
            data["author"] = _clean_author(tag.get_text())
        if not data["author"]:
            data["author"] = self.extract_author_robust(soup)

        data["date"] = (
            self._extract_date_time_tag(soup)
            or self._extract_date_meta(soup)
        )

        data["full_text"] = self._extract_body(
            soup,
            container_selector=("div", {"class": re.compile(r"article-body", re.I)}),
        )
        data["sentences"] = self.split_into_sentences(data["full_text"])
        return self._finalize(data)


# ---------------------------------------------------------------------------
# MSNBC
# ---------------------------------------------------------------------------


class MSNBCScraper(_SourceScraper):
    BASE_URL = "https://www.msnbc.com"
    AGENCY = "MSNBC"

    def get_article_links(self, section_url: Optional[str] = None) -> list[str]:
        url = section_url or self.BASE_URL
        soup = self.fetch_page(url)
        if not soup:
            return []
        links: set[str] = set()
        sections = ("/news/", "/opinion/", "/politics/", "/shows/")
        skip = ("/video/", "#", "/live-blog/")
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if any(s in href for s in sections):
                if href.startswith("/"):
                    href = self.BASE_URL + href
                if (
                    href.startswith(self.BASE_URL)
                    or href.startswith("https://www.msnbc.com")
                ) and not any(x in href for x in skip):
                    links.add(href)
        return list(links)[:20]

    def scrape_article(self, url: str) -> Optional[dict]:
        soup = self.fetch_page(url)
        if not soup:
            return None
        data = self._init_article_data(url)
        data["title"] = self._extract_title(soup)

        for tag_name, cls in [("span", r"byline|author"), ("a", r"author")]:
            el = soup.find(tag_name, class_=re.compile(cls, re.I))
            if el:
                author = _clean_author(el.get_text())
                if author:
                    data["author"] = author
                    break
        if not data["author"]:
            data["author"] = self.extract_author_robust(soup)

        data["date"] = (
            self._extract_date_time_tag(soup)
            or self._extract_date_meta(soup)
        )

        data["full_text"] = self._extract_body(
            soup,
            container_selector=(
                "div",
                {"class": re.compile(r"article-body|entry-content", re.I)},
            ),
        )
        data["sentences"] = self.split_into_sentences(data["full_text"])
        return self._finalize(data)


# ---------------------------------------------------------------------------
# New York Times
# ---------------------------------------------------------------------------


class NYTimesScraper(_SourceScraper):
    BASE_URL = "https://www.nytimes.com"
    AGENCY = "New York Times"

    def get_article_links(self, section_url: Optional[str] = None) -> list[str]:
        url = section_url or self.BASE_URL
        soup = self.fetch_page(url)
        if not soup:
            return []
        links: set[str] = set()
        skip = ("/video/", "/interactive/", "/live/")
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if re.search(r"/\d{4}/\d{2}/\d{2}/", href):
                if href.startswith("/"):
                    href = self.BASE_URL + href
                if href.startswith(self.BASE_URL) and not any(x in href for x in skip):
                    links.add(href)
        return list(links)[:20]

    def scrape_article(self, url: str) -> Optional[dict]:
        soup = self.fetch_page(url)
        if not soup:
            return None
        data = self._init_article_data(url)
        data["title"] = self._extract_title(soup)

        # NYT uses <meta name="byl"> for byline
        meta_author = soup.find("meta", {"name": "byl"})
        if meta_author:
            data["author"] = _clean_author(meta_author.get("content", ""))
        if not data["author"]:
            byline = soup.find("span", class_=re.compile(r"byline", re.I))
            if byline:
                data["author"] = _clean_author(byline.get_text())
        if not data["author"]:
            data["author"] = self.extract_author_robust(soup)

        data["date"] = (
            self._extract_date_from_url(url)
            or self._extract_date_meta(soup)
        )

        # NYT uses paragraph class names
        paragraphs: list[str] = []
        article_body = soup.find("article")
        if article_body:
            for p in article_body.find_all("p", class_=re.compile(r"paragraph", re.I)):
                text = self.clean_text(p.get_text())
                if text and len(text) > 20:
                    paragraphs.append(text)
        if not paragraphs:
            for p in soup.find_all("p"):
                text = self.clean_text(p.get_text())
                if text and len(text) > 50:
                    paragraphs.append(text)
        data["full_text"] = " ".join(paragraphs)
        data["sentences"] = self.split_into_sentences(data["full_text"])
        return self._finalize(data)


# ---------------------------------------------------------------------------
# NBC News
# ---------------------------------------------------------------------------


class NBCNewsScraper(_SourceScraper):
    BASE_URL = "https://www.nbcnews.com"
    AGENCY = "NBC News"

    def get_article_links(self, section_url: Optional[str] = None) -> list[str]:
        url = section_url or self.BASE_URL
        soup = self.fetch_page(url)
        if not soup:
            return []
        links: set[str] = set()
        sections = ("/politics/", "/news/", "/business/", "/health/")
        skip = ("/video/", "/live-blog/", "#")
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if any(s in href for s in sections):
                if href.startswith("/"):
                    href = self.BASE_URL + href
                if href.startswith(self.BASE_URL) and not any(x in href for x in skip):
                    links.add(href)
        return list(links)[:20]

    def scrape_article(self, url: str) -> Optional[dict]:
        soup = self.fetch_page(url)
        if not soup:
            return None
        data = self._init_article_data(url)
        data["title"] = self._extract_title(soup)

        for tag_name, cls in [("span", r"byline|author"), ("a", r"author")]:
            el = soup.find(tag_name, class_=re.compile(cls, re.I))
            if el:
                author = _clean_author(el.get_text())
                if author:
                    data["author"] = author
                    break
        if not data["author"]:
            data["author"] = self.extract_author_robust(soup)

        data["date"] = (
            self._extract_date_time_tag(soup)
            or self._extract_date_meta(soup)
        )

        data["full_text"] = self._extract_body(
            soup,
            container_selector=("div", {"class": re.compile(r"article-body", re.I)}),
        )
        data["sentences"] = self.split_into_sentences(data["full_text"])
        return self._finalize(data)


# ---------------------------------------------------------------------------
# NY Post
# ---------------------------------------------------------------------------


class NYPostScraper(_SourceScraper):
    BASE_URL = "https://nypost.com"
    AGENCY = "New York Post"

    def get_article_links(self, section_url: Optional[str] = None) -> list[str]:
        url = section_url or self.BASE_URL
        soup = self.fetch_page(url)
        if not soup:
            return []
        links: set[str] = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if re.search(r"/\d{4}/\d{2}/\d{2}/", href):
                if href.startswith("/"):
                    href = self.BASE_URL + href
                if (
                    href.startswith(self.BASE_URL)
                    or href.startswith("https://nypost.com")
                ) and "/video/" not in href and "#" not in href:
                    links.add(href)
        return list(links)[:20]

    def scrape_article(self, url: str) -> Optional[dict]:
        soup = self.fetch_page(url)
        if not soup:
            return None
        data = self._init_article_data(url)
        data["title"] = self._extract_title(soup)

        tag = soup.find("p", class_=re.compile(r"byline", re.I))
        if not tag:
            tag = soup.find("span", class_=re.compile(r"author", re.I))
        if tag:
            data["author"] = _clean_author(tag.get_text())
        if not data["author"]:
            data["author"] = self.extract_author_robust(soup)

        data["date"] = (
            self._extract_date_from_url(url)
            or self._extract_date_meta(soup)
        )

        data["full_text"] = self._extract_body(
            soup,
            container_selector=(
                "div",
                {"class": re.compile(r"entry-content|article-content", re.I)},
            ),
        )
        data["sentences"] = self.split_into_sentences(data["full_text"])
        return self._finalize(data)


# ---------------------------------------------------------------------------
# Breitbart
# ---------------------------------------------------------------------------


class BreitbartScraper(_SourceScraper):
    BASE_URL = "https://www.breitbart.com"
    AGENCY = "Breitbart"

    def get_article_links(self, section_url: Optional[str] = None) -> list[str]:
        url = section_url or self.BASE_URL
        soup = self.fetch_page(url)
        if not soup:
            return []
        links: set[str] = set()
        sections = ("/politics/", "/news/", "/economy/", "/national-security/")
        skip = ("/video/", "/clips/", "#")
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if any(s in href for s in sections):
                if href.startswith("/"):
                    href = self.BASE_URL + href
                if href.startswith(self.BASE_URL) and not any(x in href for x in skip):
                    links.add(href)
        return list(links)[:20]

    def scrape_article(self, url: str) -> Optional[dict]:
        soup = self.fetch_page(url)
        if not soup:
            return None
        data = self._init_article_data(url)
        data["title"] = self._extract_title(soup)

        tag = soup.find("a", class_=re.compile(r"byline|author", re.I))
        if not tag:
            tag = soup.find("span", class_=re.compile(r"author", re.I))
        if tag:
            data["author"] = _clean_author(tag.get_text())
        if not data["author"]:
            data["author"] = self.extract_author_robust(soup)

        data["date"] = (
            self._extract_date_time_tag(soup)
            or self._extract_date_meta(soup)
        )

        data["full_text"] = self._extract_body(
            soup,
            container_selector=("div", {"class": re.compile(r"entry-content", re.I)}),
        )
        data["sentences"] = self.split_into_sentences(data["full_text"])
        return self._finalize(data)


# ---------------------------------------------------------------------------
# Newsmax
# ---------------------------------------------------------------------------


class NewsmaxScraper(_SourceScraper):
    BASE_URL = "https://www.newsmax.com"
    AGENCY = "Newsmax"

    def get_article_links(self, section_url: Optional[str] = None) -> list[str]:
        url = section_url or self.BASE_URL
        soup = self.fetch_page(url)
        if not soup:
            return []
        links: set[str] = set()
        sections = ("/politics/", "/newsfront/", "/us/", "/world/")
        skip = ("/video/", "#")
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if any(s in href for s in sections):
                if href.startswith("/"):
                    href = self.BASE_URL + href
                if href.startswith(self.BASE_URL) and not any(x in href for x in skip):
                    links.add(href)
        return list(links)[:20]

    def scrape_article(self, url: str) -> Optional[dict]:
        soup = self.fetch_page(url)
        if not soup:
            return None
        data = self._init_article_data(url)
        data["title"] = self._extract_title(soup)

        tag = soup.find("div", class_=re.compile(r"author|byline", re.I))
        if not tag:
            tag = soup.find("span", class_=re.compile(r"author", re.I))
        if tag:
            data["author"] = _clean_author(tag.get_text())
        if not data["author"]:
            data["author"] = self.extract_author_robust(soup)

        data["date"] = (
            self._extract_date_time_tag(soup)
            or self._extract_date_meta(soup)
        )

        data["full_text"] = self._extract_body(
            soup,
            container_selector=(
                "div",
                {"class": re.compile(r"article-body|MainCopy", re.I)},
            ),
        )
        data["sentences"] = self.split_into_sentences(data["full_text"])
        return self._finalize(data)


# ---------------------------------------------------------------------------
# Scraper registry & facade
# ---------------------------------------------------------------------------

SCRAPER_REGISTRY: dict[str, type[_SourceScraper]] = {
    "cnn": CNNScraper,
    "fox": FOXScraper,
    "msnbc": MSNBCScraper,
    "nytimes": NYTimesScraper,
    "nbc": NBCNewsScraper,
    "nypost": NYPostScraper,
    "breitbart": BreitbartScraper,
    "newsmax": NewsmaxScraper,
}


def get_scraper(source: str) -> Optional[_SourceScraper]:
    """Return an instance of the scraper for *source*, or ``None``."""
    cls = SCRAPER_REGISTRY.get(source.lower())
    return cls() if cls else None


def get_all_scrapers() -> list[_SourceScraper]:
    """Return fresh instances of every registered scraper."""
    return [cls() for cls in SCRAPER_REGISTRY.values()]


# ---------------------------------------------------------------------------
# Date-range helpers
# ---------------------------------------------------------------------------


def _parse_article_date(article: dict) -> Optional[datetime]:
    """Parse an article's ``date`` field into a ``datetime``, or ``None``."""
    raw = article.get("date")
    if not raw:
        return None
    try:
        return date_parser.parse(raw)
    except (ValueError, TypeError):
        return None


def _article_in_date_range(
    article: dict,
    from_date: Optional[datetime] = None,
    to_date: Optional[datetime] = None,
) -> bool:
    """Return ``True`` when *article* falls within the given date window.

    Articles with unparseable or missing dates are included by default.
    """
    if not from_date and not to_date:
        return True
    dt = _parse_article_date(article)
    if dt is None:
        return True
    if dt.tzinfo is not None:
        dt = dt.replace(tzinfo=None)
    if from_date and dt < from_date:
        return False
    if to_date and dt > to_date:
        return False
    return True


# ---------------------------------------------------------------------------
# NewsScraper facade
# ---------------------------------------------------------------------------


class NewsScraper(BaseScraper):
    """High-level facade that dispatches scraping to per-source scrapers.

    Usage::

        ns = NewsScraper()
        articles = ns.scrape(sources=["cnn", "fox"], max_articles=5)
    """

    def scrape(
        self,
        sources: list[str] | None = None,
        max_articles: int = 10,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
    ) -> list[dict]:
        """Scrape articles from all or selected sources.

        Args:
            sources: Source keys (e.g. ``["cnn", "fox"]``).  When *None*,
                all registered sources are scraped.
            max_articles: Maximum articles **per source**.
            from_date: Only include articles on or after this date.
            to_date: Only include articles on or before this date.

        Returns:
            Flat list of article dicts from every requested source.
        """
        all_articles: list[dict] = []

        if sources:
            scrapers = [get_scraper(s) for s in sources]
            scrapers = [s for s in scrapers if s is not None]
        else:
            scrapers = get_all_scrapers()

        for scraper in scrapers:
            logger.info("Scraping %s ...", scraper.AGENCY)
            try:
                links = scraper.get_article_links()
                logger.info(
                    "Found %d article links from %s", len(links), scraper.AGENCY
                )
                count = 0
                for link in links:
                    if count >= max_articles:
                        break
                    try:
                        article = scraper.scrape_article(link)
                        if article and _article_in_date_range(article, from_date, to_date):
                            all_articles.append(article)
                            count += 1
                            logger.info(
                                "Scraped: %s ...",
                                article.get("title", "Unknown")[:50],
                            )
                        elif article:
                            logger.info(
                                "Skipped (outside date range): %s",
                                article.get("title", "Unknown")[:50],
                            )
                    except Exception as exc:
                        logger.error("Error scraping %s: %s", link, exc)
            except Exception as exc:
                logger.error("Error getting links from %s: %s", scraper.AGENCY, exc)

        return all_articles
