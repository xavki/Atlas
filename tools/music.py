"""
Spotify playback via the Web API. Requires:
  - SPOTIFY_CLIENT_ID + SPOTIFY_CLIENT_SECRET in .env
  - A Spotify Premium account
  - Spotify desktop (or any device) open and active at least once

First run will open a browser to authorize. Token is cached in data/.spotify_cache
"""

from tools.base import Tool
from core.config import settings


class PlayMusicTool(Tool):
    name = "play_music"
    description = (
        "Reproduce una canción, álbum o artista en Spotify. "
        "Úsalo SIEMPRE para cualquier petición de música, salvo que el usuario "
        "diga explícitamente 'en YouTube'."
    )
    parameters = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Canción + artista (ej: 'Bad Michael Jackson')",
            }
        },
        "required": ["query"],
    }

    def __init__(self):
        self._sp = None

    def _client(self):
        if self._sp is not None:
            return self._sp
        if not settings.SPOTIFY_CLIENT_ID or not settings.SPOTIFY_CLIENT_SECRET:
            return None
        try:
            import spotipy
            from spotipy.oauth2 import SpotifyOAuth
        except Exception as e:
            print(f"[music] spotipy missing: {e}")
            return None

        auth = SpotifyOAuth(
            client_id=settings.SPOTIFY_CLIENT_ID,
            client_secret=settings.SPOTIFY_CLIENT_SECRET,
            redirect_uri=settings.SPOTIFY_REDIRECT_URI,
            scope="user-modify-playback-state user-read-playback-state",
            cache_path=str(settings.TOKEN_CACHE),
            open_browser=True,
        )
        self._sp = spotipy.Spotify(auth_manager=auth)
        return self._sp

    def run(self, query: str = "", **kwargs) -> str:
        query = (query or "").strip()
        if not query:
            return "Falta el nombre de la canción."

        sp = self._client()
        if sp is None:
            return ("Spotify API no configurado. Añade SPOTIFY_CLIENT_ID y "
                    "SPOTIFY_CLIENT_SECRET en .env.")

        try:
            res = sp.search(q=query, type="track", limit=1)
            items = res.get("tracks", {}).get("items", [])
            if not items:
                return f"No encontré '{query}' en Spotify."
            track = items[0]
            uri = track["uri"]

            devices = sp.devices().get("devices", [])
            if not devices:
                return ("No hay ningún dispositivo Spotify activo. "
                        "Abre Spotify primero.")

            device_id = next(
                (d["id"] for d in devices if d.get("is_active")),
                devices[0]["id"],
            )

            sp.start_playback(device_id=device_id, uris=[uri])
            name = track["name"]
            artist = track["artists"][0]["name"] if track["artists"] else ""
            return f"Reproduciendo {name} de {artist}."
        except Exception as e:
            return f"Error al reproducir: {e}"
