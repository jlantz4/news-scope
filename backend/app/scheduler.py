"""APScheduler background jobs for periodic scraping."""
import logging
from apscheduler.schedulers.background import BackgroundScheduler

from .config import get_settings

logger = logging.getLogger(__name__)
_scheduler: BackgroundScheduler | None = None


def _scrape_all_sources():
    """Scheduled job: scrape all 8 BS4 sources."""
    from .database import SessionLocal
    from .scraper.news_scraper import NewsScraper
    from .routers.scrape import _save_articles

    logger.info("Scheduled: scraping all BS4 sources")
    db = SessionLocal()
    try:
        scraper = NewsScraper()
        articles = scraper.scrape(max_articles=10)
        result = _save_articles(db, articles, "scraped")
        logger.info(f"Scheduled BS4 scrape: {result}")
    except Exception as e:
        logger.error(f"Scheduled BS4 scrape error: {e}")
    finally:
        db.close()


def _pull_newsapi():
    """Scheduled job: pull from NewsAPI."""
    from .database import SessionLocal
    from .scraper.newsapi_client import NewsAPIClient
    from .routers.scrape import _save_articles

    logger.info("Scheduled: pulling from NewsAPI")
    db = SessionLocal()
    try:
        client = NewsAPIClient()
        articles = client.fetch(max_articles=20, enrich=True)
        result = _save_articles(db, articles, "newsapi")
        logger.info(f"Scheduled NewsAPI pull: {result}")
    except Exception as e:
        logger.error(f"Scheduled NewsAPI error: {e}")
    finally:
        db.close()


def _pull_mediastack():
    """Scheduled job: pull from Mediastack."""
    from .database import SessionLocal
    from .scraper.mediastack_client import MediastackClient
    from .routers.scrape import _save_articles

    logger.info("Scheduled: pulling from Mediastack")
    db = SessionLocal()
    try:
        client = MediastackClient()
        articles = client.fetch(max_articles=25, enrich=True)
        result = _save_articles(db, articles, "mediastack")
        logger.info(f"Scheduled Mediastack pull: {result}")
    except Exception as e:
        logger.error(f"Scheduled Mediastack error: {e}")
    finally:
        db.close()


def start_scheduler():
    global _scheduler
    settings = get_settings()
    _scheduler = BackgroundScheduler()

    _scheduler.add_job(
        _scrape_all_sources,
        "interval",
        hours=settings.SCRAPE_INTERVAL_HOURS,
        id="scrape_all_bs4",
        name="Scrape all BS4 sources",
    )
    _scheduler.add_job(
        _pull_newsapi,
        "interval",
        hours=settings.NEWSAPI_INTERVAL_HOURS,
        id="pull_newsapi",
        name="Pull NewsAPI",
    )
    _scheduler.add_job(
        _pull_mediastack,
        "interval",
        hours=settings.MEDIASTACK_INTERVAL_HOURS,
        id="pull_mediastack",
        name="Pull Mediastack",
    )

    _scheduler.start()
    logger.info(
        f"Scheduler started: BS4 every {settings.SCRAPE_INTERVAL_HOURS}h, "
        f"NewsAPI every {settings.NEWSAPI_INTERVAL_HOURS}h, "
        f"Mediastack every {settings.MEDIASTACK_INTERVAL_HOURS}h"
    )


def shutdown_scheduler():
    global _scheduler
    if _scheduler:
        _scheduler.shutdown(wait=False)
        _scheduler = None
