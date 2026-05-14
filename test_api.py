"""Test rápido de la API key de Gemini."""
import sys
sys.path.insert(0, ".")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from core.config import settings
from google import genai

print(f"Modelo: {settings.GEMINI_MODEL}")
print(f"Key: ...{settings.GEMINI_API_KEY[-6:]}\n")

try:
    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    r = client.models.generate_content(
        model=settings.GEMINI_MODEL,
        contents="Di exactamente: 'API funcionando'",
    )
    print("OK ->", r.text.strip() if hasattr(r, "text") else r)
except Exception as e:
    msg = str(e)
    print(f"ERROR: {msg[:300]}")
    if "429" in msg or "exhaust" in msg.lower():
        print("\n>>> CUOTA AGOTADA. Soluciones:")
        print("    1. Esperar 24h")
        print("    2. Crear otra API key en https://aistudio.google.com/apikey")
        print("    3. Activar facturación en el proyecto")
    elif "401" in msg or "403" in msg or "API_KEY_INVALID" in msg:
        print("\n>>> KEY INVÁLIDA o sin permisos.")
    elif "503" in msg:
        print("\n>>> Gemini sobrecargado temporalmente.")
