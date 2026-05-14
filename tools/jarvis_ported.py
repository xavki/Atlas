"""
Wrappers de acciones portadas tal cual desde Jarvis Mark-XXXIX.
El código real vive en jarvis_actions/. Aquí solo añadimos schemas.
"""
import sys
from pathlib import Path

# Hacer que jarvis_actions/ sea importable
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from tools.base import Tool

# Imports laxos: si una dependencia falla, la tool queda inhabilitada.
try:
    from actions.reminder import reminder as _reminder
except Exception as e:
    print(f"[jarvis_ported] reminder unavailable: {e}")
    _reminder = None

try:
    from actions.youtube_video import youtube_video as _youtube
except Exception as e:
    print(f"[jarvis_ported] youtube unavailable: {e}")
    _youtube = None

try:
    from actions.send_message import send_message as _send_message
except Exception as e:
    print(f"[jarvis_ported] send_message unavailable: {e}")
    _send_message = None

try:
    from actions.desktop import desktop_control as _desktop
except Exception as e:
    print(f"[jarvis_ported] desktop unavailable: {e}")
    _desktop = None

try:
    from actions.file_processor import file_processor as _file_processor
except Exception as e:
    print(f"[jarvis_ported] file_processor unavailable: {e}")
    _file_processor = None


class ReminderTool(Tool):
    name = "reminder"
    description = (
        "Crea un recordatorio programado con el Programador de Tareas de Windows. "
        "Usa esta tool cuando el usuario pida que le avises o le recuerdes algo a una hora concreta."
    )
    parameters = {
        "type": "object",
        "properties": {
            "date":    {"type": "string", "description": "Fecha YYYY-MM-DD (opcional, hoy por defecto)"},
            "time":    {"type": "string", "description": "Hora HH:MM en formato 24h"},
            "message": {"type": "string", "description": "Texto del recordatorio"},
        },
        "required": ["time", "message"],
    }

    def run(self, **kwargs) -> str:
        if _reminder is None:
            return "Reminder no disponible."
        return _reminder(parameters=kwargs, response=None, player=None) or "OK."


class YoutubeTool(Tool):
    name = "youtube_video"
    description = (
        "Controla YouTube: reproduce vídeos, resume contenido, busca trending. "
        "ÚSALO cuando el usuario diga explícitamente 'en YouTube'. Para música "
        "general usa play_music (Spotify)."
    )
    parameters = {
        "type": "object",
        "properties": {
            "action": {"type": "string", "description": "play | summarize | get_info | trending (default: play)"},
            "query":  {"type": "string", "description": "Búsqueda para play"},
            "url":    {"type": "string", "description": "URL para get_info"},
            "region": {"type": "string", "description": "Código país para trending (ES, US...)"},
        },
        "required": [],
    }

    def run(self, **kwargs) -> str:
        if _youtube is None:
            return "YouTube no disponible."
        return _youtube(parameters=kwargs, response=None, player=None) or "OK."


class SendMessageTool(Tool):
    name = "send_message"
    description = (
        "Envía un mensaje por WhatsApp o Telegram (requiere tener la app instalada "
        "y al contacto en tu agenda). Solo úsalo si el usuario lo pide explícitamente."
    )
    parameters = {
        "type": "object",
        "properties": {
            "receiver":     {"type": "string", "description": "Nombre del contacto"},
            "message_text": {"type": "string", "description": "Texto del mensaje"},
            "platform":     {"type": "string", "description": "WhatsApp | Telegram"},
        },
        "required": ["receiver", "message_text", "platform"],
    }

    def run(self, **kwargs) -> str:
        if _send_message is None:
            return "send_message no disponible."
        return _send_message(parameters=kwargs, response=None, player=None, session_memory=None) or "OK."


class DesktopTool(Tool):
    name = "desktop"
    description = (
        "Controla el escritorio: cambiar fondo, organizar archivos, listar contenido, "
        "ver estadísticas. Útil para 'cambia el fondo de pantalla', 'organiza el escritorio'."
    )
    parameters = {
        "type": "object",
        "properties": {
            "action": {"type": "string", "description": "wallpaper | wallpaper_url | organize | clean | list | stats"},
            "path":   {"type": "string", "description": "Ruta de imagen para wallpaper"},
            "url":    {"type": "string", "description": "URL de imagen para wallpaper_url"},
            "mode":   {"type": "string", "description": "by_type | by_date para organize"},
        },
        "required": ["action"],
    }

    def run(self, **kwargs) -> str:
        if _desktop is None:
            return "desktop no disponible."
        return _desktop(parameters=kwargs, player=None) or "OK."


class FileProcessorTool(Tool):
    name = "file_processor"
    description = (
        "Procesa un archivo: imágenes (describir/ocr), PDF (resumir/extraer texto), "
        "Word/txt (resumir/corregir/traducir), Excel/CSV (analizar/estadísticas), "
        "código (explicar/revisar), audio/vídeo (transcribir), etc. "
        "Úsalo cuando el usuario haya subido un archivo y pida algo sobre él. "
        "Si el mensaje incluye '[archivo adjunto: ruta]', usa esa ruta como file_path."
    )
    parameters = {
        "type": "object",
        "properties": {
            "file_path":   {"type": "string", "description": "Ruta completa del archivo"},
            "action":      {"type": "string", "description": "describe|ocr|summarize|extract_text|analyze|explain|transcribe|... (auto si vacío)"},
            "instruction": {"type": "string", "description": "Instrucción libre si la acción no encaja"},
        },
        "required": ["file_path"],
    }

    def run(self, **kwargs) -> str:
        if _file_processor is None:
            return "file_processor no disponible."
        return _file_processor(parameters=kwargs, player=None) or "OK."
