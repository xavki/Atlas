"""Selección de proveedor LLM: explícita (preferente) o auto-detección."""
import os

from core.llm.base import LLMProvider, LLMResponse


# Config de cada proveedor compatible con la API de OpenAI
_OPENAI_COMPAT = {
    "openai":     dict(base_url=None,
                       default_model="gpt-4o-mini"),
    "groq":       dict(base_url="https://api.groq.com/openai/v1",
                       default_model="openai/gpt-oss-120b"),
    "openrouter": dict(base_url="https://openrouter.ai/api/v1",
                       default_model="openai/gpt-oss-120b:free"),
    "deepseek":   dict(base_url="https://api.deepseek.com",
                       default_model="deepseek-chat"),
}


def _make(provider: str, api_key: str) -> LLMProvider:
    provider = provider.lower().strip()

    if provider in ("anthropic", "claude"):
        from core.llm.anthropic_provider import AnthropicProvider
        return AnthropicProvider(api_key=api_key)

    if provider in ("gemini", "google"):
        from core.llm.gemini import GeminiProvider
        return GeminiProvider(api_key=api_key)

    if provider in ("ollama", "custom"):
        from core.llm.openai_provider import OpenAICompatProvider
        base = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1").strip()
        return OpenAICompatProvider(
            api_key=api_key or "ollama", base_url=base,
            provider_name="custom", default_model="llama3.2",
        )

    if provider in _OPENAI_COMPAT:
        from core.llm.openai_provider import OpenAICompatProvider
        cfg = _OPENAI_COMPAT[provider]
        return OpenAICompatProvider(
            api_key=api_key, base_url=cfg["base_url"],
            provider_name=provider, default_model=cfg["default_model"],
        )

    raise ValueError(f"Proveedor desconocido: '{provider}'")


def _auto_detect(api_key: str) -> str:
    """Adivina el proveedor por el prefijo de la key."""
    key = api_key.strip()
    if key.startswith("sk-ant-"):    return "anthropic"
    if key.startswith("gsk_"):       return "groq"
    if key.startswith("sk-or-"):     return "openrouter"
    if key.startswith("AIzaSy"):     return "gemini"
    if key.startswith("sk-"):        return "openai"  # también DeepSeek (ambiguo)
    raise ValueError(
        f"No reconozco el formato de la API key '{key[:8]}...'. "
        "Indica el proveedor manualmente (LLM_PROVIDER en .env o en el botón API KEY)."
    )


def detect_provider(api_key: str, provider_hint: str = "") -> LLMProvider:
    """
    Devuelve el provider. Si provider_hint está definido (o LLM_PROVIDER en .env),
    se usa ESE. Si no, se auto-detecta por el prefijo de la clave.
    """
    key = (api_key or "").strip()
    hint = (provider_hint or os.getenv("LLM_PROVIDER", "")).strip().lower()

    # Backend local explícito por URL
    if not hint and os.getenv("LLM_BASE_URL", "").strip():
        hint = "custom"

    if hint and hint not in ("auto", ""):
        return _make(hint, key)

    if not key:
        raise ValueError("API key vacía. Configura GEMINI_API_KEY en .env")

    return _make(_auto_detect(key), key)


__all__ = ["LLMProvider", "LLMResponse", "detect_provider"]
