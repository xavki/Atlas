"""Proveedor Gemini (Google)."""
from typing import Any

from core.llm.base import LLMProvider, LLMResponse


class GeminiProvider(LLMProvider):
    name = "gemini"

    def __init__(self, api_key: str):
        from google import genai
        self.api_key = api_key
        self.client = genai.Client(api_key=api_key)

    @property
    def default_model(self) -> str:
        return "gemini-2.5-flash-lite"

    def _convert_history(self, history: list[dict]):
        from google.genai import types
        out = []
        for msg in history:
            role = msg["role"]
            if role == "user":
                out.append(types.Content(
                    role="user",
                    parts=[types.Part(text=msg["content"])],
                ))
            elif role == "assistant":
                parts = []
                if msg.get("content"):
                    parts.append(types.Part(text=msg["content"]))
                for tc in msg.get("tool_calls", []):
                    parts.append(types.Part(function_call=types.FunctionCall(
                        name=tc["name"], args=tc.get("args") or {},
                    )))
                if parts:
                    out.append(types.Content(role="model", parts=parts))
            elif role == "tool":
                out.append(types.Content(
                    role="user",
                    parts=[types.Part.from_function_response(
                        name=msg["name"],
                        response={"result": msg["content"]},
                    )],
                ))
        return out

    def _convert_tools(self, tools: list[dict]):
        from google.genai import types
        if not tools:
            return None
        return [types.Tool(function_declarations=tools)]

    def generate(self, system_prompt, history, tools, model=None):
        from google.genai import types
        model = model or self.default_model
        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            tools=self._convert_tools(tools),
            temperature=0.7,
        )
        response = self.client.models.generate_content(
            model=model,
            contents=self._convert_history(history),
            config=config,
        )
        out = LLMResponse(raw=response)
        cand = response.candidates[0] if response.candidates else None
        if not cand or not cand.content:
            return out
        for part in cand.content.parts or []:
            if getattr(part, "function_call", None):
                fc = part.function_call
                out.tool_calls.append({
                    "id": getattr(fc, "id", "") or fc.name,
                    "name": fc.name,
                    "args": dict(fc.args or {}),
                })
            elif getattr(part, "text", None):
                out.text += part.text
        return out
