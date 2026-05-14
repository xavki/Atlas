"""Icono en system tray con menú: mostrar/ocultar, mute, salir."""
import threading

from PyQt6.QtCore import QObject, pyqtSignal


def _build_icon_image():
    """Genera un icono PNG en memoria — círculo cyan con núcleo."""
    from PIL import Image, ImageDraw
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Anillo exterior
    d.ellipse((4, 4, size - 4, size - 4), outline=(0, 212, 255, 255), width=3)
    # Núcleo
    d.ellipse((size // 2 - 10, size // 2 - 10, size // 2 + 10, size // 2 + 10),
              fill=(0, 212, 255, 255))
    return img


class TrayController(QObject):
    show_signal = pyqtSignal()
    hide_signal = pyqtSignal()
    mute_signal = pyqtSignal()
    exit_signal = pyqtSignal()

    def __init__(self, window):
        super().__init__()
        self._window = window
        self._icon = None
        self.show_signal.connect(self._do_show)
        self.hide_signal.connect(self._do_hide)
        self.mute_signal.connect(self._do_mute)
        self.exit_signal.connect(self._do_exit)

    def start(self):
        try:
            import pystray
        except Exception as e:
            print(f"[tray] pystray missing: {e}")
            return

        image = _build_icon_image()
        menu = pystray.Menu(
            pystray.MenuItem("Mostrar Atlas", lambda: self.show_signal.emit(),
                             default=True),
            pystray.MenuItem("Ocultar", lambda: self.hide_signal.emit()),
            pystray.MenuItem("Silenciar micro", lambda: self.mute_signal.emit()),
            pystray.MenuItem("Salir", lambda: self.exit_signal.emit()),
        )
        self._icon = pystray.Icon("Atlas", image, "Atlas Asistente", menu)
        threading.Thread(target=self._icon.run, daemon=True, name="tray").start()
        print("[tray] icon active")

    def stop(self):
        try:
            if self._icon:
                self._icon.stop()
        except Exception:
            pass

    def _do_show(self):
        self._window.showNormal()
        self._window.raise_()
        self._window.activateWindow()

    def _do_hide(self):
        self._window.hide()

    def _do_mute(self):
        try:
            self._window.mute_btn.click()
        except Exception:
            pass

    def _do_exit(self):
        from PyQt6.QtWidgets import QApplication
        try:
            if self._icon:
                self._icon.stop()
        except Exception:
            pass
        QApplication.quit()
