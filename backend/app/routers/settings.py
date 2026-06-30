"""Settings endpoints — app configuration."""
from fastapi import APIRouter

from ..config import get_settings

router = APIRouter()


@router.get("/")
def get_current_settings():
    s = get_settings()
    return {
        "scrape_interval_hours": s.SCRAPE_INTERVAL_HOURS,
        "newsapi_interval_hours": s.NEWSAPI_INTERVAL_HOURS,
        "mediastack_interval_hours": s.MEDIASTACK_INTERVAL_HOURS,
        "ollama_host": s.OLLAMA_HOST,
        "lmstudio_host": s.LMSTUDIO_HOST,
        "has_openai_key": bool(s.OPENAI_API_KEY),
        "has_anthropic_key": bool(s.ANTHROPIC_API_KEY),
        "has_xai_key": bool(s.XAI_API_KEY),
        "has_newsapi_key": bool(s.NEWSAPI_KEY),
        "has_mediastack_key": bool(s.MEDIASTACK_API_KEY),
    }
