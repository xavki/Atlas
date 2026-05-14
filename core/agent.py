"""Agent orquestador: usa cualquier proveedor LLM (Claude/Gemini/OpenAI)."""
import os
from typing import Callable, Optional

from core.config import settings
from core.prompt import build_system_prompt
from core.llm import detect_provider, LLMResponse
from tools.registry import discover_tools
from memory import store as memory_store


class Agent:
    _shared_tools: list | None = None

    def __init__(self,
                 on_state: Optional[Callable[[str], None]] = None,
                 on_log: Optional[Callable[[str, str], None]] = None,
                 on_speak: Optional[Callable[[str], None]] = None,
                 on_confirm: Optional[Callable[[str], bool]] = None,
                 load_history: bool = True,
                 save_history: bool = True):
        self.on_state = on_state or (lambda s: None)
        self.on_log = on_log or (lambda r, t: None)
        self.on_speak = on_speak or (lambda t: None)
        # Por defecto se permite (los bots ya están restringidos por ID).
        self.on_confirm = on_confirm or (lambda desc: True)
        self.save_history = save_history

        if Agent._shared_tools is None:
            Agent._shared_tools = discover_tools()
            print(f"[agent] tools loaded (shared): "
                  f"{[t.name for t in Agent._shared_tools]}")
        self.tools = Agent._shared_tools
        self.tools_by_name = {t.name: t for t in self.tools}

        # Proveedor: explícito (settings.LLM_PROVIDER) o auto-detectado.
        api_key = (settings.GEMINI_API_KEY or "").strip()
        self.provider = detect_provider(api_key, provider_hint=settings.LLM_PROVIDER)

        # Modelo: respeta el de settings SI parece compatible con el proveedor,
        # si no usa el por defecto del proveedor.
        override = (settings.GEMINI_MODEL or "").strip()
        foreign_prefixes = {
            "gemini":     ("claude", "gpt-", "deepseek"),
            "anthropic":  ("gemini", "gpt-", "deepseek", "llama", "qwen"),
            "openai":     ("gemini", "claude"),
        }.get(self.provider.name, ())

        if override and not any(override.lower().startswith(p)
                                for p in foreign_prefixes):
            self.model = override
        else:
            self.model = self.provider.default_model
        print(f"[agent] provider={self.provider.name} model={self.model}")

        # Historia interna: lista de dicts con formato unificado
        self.history: list[dict] = (
            self._load_recent_history(limit=20) if load_history else []
        )

    # ----- Historia / memoria -------------------------------------------

    def _load_recent_history(self, limit: int) -> list[dict]:
        rows = memory_store.recent_messages(limit=limit)
        return [
            {"role": ("user" if r["role"] == "user" else "assistant"),
             "content": r["content"]}
            for r in rows
        ]

    # ----- Llamada al LLM con retry -------------------------------------

    def _generate_with_retry(self, system: str, tools_schema: list[dict]) -> LLMResponse:
        import time as _time
        last_error = None
        delay = 1.5
        for attempt in range(4):
            try:
                return self.provider.generate(
                    system_prompt=system,
                    history=self.history,
                    tools=tools_schema,
                    model=self.model,
                )
            except Exception as e:
                last_error = e
                msg = str(e).lower()
                retryable = any(s in msg for s in
                                ("503", "unavailable", "429", "exhaust",
                                 "rate", "overload", "timeout"))
                if not retryable or attempt == 3:
                    raise
                self.on_log("system",
                            f"LLM sobrecargado, reintentando en {delay:.0f}s...")
                _time.sleep(delay)
                delay *= 2
        if last_error:
            raise last_error
        raise RuntimeError("LLM falló sin error específico.")

    # ----- Ejecución de tools con timeout -------------------------------

    def _call_tool_with_timeout(self, tool, args: dict, timeout_s: float) -> str:
        import threading
        box = {"value": None, "done": False, "error": None}

        def _runner():
            try:
                box["value"] = tool.run(**args)
            except Exception as e:
                box["error"] = str(e)
            finally:
                box["done"] = True

        t = threading.Thread(target=_runner, daemon=True, name=f"tool-{tool.name}")
        t.start()
        t.join(timeout=timeout_s)
        if not box["done"]:
            return (f"La herramienta '{tool.name}' tardó más de "
                    f"{int(timeout_s)}s y se ha abortado.")
        if box["error"]:
            return f"Error: {box['error']}"
        return box["value"] or "OK."

    # ----- Chat principal -----------------------------------------------

    def chat(self, user_text: str) -> str:
        try:
            return self._chat_impl(user_text)
        except Exception as e:
            import traceback; traceback.print_exc()
            self.on_log("system", f"Error: {e}")
            self.on_state("IDLE")
            return ""

    def _chat_impl(self, user_text: str) -> str:
        self.on_state("THINKING")
        self.on_log("user", user_text)
        print(f"[agent] CHAT START ({self.provider.name}): {user_text[:60]}",
              flush=True)

        self.history.append({"role": "user", "content": user_text})
        if self.save_history:
            try:
                memory_store.add_message("user", user_text)
            except Exception as e:
                print(f"[agent] mem save user error: {e}")

        memory_summary = memory_store.format_facts_for_prompt()
        system = build_system_prompt(memory_summary)
        tools_schema = [t.schema() for t in self.tools]

        # Cache de tool calls ya ejecutadas en este turno (anti-duplicados)
        executed: dict[str, str] = {}

        import json as _json

        def _call_key(tc) -> str:
            try:
                return tc["name"] + ":" + _json.dumps(tc["args"], sort_keys=True)
            except Exception:
                return tc["name"] + ":" + str(tc.get("args"))

        for it in range(6):
            response = self._generate_with_retry(system, tools_schema)
            print(f"[agent] iter {it}: text={len(response.text)} "
                  f"tool_calls={len(response.tool_calls)}", flush=True)

            # Si hay tool calls: ejecutar y continuar el loop
            if response.tool_calls:
                # Añadir el turno del assistente con los tool_calls
                self.history.append({
                    "role": "assistant",
                    "content": response.text or None,
                    "tool_calls": response.tool_calls,
                })

                # Ejecutar cada tool y añadir el resultado
                for tc in response.tool_calls:
                    key = _call_key(tc)
                    # Anti-duplicado: si ya se ejecutó esta llamada idéntica,
                    # devolver el resultado cacheado sin volver a ejecutar.
                    if key in executed:
                        self.on_log("tool", f"↺ duplicada ignorada: {tc['name']}")
                        self.history.append({
                            "role": "tool",
                            "tool_call_id": tc["id"],
                            "name": tc["name"],
                            "content": executed[key],
                        })
                        continue

                    tool = self.tools_by_name.get(tc["name"])
                    if tool is None:
                        result = f"Herramienta desconocida: {tc['name']}"
                    elif getattr(tool, "dangerous", False):
                        # Pedir confirmación antes de ejecutar acciones peligrosas
                        desc = f"{tc['name']}({tc['args']})"
                        self.on_log("tool", f"⚠ confirmación requerida: {desc}")
                        if self.on_confirm(desc):
                            result = self._call_tool_with_timeout(
                                tool, tc["args"], timeout_s=20.0
                            )
                        else:
                            result = "Acción cancelada por el usuario."
                            self.on_log("tool", "✕ cancelada")
                    else:
                        self.on_log("tool", f"→ {tc['name']}({tc['args']})")
                        result = self._call_tool_with_timeout(
                            tool, tc["args"], timeout_s=20.0
                        )
                    self.on_log("tool", f"← {str(result)[:120]}")
                    executed[key] = str(result)
                    self.history.append({
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "name": tc["name"],
                        "content": str(result),
                    })
                continue

            # No hay tool_calls: respuesta final
            final = response.text.strip()
            if not final:
                # Respuesta vacía: cortar para no enloquecer
                self.on_state("IDLE")
                return "Sin respuesta del modelo. Pruébalo otra vez."

            self.history.append({"role": "assistant", "content": final})
            self.on_log("assistant", final)
            if self.save_history:
                try:
                    memory_store.add_message("assistant", final)
                except Exception as e:
                    print(f"[agent] mem save assistant error: {e}")

            self.on_state("SPEAKING")
            try:
                self._speak_streaming(final)
            except Exception as e:
                print(f"[agent] speak error: {e}")
            self.on_state("IDLE")
            return final

        self.on_state("IDLE")
        return "Demasiadas iteraciones. Pruébalo otra vez."

    def _speak_streaming(self, text: str):
        import re as _re
        chunks = _re.split(r'(?<=[.!?…])\s+', text.strip())
        chunks = [c.strip() for c in chunks if c.strip()]
        for chunk in chunks:
            try:
                self.on_speak(chunk)
            except Exception as e:
                print(f"[agent] tts chunk error: {e}")
