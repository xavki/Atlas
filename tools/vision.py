"""
Visión: captura la pantalla (o una ventana concreta) y la analiza con Gemini.

El modelo principal del agente no recibe imágenes directamente — esta tool
hace una llamada multimodal independiente y devuelve la respuesta como texto.
"""
import io

from tools.base import Tool
from core.config import settings


def _grab_screen(window_title: str | None = None) -> bytes:
    import mss
    from PIL import Image

    bbox = None
    if window_title:
        try:
            import pygetwindow as gw
            for w in gw.getAllWindows():
                title = (w.title or "")
                if not title:
                    continue
                if window_title.lower() in title.lower():
                    if w.isMinimized:
                        try: w.restore()
                        except Exception: pass
                    bbox = {"left": w.left, "top": w.top,
                            "width": w.width, "height": w.height}
                    break
        except Exception:
            bbox = None

    with mss.mss() as sct:
        if bbox is None:
            mon = sct.monitors[1]  # primary monitor (0 = all)
            bbox = {"left": mon["left"], "top": mon["top"],
                    "width": mon["width"], "height": mon["height"]}
        shot = sct.grab(bbox)
        img = Image.frombytes("RGB", shot.size, shot.rgb)

    # Reducir tamaño para ahorrar tokens (max 1280px en el lado largo).
    max_side = 1280
    w, h = img.size
    scale = min(1.0, max_side / max(w, h))
    if scale < 1.0:
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


class LookAtScreenTool(Tool):
    name = "look_at_screen"
    description = (
        "Captura la pantalla del usuario y la analiza con un modelo de visión. "
        "Úsalo cuando el usuario diga: 'qué hay en mi pantalla', '¿qué ves?', "
        "'mira esto', 'ayúdame con este error', 'qué dice esta ventana', etc. "
        "Si el usuario menciona una aplicación concreta, pásala como `window`. "
        "Tras llamar esta tool, RESPONDE DIRECTAMENTE al usuario con lo que la tool "
        "te devuelva (no la llames dos veces)."
    )
    parameters = {
        "type": "object",
        "properties": {
            "question": {
                "type": "string",
                "description": "Pregunta o instrucción concreta sobre la imagen.",
            },
            "window": {
                "type": "string",
                "description": "(Opcional) Título parcial de una ventana para capturarla en vez de toda la pantalla. Ej: 'Chrome', 'VSCode'.",
            },
        },
        "required": ["question"],
    }

    def __init__(self):
        self._client = None

    def _gemini(self):
        if self._client is not None:
            return self._client
        from google import genai
        self._client = genai.Client(api_key=settings.GEMINI_API_KEY)
        return self._client

    def run(self, question: str = "", window: str = "", **kwargs) -> str:
        q = (question or "").strip() or "Describe brevemente lo que se ve."
        win = (window or "").strip() or None

        try:
            img_bytes = _grab_screen(win)
        except Exception as e:
            return f"No pude capturar la pantalla: {e}"

        try:
            from google.genai import types
            client = self._gemini()
            prompt = (
                "Eres el módulo de visión de un asistente personal en castellano. "
                "Mira la imagen adjunta y responde a la pregunta del usuario de "
                "forma breve, directa y en español. Si hay texto importante, "
                "transcríbelo. Si hay un error en pantalla, explícalo y sugiere "
                "el siguiente paso. Máximo 3 frases.\n\n"
                f"Pregunta: {q}"
            )
            parts = [
                types.Part(text=prompt),
                types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"),
            ]
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=[types.Content(role="user", parts=parts)],
                config=types.GenerateContentConfig(temperature=0.3),
            )
            cand = response.candidates[0] if response.candidates else None
            if not cand or not cand.content:
                return "El modelo de visión no devolvió respuesta."
            text = "".join(
                p.text for p in (cand.content.parts or []) if getattr(p, "text", None)
            ).strip()
            return text or "(visión sin contenido)"
        except Exception as e:
            return f"Error analizando la imagen: {e}"
