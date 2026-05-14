"""Búsqueda web. Prioriza Gemini con google_search; fallback DuckDuckGo."""
from tools.base import Tool
from core.config import settings


class WebSearchTool(Tool):
    name = "web_search"
    description = (
        "Busca información actualizada en la web. Úsalo para noticias, datos, "
        "eventos recientes o cualquier pregunta cuya respuesta no esté en tu "
        "conocimiento o pueda haber cambiado."
    )
    parameters = {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Consulta de búsqueda"},
        },
        "required": ["query"],
    }

    def _search_gemini(self, query: str) -> str | None:
        try:
            from google import genai
            client = genai.Client(api_key=settings.GEMINI_API_KEY)
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=query,
                config={"tools": [{"google_search": {}}]},
            )
            cand = response.candidates[0] if response.candidates else None
            if not cand or not cand.content:
                return None
            text = "".join(
                p.text for p in (cand.content.parts or []) if getattr(p, "text", None)
            ).strip()
            return text or None
        except Exception as e:
            print(f"[web_search] gemini error: {e}")
            return None

    def _search_ddg(self, query: str) -> str | None:
        try:
            from duckduckgo_search import DDGS
        except Exception:
            try:
                from ddgs import DDGS  # noqa
            except Exception:
                return None
        try:
            results = []
            with DDGS() as ddgs:
                for r in ddgs.text(query, max_results=5):
                    results.append(f"- {r.get('title','')}: {r.get('body','')[:160]}")
            return "\n".join(results) if results else None
        except Exception as e:
            print(f"[web_search] ddg error: {e}")
            return None

    def run(self, query: str = "", **kwargs) -> str:
        q = (query or "").strip()
        if not q:
            return "Sin consulta."
        out = self._search_gemini(q)
        if out:
            return out
        out = self._search_ddg(q)
        if out:
            return out
        return f"No pude buscar '{q}'."
