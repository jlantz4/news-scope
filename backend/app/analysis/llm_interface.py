"""
Multi-LLM interface supporting OpenAI, Anthropic, xAI (Grok), LM Studio, and Ollama.
"""
import json
import os
import re
import requests
from typing import Optional
from abc import ABC, abstractmethod
import logging

from ..config import get_settings

logger = logging.getLogger(__name__)


def _sanitize_error(error: Exception) -> str:
    """Remove potential API keys / bearer tokens from exception messages."""
    msg = str(error)
    msg = re.sub(r"(sk-|key-|Bearer\s+)[A-Za-z0-9_\-]{8,}", r"\1***REDACTED***", msg)
    return msg


class LLMInterface(ABC):
    """Abstract base class for LLM interfaces."""

    def __init__(self, model: str):
        self.model = model

    @abstractmethod
    def generate(self, prompt: str, system_prompt: str = None) -> Optional[str]:
        """Generate a response from the LLM."""
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check if the LLM is available."""
        pass


class OpenAIClient(LLMInterface):
    """OpenAI API client."""

    def __init__(self, model: str = "gpt-4o-mini", api_key: str = None):
        super().__init__(model)
        self.api_key = api_key or get_settings().OPENAI_API_KEY

    def is_available(self) -> bool:
        """Check if OpenAI API key is configured."""
        return bool(self.api_key)

    def generate(self, prompt: str, system_prompt: str = None) -> Optional[str]:
        """Generate a response using OpenAI API."""
        if not self.is_available():
            logger.error("OpenAI API key not configured")
            return None

        try:
            from openai import OpenAI
            client = OpenAI(api_key=self.api_key)

            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            response = client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.3,
                max_tokens=4000,
            )

            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenAI API error: {_sanitize_error(e)}")
            return None


class AnthropicClient(LLMInterface):
    """Anthropic API client."""

    def __init__(self, model: str = "claude-3-5-sonnet-20241022", api_key: str = None):
        super().__init__(model)
        self.api_key = api_key or get_settings().ANTHROPIC_API_KEY

    def is_available(self) -> bool:
        """Check if Anthropic API key is configured."""
        return bool(self.api_key)

    def generate(self, prompt: str, system_prompt: str = None) -> Optional[str]:
        """Generate a response using Anthropic API."""
        if not self.is_available():
            logger.error("Anthropic API key not configured")
            return None

        try:
            from anthropic import Anthropic
            client = Anthropic(api_key=self.api_key)

            kwargs = {
                "model": self.model,
                "max_tokens": 4000,
                "messages": [{"role": "user", "content": prompt}],
            }
            if system_prompt:
                kwargs["system"] = system_prompt

            response = client.messages.create(**kwargs)
            return response.content[0].text
        except Exception as e:
            logger.error(f"Anthropic API error: {_sanitize_error(e)}")
            return None


class XAIClient(LLMInterface):
    """xAI (Grok) API client."""

    BASE_URL = "https://api.x.ai/v1"

    def __init__(self, model: str = "grok-3", api_key: str = None):
        super().__init__(model)
        self.api_key = api_key or get_settings().XAI_API_KEY

    def is_available(self) -> bool:
        """Check if xAI API key is configured."""
        return bool(self.api_key)

    def generate(self, prompt: str, system_prompt: str = None) -> Optional[str]:
        """Generate a response using xAI API."""
        if not self.is_available():
            logger.error("xAI API key not configured")
            return None

        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }

            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            data = {
                "model": self.model,
                "messages": messages,
                "temperature": 0.3,
                "max_tokens": 4000,
            }

            response = requests.post(
                f"{self.BASE_URL}/chat/completions",
                headers=headers,
                json=data,
                timeout=60,
            )
            response.raise_for_status()

            result = response.json()
            return result["choices"][0]["message"]["content"]
        except Exception as e:
            logger.error(f"xAI API error: {_sanitize_error(e)}")
            return None


class OllamaClient(LLMInterface):
    """Ollama (local) API client."""

    def __init__(self, model: str = "llama3.3", host: str = None):
        super().__init__(model)
        settings = get_settings()
        raw = host or os.getenv("OLLAMA_CONNECT_URL") or settings.OLLAMA_HOST
        self.host = self._normalize_host(raw)

    @staticmethod
    def _normalize_host(raw: str) -> str:
        """Ensure the host string is a usable HTTP URL.

        Ollama's own OLLAMA_HOST env var is a *bind address* (e.g. '0.0.0.0:11434')
        which lacks a scheme and uses a non-routable IP. Convert it to a proper
        client URL so ``requests`` can actually reach the server.
        """
        raw = raw.strip().rstrip("/")
        if not raw.startswith(("http://", "https://")):
            raw = f"http://{raw}"
        # 0.0.0.0 is a bind-all address, not routable for a client connection
        raw = raw.replace("://0.0.0.0", "://localhost")
        return raw

    def is_available(self) -> bool:
        """Check if Ollama is running."""
        try:
            response = requests.get(f"{self.host}/api/tags", timeout=5)
            return response.status_code == 200
        except Exception:
            return False

    def get_available_models(self) -> list[str]:
        """Get list of available models from Ollama."""
        try:
            response = requests.get(f"{self.host}/api/tags", timeout=5)
            if response.status_code == 200:
                data = response.json()
                return [m["name"] for m in data.get("models", [])]
        except Exception:
            pass
        return []

    def generate(self, prompt: str, system_prompt: str = None) -> Optional[str]:
        """Generate a response using Ollama API."""
        if not self.is_available():
            logger.error("Ollama is not running")
            return None

        try:
            full_prompt = prompt
            if system_prompt:
                full_prompt = f"{system_prompt}\n\n{prompt}"

            data = {
                "model": self.model,
                "prompt": full_prompt,
                "stream": False,
            }

            response = requests.post(
                f"{self.host}/api/generate",
                json=data,
                timeout=300,  # Longer timeout for local models
            )
            response.raise_for_status()

            result = response.json()
            return result.get("response")
        except Exception as e:
            logger.error(f"Ollama API error: {_sanitize_error(e)}")
            return None


class LMStudioClient(LLMInterface):
    """LM Studio local server client (OpenAI-compatible API)."""

    def __init__(self, model: str = "loaded-model", host: str = None):
        super().__init__(model)
        self.host = (host or get_settings().LMSTUDIO_HOST).rstrip("/")

    def is_available(self) -> bool:
        """Check if LM Studio is running by querying its models endpoint."""
        try:
            response = requests.get(f"{self.host}/models", timeout=5)
            return response.status_code == 200
        except Exception:
            return False

    def get_available_models(self) -> list[str]:
        """Get list of currently loaded models from LM Studio."""
        try:
            response = requests.get(f"{self.host}/models", timeout=5)
            if response.status_code == 200:
                data = response.json()
                return [m["id"] for m in data.get("data", [])]
        except Exception:
            pass
        return []

    def generate(self, prompt: str, system_prompt: str = None) -> Optional[str]:
        """Generate a response using LM Studio's OpenAI-compatible API."""
        if not self.is_available():
            logger.error("LM Studio is not running")
            return None

        try:
            headers = {"Content-Type": "application/json"}
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            data = {
                "model": self.model,
                "messages": messages,
                "temperature": 0.3,
                "max_tokens": 4000,
                "stream": False,
            }

            response = requests.post(
                f"{self.host}/chat/completions",
                headers=headers,
                json=data,
                timeout=300,
            )
            response.raise_for_status()

            result = response.json()
            return result["choices"][0]["message"]["content"]
        except Exception as e:
            logger.error(f"LM Studio API error: {_sanitize_error(e)}")
            return None


def get_llm_client(provider: str, model: str) -> Optional[LLMInterface]:
    """Factory function to get the appropriate LLM client."""
    clients = {
        "openai": OpenAIClient,
        "anthropic": AnthropicClient,
        "xai": XAIClient,
        "ollama": OllamaClient,
        "lmstudio": LMStudioClient,
    }

    client_class = clients.get(provider.lower())
    if client_class:
        return client_class(model=model)

    logger.error(f"Unknown LLM provider: {provider}")
    return None


_availability_cache: dict = {"data": None, "ts": 0.0}


def check_provider_availability(ttl: int = 30) -> dict:
    """Check which LLM providers are available (cached for *ttl* seconds)."""
    import time as _time

    now = _time.time()
    if _availability_cache["data"] and (now - _availability_cache["ts"]) < ttl:
        return _availability_cache["data"]

    settings = get_settings()

    ollama_client = OllamaClient()
    ollama_available = ollama_client.is_available()
    ollama_models = ollama_client.get_available_models() if ollama_available else []

    lmstudio_client = LMStudioClient()
    lmstudio_available = lmstudio_client.is_available()
    lmstudio_models = lmstudio_client.get_available_models() if lmstudio_available else []

    availability = {
        "openai": bool(settings.OPENAI_API_KEY),
        "anthropic": bool(settings.ANTHROPIC_API_KEY),
        "xai": bool(settings.XAI_API_KEY),
        "lmstudio": lmstudio_available,
        "lmstudio_models": lmstudio_models,
        "ollama": ollama_available,
        "ollama_models": ollama_models,
    }

    _availability_cache.update({"data": availability, "ts": now})
    return availability


def get_preferred_provider() -> tuple[str, str]:
    """Get the preferred LLM provider based on availability and config.

    Priority when PREFER_LOCAL_LLM is true (default):
      1. LM Studio  (local, OpenAI-compatible)
      2. Ollama      (local, native API)
      3. Cloud providers (Anthropic > OpenAI > xAI)

    Returns:
        Tuple of (provider, model) for the preferred available provider.
    """
    prefer_local = os.getenv("PREFER_LOCAL_LLM", "true").lower() == "true"
    availability = check_provider_availability()

    if prefer_local:
        # LM Studio first -- preferred local backend for analysis
        if availability.get("lmstudio") and availability.get("lmstudio_models"):
            return ("lmstudio", availability["lmstudio_models"][0])

        # Ollama fallback
        if availability.get("ollama") and availability.get("ollama_models"):
            models = availability["ollama_models"]
            preferred_order = ["llama3.3", "qwen3", "qwen2.5", "gemma3", "deepseek-r1", "mistral", "phi4"]
            for name in preferred_order:
                for available_model in models:
                    if name in available_model.lower():
                        return ("ollama", available_model)
            return ("ollama", models[0])

    # Cloud providers
    if availability.get("anthropic"):
        return ("anthropic", "claude-sonnet-4-20250514")
    if availability.get("openai"):
        return ("openai", "gpt-4o-mini")
    if availability.get("xai"):
        return ("xai", "grok-3")

    # Last resort
    if availability.get("lmstudio") and availability.get("lmstudio_models"):
        return ("lmstudio", availability["lmstudio_models"][0])
    return ("ollama", "llama3.3")


def get_all_available_models() -> dict:
    """Get all available models from all providers, with local models first.

    Returns:
        Dict mapping provider names to lists of available models.
    """
    availability = check_provider_availability()
    models = {}

    prefer_local = os.getenv("PREFER_LOCAL_LLM", "true").lower() == "true"

    cloud_models = {}
    if availability.get("openai"):
        cloud_models["openai"] = [
            {"id": "gpt-4o", "name": "GPT-4o"},
            {"id": "gpt-4o-mini", "name": "GPT-4o Mini"},
            {"id": "o1-mini", "name": "o1 Mini"},
            {"id": "o3-mini", "name": "o3 Mini"},
        ]
    if availability.get("anthropic"):
        cloud_models["anthropic"] = [
            {"id": "claude-sonnet-4-20250514", "name": "Claude Sonnet 4"},
            {"id": "claude-3-5-sonnet-20241022", "name": "Claude 3.5 Sonnet"},
            {"id": "claude-3-5-haiku-20241022", "name": "Claude 3.5 Haiku"},
        ]
    if availability.get("xai"):
        cloud_models["xai"] = [
            {"id": "grok-3", "name": "Grok 3"},
            {"id": "grok-3-fast", "name": "Grok 3 Fast"},
            {"id": "grok-2-1212", "name": "Grok 2"},
        ]

    local_models = {}
    if availability.get("lmstudio") and availability.get("lmstudio_models"):
        local_models["lmstudio"] = [
            {"id": m, "name": m, "local": True} for m in availability["lmstudio_models"]
        ]
    if availability.get("ollama") and availability.get("ollama_models"):
        local_models["ollama"] = [
            {"id": m, "name": m, "local": True} for m in availability["ollama_models"]
        ]

    if prefer_local:
        models.update(local_models)
        models.update(cloud_models)
    else:
        models.update(cloud_models)
        models.update(local_models)

    return models
