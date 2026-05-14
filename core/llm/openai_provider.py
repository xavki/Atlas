"""Proveedor OpenAI (ChatGPT)."""
import json

from core.llm.base import LLMProvider, LLMResponse


class OpenAIProvider(LLMProvider):
    name = "openai"

    def __init__(self, api_key: str):
        from openai import OpenAI
        self.api_key = api_key
        self.client = OpenAI(api_key=api_key)

    @property
    def default_model(self) -> str:
        return "gpt-4o-mini"

    def _convert_history(self, system_prompt: str, history: list[dict]):
        out = [{"role": "system", "content": system_prompt}]
        for msg in history:
            role = msg["role"]
            if role == "user":
                out.append({"role": "user", "content": msg["content"]})
            elif role == "assistant":
                m = {"role": "assistant", "content": msg.get("content") or None}
                if msg.get("tool_calls"):
                    m["tool_calls"] = [{
                        "id": tc["id"],
                        "type": "function",
                        "function": {
                            "name": tc["name"],
                            "arguments": json.dumps(tc.get("args") or {}),
                        },
                    } for tc in msg["tool_calls"]]
                out.append(m)
            elif role == "tool":
                out.append({
                    "role": "tool",
                    "tool_call_id": msg["tool_call_id"],
                    "content": msg["content"],
                })
        return out

    def _convert_tools(self, tools: list[dict]):
        return [{
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t["description"],
                "parameters": t.get("parameters") or {
                    "type": "object", "properties": {}
                },
            },
        } for t in tools]

    def generate(self, system_prompt, history, tools, model=None):
        model = model or self.default_model
        kwargs = dict(
            model=model,
            messages=self._convert_history(system_prompt, history),
            temperature=0.7,
        )
        if tools:
            kwargs["tools"] = self._convert_tools(tools)

        response = self.client.chat.completions.create(**kwargs)
        msg = response.choices[0].message
        out = LLMResponse(raw=response)
        if msg.content:
            out.text = msg.content
        for tc in (msg.tool_calls or []):
            try:
                args = json.loads(tc.function.arguments or "{}")
            except Exception:
                args = {}
            out.tool_calls.append({
                "id": tc.id,
                "name": tc.function.name,
                "args": args,
            })
        return out
