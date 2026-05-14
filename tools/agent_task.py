"""
Tool agent_task: delega objetivos complejos al sistema planner+executor+queue
portado desde Mark-XXXIX. Para una sola acción usa las tools directas; para
secuencias multi-paso, esta tool encadena varias.
"""
from tools.base import Tool

try:
    from agent.task_queue import get_queue, TaskPriority
    _AVAILABLE = True
except Exception as e:
    print(f"[agent_task] queue unavailable: {e}")
    _AVAILABLE = False


class AgentTaskTool(Tool):
    name = "agent_task"
    description = (
        "Ejecuta objetivos COMPLEJOS que requieren varios pasos coordinados "
        "(3+ acciones distintas, planificación, resultados encadenados). "
        "Ejemplos: 'investiga sobre X y guárdalo en un archivo', "
        "'busca el tiempo en 3 ciudades y compáralas', "
        "'descarga este vídeo y resúmelo'. "
        "NO lo uses para acciones simples — esas van con su tool directa."
    )
    parameters = {
        "type": "object",
        "properties": {
            "goal": {
                "type": "string",
                "description": "Descripción completa de lo que hay que conseguir.",
            },
            "priority": {
                "type": "string",
                "description": "low | normal | high (default: normal)",
            },
        },
        "required": ["goal"],
    }

    def run(self, goal: str = "", priority: str = "normal", **kwargs) -> str:
        if not _AVAILABLE:
            return "Sistema de agente no disponible."
        g = (goal or "").strip()
        if not g:
            return "Falta el objetivo."

        pmap = {"low": TaskPriority.LOW, "normal": TaskPriority.NORMAL, "high": TaskPriority.HIGH}
        pri = pmap.get((priority or "normal").lower(), TaskPriority.NORMAL)
        try:
            task_id = get_queue().submit(goal=g, priority=pri, speak=None)
            return f"Tarea iniciada (id: {task_id}). Te aviso cuando termine."
        except Exception as e:
            return f"Error: {e}"
