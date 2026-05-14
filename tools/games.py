"""Lanzar / instalar / listar juegos en Steam y Epic Games."""
import os
import re
import json
import subprocess
import sys
from pathlib import Path

from tools.base import Tool


# --- Steam helpers ------------------------------------------------------------

def _find_steam_path() -> Path | None:
    if sys.platform != "win32":
        # Fallback rudimentario para mac/linux
        for p in [
            Path.home() / "Library/Application Support/Steam",
            Path.home() / ".steam/steam",
            Path.home() / ".local/share/Steam",
        ]:
            if p.exists():
                return p
        return None

    try:
        import winreg
        for hive, key_path in [
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam"),
            (winreg.HKEY_CURRENT_USER,  r"SOFTWARE\Valve\Steam"),
        ]:
            try:
                k = winreg.OpenKey(hive, key_path)
                val, _ = winreg.QueryValueEx(k, "InstallPath")
                winreg.CloseKey(k)
                p = Path(val)
                if (p / "steam.exe").exists():
                    return p
            except Exception:
                continue
    except Exception:
        pass

    for p in [
        Path(os.environ.get("ProgramFiles(x86)", "")) / "Steam",
        Path(os.environ.get("ProgramFiles", ""))       / "Steam",
        Path("C:/Steam"), Path("D:/Steam"), Path("E:/Steam"),
    ]:
        if (p / "steam.exe").exists():
            return p
    return None


def _get_steam_libraries(steam_path: Path) -> list[Path]:
    libs = [steam_path / "steamapps"]
    vdf = steam_path / "steamapps" / "libraryfolders.vdf"
    if vdf.exists():
        try:
            content = vdf.read_text(encoding="utf-8", errors="ignore")
            for m in re.finditer(r'"path"\s+"([^"]+)"', content):
                p = Path(m.group(1).replace("\\\\", "\\")) / "steamapps"
                if p.exists() and p not in libs:
                    libs.append(p)
        except Exception:
            pass
    return libs


def _get_steam_games(steam_path: Path) -> list[dict]:
    games = []
    for lib in _get_steam_libraries(steam_path):
        for acf in lib.glob("appmanifest_*.acf"):
            try:
                content = acf.read_text(encoding="utf-8", errors="ignore")
                app_id = re.search(r'"appid"\s+"(\d+)"',  content)
                name   = re.search(r'"name"\s+"([^"]+)"', content)
                if app_id and name:
                    games.append({"id": app_id.group(1), "name": name.group(1)})
            except Exception:
                continue
    return games


# --- Epic helpers -------------------------------------------------------------

def _epic_manifests_path() -> Path | None:
    if sys.platform == "win32":
        for env in ("PROGRAMDATA", "ALLUSERSPROFILE"):
            base = os.environ.get(env, "")
            if base:
                p = Path(base) / "Epic" / "EpicGamesLauncher" / "Data" / "Manifests"
                if p.exists():
                    return p
    return None


def _get_epic_games() -> list[dict]:
    mpath = _epic_manifests_path()
    if not mpath:
        return []
    out = []
    for item in mpath.glob("*.item"):
        try:
            data = json.loads(item.read_text(encoding="utf-8"))
            name = data.get("DisplayName") or data.get("AppName", "")
            app  = data.get("AppName", "")
            if name and app:
                out.append({"id": app, "name": name})
        except Exception:
            continue
    return out


# --- URI launcher -------------------------------------------------------------

def _open_uri(uri: str):
    if sys.platform == "win32":
        os.startfile(uri)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", uri])
    else:
        subprocess.Popen(["xdg-open", uri])


# --- Tool ---------------------------------------------------------------------

class GameTool(Tool):
    name = "game"
    description = (
        "Controla juegos de Steam y Epic Games. "
        "Úsalo SIEMPRE para abrir, lanzar, jugar, instalar, descargar o listar "
        "juegos de Steam o Epic. NUNCA uses open_app para juegos."
    )
    parameters = {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "description": "launch | install | list (default: launch)",
            },
            "platform": {
                "type": "string",
                "description": "steam | epic | both (default: both)",
            },
            "game_name": {
                "type": "string",
                "description": "Nombre del juego (admite coincidencia parcial)",
            },
        },
        "required": [],
    }

    def run(self, action: str = "launch", platform: str = "both",
            game_name: str = "", **kwargs) -> str:
        action = (action or "launch").lower().strip()
        platform = (platform or "both").lower().strip()
        game_name = (game_name or "").strip()

        # --- LIST -------------------------------------------------------------
        if action == "list":
            parts = []
            if platform in ("steam", "both"):
                sp = _find_steam_path()
                if sp:
                    g = _get_steam_games(sp)
                    parts.append(
                        f"Steam ({len(g)}): " + ", ".join(x["name"] for x in g[:8])
                        + (f" y {len(g)-8} más" if len(g) > 8 else "")
                    ) if g else parts.append("Steam: sin juegos.")
                else:
                    parts.append("Steam: no instalado.")
            if platform in ("epic", "both"):
                g = _get_epic_games()
                parts.append(
                    f"Epic ({len(g)}): " + ", ".join(x["name"] for x in g[:8])
                    + (f" y {len(g)-8} más" if len(g) > 8 else "")
                ) if g else parts.append("Epic: sin juegos.")
            return " | ".join(parts) or "No encontré juegos."

        # --- INSTALL ----------------------------------------------------------
        if action in ("install", "download"):
            if not game_name:
                return "Indica el nombre del juego a instalar."

            if platform == "epic":
                epic = _get_epic_games()
                key = game_name.lower()
                match = next((g for g in epic if key in g["name"].lower()), None)
                if match:
                    uri = f"com.epicgames.launcher://apps/{match['id']}?action=install"
                else:
                    slug = game_name.lower().replace(" ", "-")
                    uri = f"com.epicgames.launcher://store/p/{slug}"
                try:
                    _open_uri(uri)
                    return f"Abriendo Epic para descargar {game_name}."
                except Exception as e:
                    return f"Error: {e}"

            # Steam install: requires AppID. Open store page as helper.
            sp = _find_steam_path()
            if not sp:
                return "Steam no está instalado."
            installed = _get_steam_games(sp)
            key = game_name.lower()
            match = next((g for g in installed if key in g["name"].lower()), None)
            if match:
                try:
                    _open_uri(f"steam://install/{match['id']}")
                    return f"Abriendo Steam para {match['name']}."
                except Exception as e:
                    return f"Error: {e}"
            return f"No encontré '{game_name}' en tu librería Steam. Indica el AppID o ábrelo manualmente."

        # --- LAUNCH (default) -------------------------------------------------
        if not game_name:
            return "Indica el nombre del juego a lanzar."

        # Probar Epic si se solicita o como fallback
        def _try_epic():
            epic = _get_epic_games()
            if not epic:
                return None
            key = game_name.lower()
            match = next((g for g in epic if key in g["name"].lower()), None)
            if not match:
                return None
            try:
                _open_uri(f"com.epicgames.launcher://apps/{match['id']}?action=launch&silent=true")
                return f"Lanzando {match['name']} en Epic."
            except Exception as e:
                return f"Error Epic: {e}"

        if platform == "epic":
            r = _try_epic()
            return r or f"No encontré '{game_name}' en Epic."

        # Steam: probar instalados
        sp = _find_steam_path()
        if sp:
            installed = _get_steam_games(sp)
            key = game_name.lower()
            match = next((g for g in installed if key in g["name"].lower()), None)
            if match:
                try:
                    _open_uri(f"steam://rungameid/{match['id']}")
                    return f"Lanzando {match['name']} en Steam."
                except Exception as e:
                    return f"Error Steam: {e}"

        # Fallback a Epic si no se encontró en Steam
        if platform != "steam":
            r = _try_epic()
            if r:
                return r

        return f"No encontré '{game_name}' ni en Steam ni en Epic."
