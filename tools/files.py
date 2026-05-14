"""Operaciones básicas de archivos y carpetas."""
import os
import shutil
from pathlib import Path

from tools.base import Tool

_SHORTCUTS = {
    "desktop":   Path.home() / "Desktop",
    "escritorio": Path.home() / "Desktop",
    "downloads": Path.home() / "Downloads",
    "descargas": Path.home() / "Downloads",
    "documents": Path.home() / "Documents",
    "documentos": Path.home() / "Documents",
    "home":      Path.home(),
    "música":    Path.home() / "Music",
    "music":     Path.home() / "Music",
    "imágenes":  Path.home() / "Pictures",
    "pictures":  Path.home() / "Pictures",
}


def _resolve(path: str) -> Path:
    p = (path or "").strip()
    if not p:
        return Path.home()
    key = p.lower()
    if key in _SHORTCUTS:
        return _SHORTCUTS[key]
    return Path(os.path.expandvars(os.path.expanduser(p))).resolve()


class FilesTool(Tool):
    name = "files"
    dangerous = True  # puede borrar/mover archivos
    description = (
        "Maneja archivos y carpetas: listar, leer, escribir, copiar, mover, "
        "borrar, buscar. Soporta atajos: desktop/escritorio, downloads/descargas, "
        "documents/documentos, home, music, pictures."
    )
    parameters = {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "description": "list | read | write | delete | move | copy | rename | find | info",
            },
            "path":        {"type": "string", "description": "Ruta o atajo"},
            "destination": {"type": "string", "description": "Para move/copy/rename"},
            "content":     {"type": "string", "description": "Para write"},
            "pattern":     {"type": "string", "description": "Para find: patrón (ej: *.pdf)"},
        },
        "required": ["action"],
    }

    def run(self, action: str = "", path: str = "", destination: str = "",
            content: str = "", pattern: str = "", **kwargs) -> str:
        a = (action or "").lower().strip()
        p = _resolve(path)

        try:
            if a == "list":
                if not p.exists():
                    return f"No existe: {p}"
                if p.is_file():
                    return f"{p} es un archivo."
                items = sorted(os.listdir(p))[:30]
                return f"{p} ({len(items)} elementos): " + ", ".join(items)

            if a == "read":
                if not p.exists() or p.is_dir():
                    return f"No es un archivo: {p}"
                try:
                    text = p.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    return f"No se pudo leer {p} como texto."
                if len(text) > 4000:
                    text = text[:4000] + "\n... (truncado)"
                return text

            if a == "write":
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content or "", encoding="utf-8")
                return f"Escrito: {p}"

            if a == "delete":
                if not p.exists():
                    return f"No existe: {p}"
                if p.is_dir():
                    shutil.rmtree(p)
                else:
                    p.unlink()
                return f"Borrado: {p}"

            if a == "move":
                dst = _resolve(destination)
                shutil.move(str(p), str(dst))
                return f"Movido a: {dst}"

            if a == "copy":
                dst = _resolve(destination)
                if p.is_dir():
                    shutil.copytree(p, dst)
                else:
                    shutil.copy2(p, dst)
                return f"Copiado a: {dst}"

            if a == "rename":
                new_path = p.parent / destination
                p.rename(new_path)
                return f"Renombrado: {new_path}"

            if a == "find":
                if not p.exists() or p.is_file():
                    p = _resolve(".")
                pat = pattern or "*"
                results = list(p.rglob(pat))[:25]
                if not results:
                    return f"Sin resultados para '{pat}' en {p}."
                return f"{len(results)} resultados: " + ", ".join(str(r) for r in results)

            if a == "info":
                if not p.exists():
                    return f"No existe: {p}"
                stat = p.stat()
                kind = "carpeta" if p.is_dir() else "archivo"
                size = stat.st_size
                return f"{p} — {kind}, {size} bytes"

            return f"Acción desconocida: {action}"
        except Exception as e:
            return f"Error: {e}"
