"""Atajo global del sistema: Ctrl+Espacio enfoca Atlas desde cualquier app."""
import threading

from PyQt6.QtCore import QObject, pyqtSignal


class GlobalHotkey(QObject):
    triggered = pyqtSignal()

    def __init__(self, hotkey_combo: str = "<ctrl>+<space>"):
        super().__init__()
        self.combo = hotkey_combo
        self._listener = None

    def start(self):
        try:
            from pynput import keyboard
        except Exception as e:
            print(f"[hotkey] pynput missing: {e}")
            return

        def _on_activate():
            self.triggered.emit()

        try:
            self._listener = keyboard.GlobalHotKeys({self.combo: _on_activate})
            # GlobalHotKeys es ya un Thread; .start() lo lanza
            self._listener.daemon = True
            self._listener.start()
            print(f"[hotkey] {self.combo} listening")
        except Exception as e:
            print(f"[hotkey] failed to register {self.combo}: {e}")

    def stop(self):
        try:
            if self._listener:
                self._listener.stop()
                self._listener = None
        except Exception:
            pass

    def rebind(self, new_combo: str):
        """Cambia la combinación en caliente."""
        self.stop()
        self.combo = (new_combo or "").strip()
        if self.combo:
            self.start()
