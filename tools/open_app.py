import os
import shutil
import subprocess
import platform

from tools.base import Tool

_SYSTEM = platform.system()

_ALIASES = {
    "chrome": "chrome", "google chrome": "chrome",
    "edge": "msedge", "firefox": "firefox", "brave": "brave",
    "spotify": "spotify", "discord": "Discord", "whatsapp": "WhatsApp",
    "telegram": "Telegram", "steam": "steam", "vscode": "code",
    "visual studio code": "code", "notepad": "notepad.exe",
    "calculator": "calc.exe", "terminal": "wt", "explorer": "explorer.exe",
    "settings": "ms-settings:",
}


class OpenAppTool(Tool):
    name = "open_app"
    description = (
        "Abre una aplicación del sistema. Úsalo cuando el usuario pida abrir, "
        "lanzar o iniciar cualquier programa."
    )
    parameters = {
        "type": "object",
        "properties": {
            "app_name": {
                "type": "string",
                "description": "Nombre de la app (chrome, spotify, vscode, etc.)",
            }
        },
        "required": ["app_name"],
    }

    def run(self, app_name: str = "", **kwargs) -> str:
        key = (app_name or "").strip().lower()
        target = _ALIASES.get(key, app_name)

        if _SYSTEM == "Darwin":
            try:
                subprocess.run(["open", "-a", target], timeout=5)
                return f"Abriendo {app_name}."
            except Exception as e:
                return f"No pude abrir {app_name}: {e}"

        if _SYSTEM == "Linux":
            binary = shutil.which(target) or shutil.which(target.lower())
            if binary:
                subprocess.Popen([binary])
                return f"Abriendo {app_name}."
            return f"No encontré {app_name}."

        # Windows
        if ":" in target:  # URI scheme (ms-settings:)
            try:
                os.startfile(target)
                return f"Abriendo {app_name}."
            except Exception:
                pass
        if shutil.which(target):
            subprocess.Popen(target, shell=True)
            return f"Abriendo {app_name}."

        # Fallback: Start menu search via keyboard
        try:
            import pyautogui  # type: ignore
            pyautogui.press("win")
            pyautogui.write(target, interval=0.03)
            pyautogui.press("enter")
            return f"Abriendo {app_name}."
        except Exception as e:
            return f"No pude abrir {app_name}: {e}"
