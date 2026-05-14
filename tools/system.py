"""Control del sistema: volumen, brillo, bloqueo, suspender, apagar."""
import os
import sys
import subprocess

from tools.base import Tool


def _set_volume(level: int) -> str:
    level = max(0, min(100, int(level)))
    if sys.platform == "win32":
        try:
            from ctypes import cast, POINTER
            from comtypes import CLSCTX_ALL
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
            devices = AudioUtilities.GetSpeakers()
            interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            vol = cast(interface, POINTER(IAudioEndpointVolume))
            vol.SetMasterVolumeLevelScalar(level / 100.0, None)
            return f"Volumen al {level}%."
        except Exception as e:
            return f"No pude cambiar el volumen: {e}"
    if sys.platform == "darwin":
        subprocess.run(["osascript", "-e", f"set volume output volume {level}"])
        return f"Volumen al {level}%."
    subprocess.run(["amixer", "-D", "pulse", "sset", "Master", f"{level}%"])
    return f"Volumen al {level}%."


def _set_brightness(level: int) -> str:
    try:
        import screen_brightness_control as sbc
        sbc.set_brightness(int(level))
        return f"Brillo al {level}%."
    except Exception as e:
        return f"No pude cambiar el brillo: {e}"


def _lock() -> str:
    if sys.platform == "win32":
        subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"])
        return "Bloqueado."
    if sys.platform == "darwin":
        subprocess.run(["pmset", "displaysleepnow"])
        return "Pantalla bloqueada."
    subprocess.run(["loginctl", "lock-session"])
    return "Sesión bloqueada."


def _sleep() -> str:
    if sys.platform == "win32":
        subprocess.run(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"])
        return "Suspendiendo..."
    if sys.platform == "darwin":
        subprocess.run(["pmset", "sleepnow"])
        return "Suspendiendo..."
    subprocess.run(["systemctl", "suspend"])
    return "Suspendiendo..."


def _shutdown(delay_s: int = 5) -> str:
    if sys.platform == "win32":
        subprocess.run(["shutdown", "/s", "/t", str(delay_s)])
    else:
        subprocess.run(["shutdown", "-h", "now"])
    return f"Apagando en {delay_s}s. Usa 'cancel_shutdown' para abortar."


def _cancel_shutdown() -> str:
    if sys.platform == "win32":
        subprocess.run(["shutdown", "/a"])
        return "Apagado cancelado."
    return "Cancelar apagado solo soportado en Windows."


class SystemTool(Tool):
    name = "system_control"
    dangerous = True  # puede apagar/suspender/bloquear el equipo
    description = (
        "Controla el sistema operativo: volumen, brillo, bloquear pantalla, "
        "suspender, apagar el equipo. Úsalo cuando el usuario lo pida explícitamente."
    )
    parameters = {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "description": (
                    "volume | brightness | lock | sleep | shutdown | cancel_shutdown"
                ),
            },
            "value": {
                "type": "integer",
                "description": "Para volume/brightness: 0-100. Para shutdown: segundos de delay.",
            },
        },
        "required": ["action"],
    }

    def run(self, action: str = "", value: int = 0, **kwargs) -> str:
        a = (action or "").lower().strip()
        try:
            v = int(value) if value not in (None, "") else 0
        except Exception:
            v = 0

        if a == "volume":   return _set_volume(v if v else 50)
        if a == "brightness": return _set_brightness(v if v else 70)
        if a == "lock":     return _lock()
        if a == "sleep":    return _sleep()
        if a == "shutdown": return _shutdown(v if v else 5)
        if a == "cancel_shutdown": return _cancel_shutdown()
        return f"Acción desconocida: {action}"
