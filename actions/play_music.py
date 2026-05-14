"""
Reproduce música en Spotify usando la Web API (forma fiable, sin UI automation).

Requiere en config/api_keys.json:
  "spotify_client_id":     "<tu client id>",
  "spotify_client_secret": "<tu client secret>",
  "spotify_redirect_uri":  "http://127.0.0.1:8765/callback"

Necesitas Spotify Premium y la app abierta en algún sitio (PC, móvil, web).
"""

import json
import os
from pathlib import Path

_BASE_DIR = Path(__file__).resolve().parent.parent
_CONFIG = _BASE_DIR / "config" / "api_keys.json"
_CACHE = _BASE_DIR / "config" / ".spotify_cache"

_sp_client = None


def _load_creds() -> dict:
    try:
        with open(_CONFIG, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _get_client():
    global _sp_client
    if _sp_client is not None:
        return _sp_client

    creds = _load_creds()
    cid = creds.get("spotify_client_id") or os.getenv("SPOTIFY_CLIENT_ID", "")
    secret = creds.get("spotify_client_secret") or os.getenv("SPOTIFY_CLIENT_SECRET", "")
    redirect = (creds.get("spotify_redirect_uri")
                or os.getenv("SPOTIFY_REDIRECT_URI")
                or "http://127.0.0.1:8765/callback")

    if not cid or not secret:
        return None

    try:
        import spotipy
        from spotipy.oauth2 import SpotifyOAuth
    except Exception as e:
        print(f"[play_music] spotipy no instalado: {e}")
        return None

    try:
        auth = SpotifyOAuth(
            client_id=cid,
            client_secret=secret,
            redirect_uri=redirect,
            scope="user-modify-playback-state user-read-playback-state",
            cache_path=str(_CACHE),
            open_browser=True,
        )
        _sp_client = spotipy.Spotify(auth_manager=auth)
        return _sp_client
    except Exception as e:
        print(f"[play_music] auth error: {e}")
        return None


def play_music(parameters=None, response=None, player=None, session_memory=None) -> str:
    params = parameters or {}
    query = (params.get("query") or params.get("song") or "").strip()
    if not query:
        return "No se ha indicado ninguna canción."

    if player:
        try:
            player.write_log(f"[play_music] {query}")
        except Exception:
            pass

    sp = _get_client()
    if sp is None:
        return ("Spotify no está configurado. Añade spotify_client_id y "
                "spotify_client_secret en config/api_keys.json.")

    try:
        res = sp.search(q=query, type="track", limit=1)
        items = res.get("tracks", {}).get("items", [])
        if not items:
            return f"No encontré '{query}' en Spotify."
        track = items[0]
        uri = track["uri"]
        name = track["name"]
        artist = track["artists"][0]["name"] if track["artists"] else ""

        devices = sp.devices().get("devices", [])
        if not devices:
            return ("No hay ningún dispositivo Spotify activo. "
                    "Abre Spotify primero.")

        device_id = next(
            (d["id"] for d in devices if d.get("is_active")),
            devices[0]["id"],
        )

        sp.start_playback(device_id=device_id, uris=[uri])
        return f"Reproduciendo {name} de {artist}."
    except Exception as e:
        return f"Error al reproducir: {e}"
