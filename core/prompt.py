"""System prompt modular: lee y compone los fragmentos de prompts/."""
from pathlib import Path

_PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"


def _load(name: str) -> str:
    p = _PROMPTS_DIR / f"{name}.txt"
    try:
        return p.read_text(encoding="utf-8").strip()
    except Exception:
        return ""


def build_system_prompt(memory_summary: str = "") -> str:
    parts: list[str] = []
    for piece in ("system", "routing", "memory"):
        txt = _load(piece)
        if txt:
            parts.append(txt)
    if memory_summary:
        parts.append(f"[MEMORIA DEL USUARIO]\n{memory_summary}")
    return "\n\n".join(parts)
