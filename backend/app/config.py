"""
Configuration settings for the NewsScope backend.
Uses pydantic-settings for type-safe env var loading.
"""
import os
from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./newsscope.db"

    # API Keys
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    XAI_API_KEY: str = ""
    NEWSAPI_KEY: str = ""
    MEDIASTACK_API_KEY: str = ""

    # Local LLM hosts
    OLLAMA_HOST: str = "http://localhost:11434"
    LMSTUDIO_HOST: str = "http://localhost:1234/v1"

    # Auth
    API_TOKEN: str = ""

    # CORS
    ALLOWED_ORIGINS: str = "http://localhost:3000"

    # Scheduler intervals (hours)
    SCRAPE_INTERVAL_HOURS: float = 4.0
    NEWSAPI_INTERVAL_HOURS: float = 2.0
    MEDIASTACK_INTERVAL_HOURS: float = 3.0

    # LLM Model Registry
    LLM_MODELS: dict = {
        "openai": {
            "name": "OpenAI",
            "models": [
                {"id": "gpt-4o", "name": "GPT-4o"},
                {"id": "gpt-4o-mini", "name": "GPT-4o Mini"},
                {"id": "o1", "name": "o1 (Reasoning)"},
                {"id": "o1-mini", "name": "o1 Mini"},
                {"id": "o3-mini", "name": "o3 Mini"},
                {"id": "gpt-4-turbo", "name": "GPT-4 Turbo"},
            ],
        },
        "anthropic": {
            "name": "Anthropic",
            "models": [
                {"id": "claude-sonnet-4-20250514", "name": "Claude Sonnet 4"},
                {"id": "claude-3-5-sonnet-20241022", "name": "Claude 3.5 Sonnet"},
                {"id": "claude-3-5-haiku-20241022", "name": "Claude 3.5 Haiku"},
                {"id": "claude-3-opus-20240229", "name": "Claude 3 Opus"},
            ],
        },
        "xai": {
            "name": "xAI (Grok)",
            "models": [
                {"id": "grok-3", "name": "Grok 3"},
                {"id": "grok-3-fast", "name": "Grok 3 Fast"},
                {"id": "grok-2-1212", "name": "Grok 2"},
            ],
        },
        "lmstudio": {
            "name": "LM Studio (Local)",
            "models": [
                {"id": "loaded-model", "name": "Currently Loaded Model"},
            ],
        },
        "ollama": {
            "name": "Ollama (Local)",
            "models": [
                {"id": "llama3.3", "name": "Llama 3.3"},
                {"id": "llama3.2", "name": "Llama 3.2"},
                {"id": "qwen2.5", "name": "Qwen 2.5"},
                {"id": "deepseek-r1", "name": "DeepSeek R1"},
                {"id": "mistral", "name": "Mistral"},
                {"id": "phi4", "name": "Phi-4"},
                {"id": "gemma2", "name": "Gemma 2"},
            ],
        },
    }

    model_config = {"env_file": ".env", "extra": "ignore"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
