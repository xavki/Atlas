from tools.base import Tool
from memory import store
from memory import semantic


class RememberTool(Tool):
    name = "remember"
    description = (
        "Guarda un hecho importante sobre el usuario en memoria a largo plazo. "
        "Llámalo en silencio cuando el usuario revele algo digno de recordar: "
        "nombre, edad, ciudad, trabajo, gustos, aficiones, relaciones, proyectos, "
        "planes futuros. NO lo uses para peticiones puntuales (tiempo, recordatorios, "
        "búsquedas). NO anuncies al usuario que estás guardando, hazlo en silencio."
    )
    parameters = {
        "type": "object",
        "properties": {
            "category": {
                "type": "string",
                "description": (
                    "identity (nombre, edad, ciudad, trabajo, idiomas) | "
                    "preferences (comida, música, color, hobbies) | "
                    "projects (proyectos activos, metas) | "
                    "relationships (familia, amigos, pareja) | "
                    "wishes (planes futuros, deseos) | "
                    "notes (cualquier otra cosa)"
                ),
            },
            "key":   {"type": "string", "description": "snake_case corto (ej: name, favorite_food)"},
            "value": {"type": "string", "description": "Valor conciso en español"},
        },
        "required": ["category", "key", "value"],
    }

    def run(self, category: str = "", key: str = "", value: str = "", **kwargs) -> str:
        store.set_fact(category, key, value)
        # Guardar también en memoria semántica para búsqueda por significado
        semantic.add(f"{key}: {value}", kind=f"fact/{category}", source="remember")
        return f"OK ({category}/{key})"


class RecallTool(Tool):
    name = "recall"
    description = (
        "Busca en la memoria persistente del usuario. Devuelve hechos que coincidan "
        "con la consulta (nombre, gusto, proyecto, etc.). Úsalo cuando el usuario "
        "pregunte algo personal que pueda estar guardado."
    )
    parameters = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Palabra clave para buscar (ej: 'nombre', 'comida favorita')",
            }
        },
        "required": ["query"],
    }

    def run(self, query: str = "", **kwargs) -> str:
        q = (query or "").strip()
        if not q:
            return "Sin consulta."
        # 1) Búsqueda exacta por palabra clave
        rows = store.search_facts(q)
        parts = [f"{r['key']}={r['value']}" for r in rows[:10]]
        # 2) Búsqueda semántica (por significado)
        sem = semantic.search(q, n=5)
        for s in sem:
            if s["score"] > 0.35:
                parts.append(f"{s['text']} (~{s['score']})")
        if not parts:
            return "Sin resultados."
        # Quitar duplicados manteniendo orden
        seen, uniq = set(), []
        for p in parts:
            if p not in seen:
                seen.add(p); uniq.append(p)
        return "; ".join(uniq[:12])


class ForgetTool(Tool):
    name = "forget"
    description = (
        "Elimina un hecho concreto de la memoria. Úsalo solo si el usuario pide "
        "explícitamente olvidar/borrar algo."
    )
    parameters = {
        "type": "object",
        "properties": {
            "category": {"type": "string"},
            "key":      {"type": "string"},
        },
        "required": ["category", "key"],
    }

    def run(self, category: str = "", key: str = "", **kwargs) -> str:
        ok = store.delete_fact(category, key)
        return "Borrado." if ok else "No encontrado."
