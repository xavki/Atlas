"""Proveedor Claude (Anthropic)."""
from core.llm.base import LLMProvider, LLMResponse


class AnthropicProvider(LLMProvider):
    name = "anthropic"

    def __init__(self, api_key: str):
        import anthropic
        self.api_key = api_key
        self.client = anthropic.Anthropic(api_key=api_key)

    @property
    def default_model(self) -> str:
        return "claude-haiku-4-5"

    def _convert_history(self, history: list[dict]):
        out = []
        for msg in history:
            role = msg["role"]
            if role == "user":
                out.append({"role": "user", "content": msg["content"]})
            elif role == "assistant":
                content = []
                if msg.get("content"):
                    content.append({"type": "text", "text": msg["content"]})
                for tc in msg.get("tool_calls", []):
                    content.append({
                        "type": "tool_use",
                        "id": tc["id"],
                        "name": tc["name"],
                        "input": tc.get("args") or {},
                    })
                out.append({"role": "assistant", "content": content})
            elif role == "tool":
                out.append({
                    "role": "user",
                    "content": [{
                        "type": "tool_result",
                        "tool_use_id": msg["tool_call_id"],
                        "content": msg["content"],
                    }],
                })
        return out

    def _convert_tools(self, tools: list[dict]):
        # Atlas tool schema: {"name","description","parameters":{...}}
        # Anthropic expects:  {"name","description","input_schema":{...}}
        return [
            {
                "name": t["name"],
                "description": t["description"],
                "input_schema": t.get("parameters") or {
                    "type": "object", "properties": {}
                },
            }
            for t in tools
        ]

    def generate(self, system_prompt, history, tools, model=None):
        model = model or self.default_model
        kwargs = dict(
            model=model,
            max_tokens=1024,
            system=system_prompt,
            messages=self._convert_history(history),
        )
        if tools:
            kwargs["tools"] = self._convert_tools(tools)

        response = self.client.messages.create(**kwargs)
        out = LLMResponse(raw=response)
        for block in response.content:
            if block.type == "text":
                out.text += block.text
            elif block.type == "tool_use":
                out.tool_calls.append({
                    "id": block.id,
                    "name": block.name,
                    "args": dict(block.input or {}),
                })
        return out
