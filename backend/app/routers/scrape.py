"""Scraping endpoints — trigger BS4, NewsAPI, Mediastack, Wayback scraping."""
import logging
from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

from ..auth import require_api_token
from ..database import get_db
from ..schemas import ScrapeRequest
from ..models import Article
from ..schemas import ArticleCreate

logger = logging.getLogger(__name__)
router = APIRouter(dependencies=[Depends(require_api_token)])


def _save_articles(db: Session, articles: list[dict], source_type: str) -> dict:
    """Validate and save scraped articles, deduplicating by link."""
    saved = 0
    skipped = 0
    for raw in articles:
        raw["source_type"] = source_type
        try:
            validated = ArticleCreate(**raw)
        except Exception as e:
            logger.warning(f"Validation failed: {e}")
            continue

        existing = db.query(Article).filter(Article.link == validated.link).first()
        if existing:
            skipped += 1
            continue

        article = Article(**validated.model_dump())
        db.add(article)
        saved += 1

    db.commit()
    return {"saved": saved, "skipped": skipped, "total": len(articles)}


def _scrape_bs4_task(sources: list[str], max_articles: int, from_date: str | None, to_date: str | None):
    """Background task for BS4 scraping."""
    from ..database import SessionLocal
    from ..scraper.news_scraper import NewsScraper

    db = SessionLocal()
    try:
        scraper = NewsScraper()
        articles = scraper.scrape(
            sources=sources or None,
            max_articles=max_articles,
            from_date=from_date,
            to_date=to_date,
        )
        result = _save_articles(db, articles, "scraped")
        logger.info(f"BS4 scrape complete: {result}")
    except Exception as e:
        logger.error(f"BS4 scrape error: {e}")
    finally:
        db.close()


def _newsapi_task(sources: list[str], max_articles: int, keywords: str | None, from_date: str | None, to_date: str | None, enrich: bool):
    from ..database import SessionLocal
    from ..scraper.newsapi_client import NewsAPIClient

    db = SessionLocal()
    try:
        client = NewsAPIClient()
        articles = client.fetch(
            sources=sources or None,
            keywords=keywords,
            max_articles=max_articles,
            from_date=from_date,
            to_date=to_date,
            enrich=enrich,
        )
        result = _save_articles(db, articles, "newsapi")
        logger.info(f"NewsAPI pull complete: {result}")
    except Exception as e:
        logger.error(f"NewsAPI error: {e}")
    finally:
        db.close()


def _mediastack_task(sources: list[str], max_articles: int, keywords: str | None, categories: str | None, from_date: str | None, to_date: str | None, enrich: bool):
    from ..database import SessionLocal
    from ..scraper.mediastack_client import MediastackClient

    db = SessionLocal()
    try:
        client = MediastackClient()
        articles = client.fetch(
            sources=sources or None,
            keywords=keywords,
            categories=categories,
            max_articles=max_articles,
            from_date=from_date,
            to_date=to_date,
            enrich=enrich,
        )
        result = _save_articles(db, articles, "mediastack")
        logger.info(f"Mediastack pull complete: {result}")
    except Exception as e:
        logger.error(f"Mediastack error: {e}")
    finally:
        db.close()


def _wayback_task(sources: list[str], max_articles: int, from_date: str | None, to_date: str | None):
    from ..database import SessionLocal
    from ..scraper.wayback_scraper import WaybackScraper

    db = SessionLocal()
    try:
        scraper = WaybackScraper()
        articles = scraper.scrape(
            sources=sources or None,
            max_articles=max_articles,
            from_date=from_date,
            to_date=to_date,
        )
        result = _save_articles(db, articles, "wayback")
        logger.info(f"Wayback scrape complete: {result}")
    except Exception as e:
        logger.error(f"Wayback error: {e}")
    finally:
        db.close()


@router.post("/bs4")
def scrape_bs4(req: ScrapeRequest, background_tasks: BackgroundTasks):
    background_tasks.add_task(
        _scrape_bs4_task, req.sources, req.max_articles, req.from_date, req.to_date
    )
    return {"status": "started", "method": "bs4", "sources": req.sources}


@router.post("/newsapi")
def scrape_newsapi(req: ScrapeRequest, background_tasks: BackgroundTasks):
    background_tasks.add_task(
        _newsapi_task, req.sources, req.max_articles, req.keywords,
        req.from_date, req.to_date, req.enrich
    )
    return {"status": "started", "method": "newsapi"}


@router.post("/mediastack")
def scrape_mediastack(req: ScrapeRequest, background_tasks: BackgroundTasks):
    background_tasks.add_task(
        _mediastack_task, req.sources, req.max_articles, req.keywords,
        req.categories, req.from_date, req.to_date, req.enrich
    )
    return {"status": "started", "method": "mediastack"}


@router.post("/wayback")
def scrape_wayback(req: ScrapeRequest, background_tasks: BackgroundTasks):
    background_tasks.add_task(
        _wayback_task, req.sources, req.max_articles, req.from_date, req.to_date
    )
    return {"status": "started", "method": "wayback"}
