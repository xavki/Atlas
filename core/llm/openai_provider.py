"""Proveedor compatible con la API de OpenAI: OpenAI, Groq, OpenRouter, Ollama."""
import json

from core.llm.base import LLMProvider, LLMResponse


class OpenAICompatProvider(LLMProvider):
    """Cualquier backend que hable el protocolo de OpenAI."""

    def __init__(self, api_key: str, base_url: str | None = None,
                 provider_name: str = "openai",
                 default_model: str = "gpt-4o-mini"):
        from openai import OpenAI
        self.name = provider_name
        self.api_key = api_key or "ollama"  # Ollama no necesita key real
        self._default_model = default_model
        kwargs = {"api_key": self.api_key}
        if base_url:
            kwargs["base_url"] = base_url
        self.client = OpenAI(**kwargs)

    @property
    def default_model(self) -> str:
        return self._default_model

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
        messages = self._convert_history(system_prompt, history)
        kwargs = dict(model=model, messages=messages, temperature=0.7)
        if tools:
            kwargs["tools"] = self._convert_tools(tools)
            kwargs["tool_choice"] = "auto"

        try:
            response = self.client.chat.completions.create(**kwargs)
        except Exception as e:
            # Algunos modelos (Llama en Groq) fallan al formatear tool calls.
            # Reintentar SIN herramientas para al menos dar respuesta de texto.
            if "tool_use_failed" in str(e) or "function" in str(e).lower():
                print("[openai_provider] tool calling falló, reintento sin tools")
                response = self.client.chat.completions.create(
                    model=model, messages=messages, temperature=0.7,
                )
            else:
                raise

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


# Compatibilidad con el nombre antiguo
OpenAIProvider = OpenAICompatProvider
