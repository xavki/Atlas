from abc import ABC, abstractmethod


class Tool(ABC):
    name: str = ""
    description: str = ""
    parameters: dict = {"type": "object", "properties": {}, "required": []}
    # Si True, el agente pedirá confirmación al usuario antes de ejecutar.
    dangerous: bool = False

    @abstractmethod
    def run(self, **kwargs) -> str:
        ...

    def schema(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters,
        }
