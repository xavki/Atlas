from datetime import datetime

from tools.base import Tool


class TimeTool(Tool):
    name = "get_time"
    description = "Devuelve la fecha y hora actuales."
    parameters = {"type": "object", "properties": {}, "required": []}

    def run(self, **kwargs) -> str:
        now = datetime.now()
        return now.strftime("%A %d de %B de %Y, %H:%M")
