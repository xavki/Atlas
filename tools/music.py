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
        "Controla la música en Spotify. Acciones:\n"
        "- play (por defecto): reproduce una canción/álbum/artista AHORA\n"
        "- queue: añade una canción a la COLA (suena después de la actual)\n"
        "- next / previous: salta a la siguiente / anterior\n"
        "- pause / resume: pausa o reanuda\n"
        "Úsalo SIEMPRE para música, salvo que el usuario diga 'en YouTube'."
    )
    parameters = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Canción + artista (ej: 'Bad Michael Jackson'). Necesario para play y queue.",
            },
            "action": {
                "type": "string",
                "description": "play | queue | next | previous | pause | resume (por defecto: play)",
            },
        },
        "required": [],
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

    def _device_id(self, sp):
        devices = sp.devices().get("devices", [])
        if not devices:
            return None
        return next(
            (d["id"] for d in devices if d.get("is_active")),
            devices[0]["id"],
        )

    def _find_track(self, sp, query: str):
        res = sp.search(q=query, type="track", limit=1)
        items = res.get("tracks", {}).get("items", [])
        if not items:
            return None
        return items[0]

    def run(self, query: str = "", action: str = "play", **kwargs) -> str:
        action = (action or "play").lower().strip()
        query = (query or "").strip()

        sp = self._client()
        if sp is None:
            return ("Spotify API no configurado. Añade SPOTIFY_CLIENT_ID y "
                    "SPOTIFY_CLIENT_SECRET en .env.")

        try:
            device_id = self._device_id(sp)
            if device_id is None:
                return ("No hay ningún dispositivo Spotify activo. "
                        "Abre Spotify primero.")

            # --- Controles que no necesitan query ---
            if action == "next":
                sp.next_track(device_id=device_id)
                return "Siguiente canción."
            if action == "previous":
                sp.previous_track(device_id=device_id)
                return "Canción anterior."
            if action == "pause":
                sp.pause_playback(device_id=device_id)
                return "Música pausada."
            if action == "resume":
                sp.start_playback(device_id=device_id)
                return "Música reanudada."

            # --- play / queue necesitan query ---
            if not query:
                return "Falta el nombre de la canción."

            track = self._find_track(sp, query)
            if not track:
                return f"No encontré '{query}' en Spotify."
            uri = track["uri"]
            name = track["name"]
            artist = track["artists"][0]["name"] if track["artists"] else ""

            if action == "queue":
                sp.add_to_queue(uri, device_id=device_id)
                return f"Añadido a la cola: {name} de {artist}."

            # action == play (por defecto)
            sp.start_playback(device_id=device_id, uris=[uri])
            return f"Reproduciendo {name} de {artist}."
        except Exception as e:
            return f"Error con Spotify: {e}"
