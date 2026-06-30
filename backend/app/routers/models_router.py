"""Model listing and provider status endpoints."""
from fastapi import APIRouter

from ..config import get_settings
from ..analysis.llm_interface import check_provider_availability

router = APIRouter()
settings = get_settings()


@router.get("/models/{provider}")
def get_models(provider: str):
    provider_info = settings.LLM_MODELS.get(provider)
    if not provider_info:
        return {"error": f"Unknown provider: {provider}", "models": []}

    # For local providers, try to get live model list
    if provider in ("ollama", "lmstudio"):
        availability = check_provider_availability()
        live_models = availability.get(f"{provider}_models", [])
        if live_models:
            return {
                "provider": provider,
                "name": provider_info["name"],
                "models": [{"id": m, "name": m, "local": True} for m in live_models],
            }

    return {
        "provider": provider,
        "name": provider_info["name"],
        "models": provider_info["models"],
    }


@router.get("/provider-status")
def provider_status():
    return check_provider_availability()
