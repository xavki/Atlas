"""Abstracción de proveedor LLM. Formato unificado de historia y respuesta."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


# ----- Formato interno unificado de la conversación ------------------------
#
# History = list[Message] donde Message es uno de:
#   {"role": "user",       "content": "texto"}
#   {"role": "assistant",  "content": "texto" | None,
#                          "tool_calls": [{"id": str, "name": str, "args": dict}]}
#   {"role": "tool",       "tool_call_id": str, "name": str, "content": "texto"}
# ---------------------------------------------------------------------------


@dataclass
class LLMResponse:
    text: str = ""
    tool_calls: list[dict] = field(default_factory=list)
    raw: Any = None


class LLMProvider(ABC):
    name: str = ""

    @abstractmethod
    def generate(self,
                 system_prompt: str,
                 history: list[dict],
                 tools: list[dict],
                 model: str | None = None) -> LLMResponse:
        """Llama al LLM y devuelve respuesta unificada."""
        ...

    @property
    @abstractmethod
    def default_model(self) -> str: ...
