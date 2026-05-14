"""Tiempo real con open-meteo (gratis, sin API key)."""
import urllib.parse
import urllib.request
import json

from tools.base import Tool


_CODES = {
    0: "despejado", 1: "mayormente despejado", 2: "parcialmente nublado",
    3: "nublado", 45: "niebla", 48: "niebla helada",
    51: "llovizna ligera", 53: "llovizna", 55: "llovizna intensa",
    61: "lluvia ligera", 63: "lluvia", 65: "lluvia fuerte",
    71: "nieve ligera", 73: "nieve", 75: "nieve intensa",
    80: "chubascos", 81: "chubascos fuertes", 82: "chubascos violentos",
    95: "tormenta", 96: "tormenta con granizo", 99: "tormenta intensa",
}


def _geocode(city: str) -> tuple[float, float, str] | None:
    q = urllib.parse.quote(city)
    url = (f"https://geocoding-api.open-meteo.com/v1/search"
           f"?name={q}&count=1&language=es&format=json")
    try:
        with urllib.request.urlopen(url, timeout=6) as r:
            data = json.loads(r.read().decode())
    except Exception:
        return None
    res = data.get("results") or []
    if not res:
        return None
    r0 = res[0]
    return r0["latitude"], r0["longitude"], r0.get("name", city)


def _fetch_weather(lat: float, lon: float) -> dict | None:
    url = (
        f"https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lon}"
        f"&current=temperature_2m,weather_code,wind_speed_10m,relative_humidity_2m"
        f"&daily=temperature_2m_max,temperature_2m_min,precipitation_sum,weather_code"
        f"&timezone=auto&forecast_days=1"
    )
    try:
        with urllib.request.urlopen(url, timeout=6) as r:
            return json.loads(r.read().decode())
    except Exception:
        return None


class WeatherTool(Tool):
    name = "weather"
    description = (
        "Devuelve el tiempo actual y la previsión del día para una ciudad. "
        "Úsalo cuando el usuario pregunte por el tiempo, temperatura o clima."
    )
    parameters = {
        "type": "object",
        "properties": {
            "city": {"type": "string", "description": "Ciudad (ej: Madrid, Barcelona)"}
        },
        "required": ["city"],
    }

    def run(self, city: str = "", **kwargs) -> str:
        city = (city or "").strip()
        if not city:
            return "Falta el nombre de la ciudad."

        geo = _geocode(city)
        if not geo:
            return f"No encontré la ciudad '{city}'."
        lat, lon, name = geo

        data = _fetch_weather(lat, lon)
        if not data:
            return f"No pude obtener el tiempo de {name}."

        cur = data.get("current", {})
        daily = data.get("daily", {})
        t = cur.get("temperature_2m")
        code = cur.get("weather_code")
        wind = cur.get("wind_speed_10m")
        hum = cur.get("relative_humidity_2m")
        tmax = (daily.get("temperature_2m_max") or [None])[0]
        tmin = (daily.get("temperature_2m_min") or [None])[0]
        prec = (daily.get("precipitation_sum") or [None])[0]

        desc = _CODES.get(code, "desconocido")
        parts = [f"En {name}: {desc}, {t}°C"]
        if hum is not None:
            parts.append(f"humedad {hum}%")
        if wind is not None:
            parts.append(f"viento {wind} km/h")
        if tmax is not None and tmin is not None:
            parts.append(f"hoy mín {tmin}°C / máx {tmax}°C")
        if prec is not None and prec > 0:
            parts.append(f"precipitación {prec} mm")
        return ". ".join(parts) + "."
