"""Auto-detección de proveedor LLM según prefijo de la API key."""
from core.llm.base import LLMProvider, LLMResponse


def detect_provider(api_key: str) -> LLMProvider:
    """Devuelve el provider correcto según el prefijo de la key."""
    key = (api_key or "").strip()
    if not key:
        raise ValueError("API key vacía. Configura GEMINI_API_KEY en .env")

    if key.startswith("sk-ant-"):
        from core.llm.anthropic_provider import AnthropicProvider
        return AnthropicProvider(api_key=key)

    if key.startswith("sk-"):
        from core.llm.openai_provider import OpenAIProvider
        return OpenAIProvider(api_key=key)

    if key.startswith("AIzaSy"):
        from core.llm.gemini import GeminiProvider
        return GeminiProvider(api_key=key)

    raise ValueError(
        f"No reconozco el formato de la API key '{key[:8]}...'. "
        "Usa: sk-ant-* (Claude), sk-* (OpenAI), AIzaSy* (Gemini)."
    )


__all__ = ["LLMProvider", "LLMResponse", "detect_provider"]
