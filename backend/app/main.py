"""FastAPI application entry point for NewsScope."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .database import create_tables
from .routers import (
    articles,
    scrape,
    analyze,
    results,
    custom_results,
    analytics,
    models_router,
    settings as settings_router,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown lifecycle."""
    # Startup
    logger.info("Starting NewsScope backend...")
    create_tables()
    logger.info("Database tables ready")

    # Start scheduler
    try:
        from .scheduler import start_scheduler
        start_scheduler()
        logger.info("APScheduler started")
    except Exception as e:
        logger.warning(f"Scheduler not started: {e}")

    yield

    # Shutdown
    try:
        from .scheduler import shutdown_scheduler
        shutdown_scheduler()
    except Exception:
        pass
    logger.info("NewsScope backend stopped")


settings = get_settings()

app = FastAPI(
    title="NewsScope API",
    description="News analysis platform API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
origins = [o.strip() for o in settings.ALLOWED_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(articles.router, prefix="/api/articles", tags=["Articles"])
app.include_router(scrape.router, prefix="/api/scrape", tags=["Scraping"])
app.include_router(analyze.router, prefix="/api/analyze", tags=["Analysis"])
app.include_router(results.router, prefix="/api/results", tags=["Results"])
app.include_router(custom_results.router, prefix="/api/custom-results", tags=["Custom Results"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"])
app.include_router(models_router.router, prefix="/api", tags=["Models"])
app.include_router(settings_router.router, prefix="/api/settings", tags=["Settings"])


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "newsscope"}
