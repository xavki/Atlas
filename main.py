import sys
from pathlib import Path

# Forzar UTF-8 para que emojis y acentos no crasheen en Windows cp1252.
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

sys.path.insert(0, str(Path(__file__).resolve().parent))

from core.config import settings
from core.agent import Agent
from ui.main_window import MainWindow


def main():
    if not settings.GEMINI_API_KEY:
        print("ERROR: Falta GEMINI_API_KEY en .env")
        sys.exit(1)

    # --- TTS ---
    tts_instance = None
    try:
        from voice.tts import TTS
        tts_instance = TTS()
    except Exception as e:
        print(f"[main] TTS no disponible: {e}")

    def agent_factory(on_state, on_log):
        speak_fn = (
            (lambda text: tts_instance.speak(text, blocking=True))
            if tts_instance else (lambda text: None)
        )
        return Agent(on_state=on_state, on_log=on_log, on_speak=speak_fn)

    # --- STT (compartida entre listener de escritorio y notas de voz Telegram) ---
    stt = None
    try:
        from voice.stt import STT
        stt = STT()
    except Exception as e:
        print(f"[main] STT no disponible: {e}")

    # --- listener factory ---
    listener_factory = None
    if stt is not None:
        try:
            from voice.listener import VoiceListener

            def make_listener(on_command, on_state, on_log):
                return VoiceListener(
                    stt=stt, on_command=on_command,
                    on_state=on_state, on_log=on_log,
                )
            listener_factory = make_listener
        except Exception as e:
            print(f"[main] Voz desactivada: {e}")

    # --- Qt app ---
    from PyQt6.QtWidgets import QApplication
    app = QApplication(sys.argv)
    # Mantener vivo al cerrar ventana (tray)
    app.setQuitOnLastWindowClosed(False)

    win = MainWindow(agent_factory, listener=None)

    if listener_factory is not None:
        listener = listener_factory(
            on_command=lambda text: win.handle_command(text),
            on_state=lambda s: win.state_signal.emit(s),
            on_log=lambda role, text: win.log_signal.emit(role, text),
        )
        win.listener = listener
        listener.start()
        win.state_signal.emit("LISTEN")

    # --- System tray ---
    try:
        from ui.tray import TrayController
        tray = TrayController(win)
        tray.start()
    except Exception as e:
        print(f"[main] tray disabled: {e}")

    # --- Canal Telegram ---
    try:
        if settings.TELEGRAM_TOKEN:
            from channels.telegram_bot import TelegramChannel
            tg = TelegramChannel(stt=stt)  # stt para transcribir notas de voz
            tg.start()
    except Exception as e:
        print(f"[main] telegram disabled: {e}")

    # --- Canal Discord ---
    try:
        if settings.DISCORD_TOKEN:
            from channels.discord_bot import DiscordChannel
            dc = DiscordChannel()
            dc.start()
    except Exception as e:
        print(f"[main] discord disabled: {e}")

    # --- Global hotkey: Ctrl+Espacio ---
    try:
        from ui.hotkey import GlobalHotkey

        def _focus_atlas():
            win.showNormal()
            win.raise_()
            win.activateWindow()
            try: win.input.setFocus()
            except Exception: pass

        hk = GlobalHotkey("<ctrl>+<space>")
        hk.triggered.connect(_focus_atlas)
        hk.start()
    except Exception as e:
        print(f"[main] hotkey disabled: {e}")

    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
