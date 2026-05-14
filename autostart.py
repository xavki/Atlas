"""
Activa/desactiva el arranque automático de Atlas al iniciar Windows.

Crea un acceso directo en la carpeta de Inicio del usuario:
  %APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs\\Startup\\Atlas.bat
"""
import os
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
PYTHONW = BASE / ".venv" / "Scripts" / "pythonw.exe"
MAIN = BASE / "main.py"

STARTUP_DIR = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
SHORTCUT = STARTUP_DIR / "Atlas.bat"


def enable() -> str:
    STARTUP_DIR.mkdir(parents=True, exist_ok=True)
    SHORTCUT.write_text(
        f'@echo off\r\ncd /d "{BASE}"\r\nstart "" "{PYTHONW}" "{MAIN}"\r\n',
        encoding="utf-8",
    )
    return f"Activado. Atlas arrancará con Windows. Archivo: {SHORTCUT}"


def disable() -> str:
    if SHORTCUT.exists():
        SHORTCUT.unlink()
        return "Desactivado."
    return "Ya estaba desactivado."


def status() -> str:
    return "ACTIVO" if SHORTCUT.exists() else "INACTIVO"


if __name__ == "__main__":
    cmd = (sys.argv[1] if len(sys.argv) > 1 else "status").lower()
    if cmd in ("on", "enable"):
        print(enable())
    elif cmd in ("off", "disable"):
        print(disable())
    else:
        print(f"Estado: {status()}")
        print(f"Uso: python autostart.py [on|off|status]")
