import importlib
import pkgutil
import inspect
from typing import List

from tools.base import Tool


def discover_tools() -> List[Tool]:
    """Find every Tool subclass in tools/* and instantiate it."""
    import tools as tools_pkg

    found: List[Tool] = []
    seen: set[str] = set()

    for _, mod_name, _ in pkgutil.iter_modules(tools_pkg.__path__):
        if mod_name in ("base", "registry", "__init__"):
            continue
        try:
            module = importlib.import_module(f"tools.{mod_name}")
        except Exception as e:
            print(f"[tools] skipped {mod_name}: {e}")
            continue

        for _, obj in inspect.getmembers(module, inspect.isclass):
            if (issubclass(obj, Tool)
                    and obj is not Tool
                    and obj.__module__ == module.__name__):
                try:
                    inst = obj()
                except Exception as e:
                    print(f"[tools] failed to init {obj.__name__}: {e}")
                    continue
                if inst.name and inst.name not in seen:
                    seen.add(inst.name)
                    found.append(inst)

    return found
