import math
import threading
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer, QRectF, QPointF, pyqtSignal
from PyQt6.QtGui import (
    QColor, QPainter, QPen, QBrush, QRadialGradient,
    QFont, QShortcut, QKeySequence,
)
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QTextEdit, QLabel, QPushButton, QFrame, QDialog,
    QDialogButtonBox, QFileDialog, QComboBox,
)


# --- Palette inspired in Jarvis Mark-XXXIX ----------------------------------

class C:
    BG       = "#00060a"
    PANEL    = "#020d15"
    PANEL_2  = "#031018"
    BORDER   = "#0d3347"
    BORDER_B = "#1a5c7a"
    PRI      = "#00d4ff"   # cyan principal
    PRI_DIM  = "#007a99"
    ACC      = "#ff8a3d"   # naranja Stark
    GREEN    = "#3affb0"
    RED      = "#ff3a6b"
    TEXT     = "#cdf2ff"
    TEXT_DIM = "#5aa9c4"
    TEXT_LOW = "#2d6a83"


STATE_COLORS = {
    "IDLE":      QColor(C.PRI),
    "LISTEN":    QColor(C.GREEN),
    "LISTENING": QColor(C.GREEN),
    "THINKING":  QColor(C.ACC),
    "SPEAKING":  QColor(C.PRI),
    "ERROR":     QColor(C.RED),
}

STATE_LABELS = {
    "IDLE": "EN REPOSO",
    "LISTEN": "ESCUCHANDO",
    "LISTENING": "ESCUCHANDO",
    "THINKING": "PROCESANDO",
    "SPEAKING": "HABLANDO",
    "ERROR": "ERROR",
}


# --- Orb ---------------------------------------------------------------------

class Orb(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(320, 320)
        self._phase = 0.0
        self._state = "IDLE"
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(30)

    def set_state(self, state: str):
        if state in STATE_COLORS:
            self._state = state
            self.update()

    def _tick(self):
        self._phase += 0.05
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        cx, cy = w / 2, h / 2
        R = min(w, h) / 2 - 24

        color = STATE_COLORS[self._state]
        pulse = (math.sin(self._phase) + 1) / 2
        pulse2 = (math.sin(self._phase * 1.7) + 1) / 2

        p.setPen(QPen(QColor(C.BORDER), 1))
        for r_mult in (1.25, 1.5):
            rr = R * r_mult
            p.setOpacity(0.10)
            p.drawEllipse(QRectF(cx - rr, cy - rr, rr * 2, rr * 2))
        p.setOpacity(1.0)

        glow = QRadialGradient(cx, cy, R * 1.6)
        c1 = QColor(color); c1.setAlpha(int(140 * pulse + 60))
        glow.setColorAt(0.0, c1)
        glow.setColorAt(0.6, QColor(color.red(), color.green(), color.blue(), 30))
        glow.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setBrush(QBrush(glow))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(cx, cy), R * 1.6, R * 1.6)

        pen = QPen(color, 2.5)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        rect = QRectF(cx - R, cy - R, R * 2, R * 2)
        rot = int((self._phase * 50) % 360) * 16
        for ang in (0, 90, 180, 270):
            p.drawArc(rect, rot + ang * 16, 60 * 16)

        Rm = R * 0.78
        prect = QRectF(cx - Rm, cy - Rm, Rm * 2, Rm * 2)
        p.setPen(QPen(color, 1.5))
        rot2 = int((-self._phase * 80) % 360) * 16
        for ang in (0, 120, 240):
            p.drawArc(prect, rot2 + ang * 16, 70 * 16)

        p.setPen(QPen(QColor(color.red(), color.green(), color.blue(), 180), 2))
        Ri = R * 0.55
        for i in range(36):
            a = math.radians(i * 10 + self._phase * 18)
            x1 = cx + math.cos(a) * Ri
            y1 = cy + math.sin(a) * Ri
            x2 = cx + math.cos(a) * (Ri + 8 + pulse2 * 4)
            y2 = cy + math.sin(a) * (Ri + 8 + pulse2 * 4)
            p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

        core_r = R * 0.32 * (0.92 + 0.08 * pulse)
        cg = QRadialGradient(cx, cy, core_r)
        cg.setColorAt(0.0, QColor(255, 255, 255, 240))
        cg.setColorAt(0.4, color)
        c_edge = QColor(color); c_edge.setAlpha(0)
        cg.setColorAt(1.0, c_edge)
        p.setBrush(QBrush(cg))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(cx, cy), core_r, core_r)

        p.setPen(QColor(C.TEXT))
        p.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        p.drawText(
            QRectF(0, h - 24, w, 20),
            int(Qt.AlignmentFlag.AlignHCenter),
            STATE_LABELS.get(self._state, self._state),
        )


# --- Chat bubble widget ------------------------------------------------------

class ChatLog(QTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setStyleSheet(f"""
            QTextEdit {{
                background: transparent;
                color: {C.TEXT};
                font-family: 'Segoe UI', 'Inter', sans-serif;
                font-size: 11pt;
                padding: 4px;
            }}
            QScrollBar:vertical {{
                background: transparent;
                width: 8px;
            }}
            QScrollBar::handle:vertical {{
                background: {C.BORDER_B};
                border-radius: 4px;
                min-height: 30px;
            }}
            QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
        """)

    def append_message(self, role: str, text: str):
        styles = {
            "user":      (C.PRI,   "Tú"),
            "assistant": (C.TEXT,  "Atlas"),
            "tool":      (C.TEXT_DIM, "·"),
            "system":    (C.TEXT_LOW, "·"),
            "heard":     (C.GREEN, "🎤"),
        }
        color, who = styles.get(role, (C.TEXT, role))
        bg = {
            "user":      "#012633",
            "assistant": "#021824",
            "tool":      "transparent",
            "heard":     "#021c1a",
            "system":    "transparent",
        }.get(role, "transparent")

        html = (
            f'<div style="margin:6px 0;">'
            f'<span style="color:{color}; font-weight:bold; font-size:9pt;">'
            f'{who}</span> '
            f'<div style="background:{bg}; padding:6px 10px; '
            f'border-left:2px solid {color}; margin-top:2px; '
            f'border-radius:0 6px 6px 0; color:{C.TEXT};">'
            f'{self._escape(text)}</div></div>'
        )
        self.append(html)
        sb = self.verticalScrollBar()
        sb.setValue(sb.maximum())

    @staticmethod
    def _escape(s: str) -> str:
        return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                  .replace("\n", "<br>"))


# --- API Key dialog ----------------------------------------------------------

_PROVIDERS = [
    ("auto",       "Auto-detectar"),
    ("gemini",     "Gemini (Google)"),
    ("anthropic",  "Claude (Anthropic)"),
    ("openai",     "ChatGPT (OpenAI)"),
    ("groq",       "Groq"),
    ("openrouter", "OpenRouter"),
    ("deepseek",   "DeepSeek"),
    ("ollama",     "Ollama (local)"),
]


class ApiKeyDialog(QDialog):
    def __init__(self, current_key: str, current_provider: str = "auto",
                 current_model: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Configurar modelo / API Key")
        self.setModal(True)
        self.setFixedWidth(500)
        self.setStyleSheet(f"""
            QDialog {{
                background: {C.PANEL};
                border: 1px solid {C.BORDER_B};
                border-radius: 10px;
            }}
            QLabel {{ color: {C.TEXT_DIM}; font-size: 9pt; background: transparent; }}
            QLineEdit {{
                background: {C.BG}; color: {C.TEXT};
                border: 1px solid {C.BORDER}; border-radius: 6px;
                padding: 8px 12px; font-size: 10pt; font-family: Consolas;
            }}
            QLineEdit:focus {{ border: 1px solid {C.PRI_DIM}; }}
            QComboBox {{
                background: {C.BG}; color: {C.TEXT};
                border: 1px solid {C.BORDER}; border-radius: 6px;
                padding: 7px 12px; font-size: 10pt;
            }}
            QComboBox:focus {{ border: 1px solid {C.PRI_DIM}; }}
            QComboBox QAbstractItemView {{
                background: {C.PANEL_2}; color: {C.TEXT};
                selection-background-color: {C.PRI_DIM};
            }}
            QPushButton {{
                background: {C.PANEL_2}; color: {C.TEXT};
                border: 1px solid {C.BORDER}; border-radius: 6px;
                padding: 8px 18px; font-weight: bold;
            }}
            QPushButton:hover {{ border: 1px solid {C.PRI_DIM}; color: {C.PRI}; }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        title = QLabel("MODELO Y API KEY")
        title.setStyleSheet(
            f"color:{C.PRI}; font-size:11pt; font-weight:bold; "
            f"letter-spacing:3px; background:transparent;"
        )
        layout.addWidget(title)

        # Proveedor
        layout.addWidget(QLabel("Proveedor"))
        self.provider_combo = QComboBox()
        for pid, plabel in _PROVIDERS:
            self.provider_combo.addItem(plabel, pid)
        idx = next((i for i, (pid, _) in enumerate(_PROVIDERS)
                    if pid == (current_provider or "auto")), 0)
        self.provider_combo.setCurrentIndex(idx)
        self.provider_combo.currentIndexChanged.connect(self._on_provider_change)
        layout.addWidget(self.provider_combo)

        # API Key
        layout.addWidget(QLabel("API Key"))
        self.key_input = QLineEdit()
        self.key_input.setEchoMode(QLineEdit.EchoMode.Password)
        if current_key:
            self.key_input.setText(current_key)
        layout.addWidget(self.key_input)

        show_row = QHBoxLayout()
        self._hint = QLabel("")
        self._hint.setStyleSheet(
            f"color:{C.TEXT_LOW}; font-size:8pt; background:transparent;"
        )
        show_row.addWidget(self._hint)
        show_row.addStretch()
        self._show_btn = QPushButton("Mostrar")
        self._show_btn.setCheckable(True)
        self._show_btn.setFixedWidth(80)
        self._show_btn.setStyleSheet(
            f"QPushButton {{ background:transparent; color:{C.TEXT_LOW}; "
            f"border:none; font-size:8pt; padding:2px 6px; }}"
            f"QPushButton:hover {{ color:{C.PRI}; }}"
        )
        self._show_btn.toggled.connect(self._toggle_visibility)
        show_row.addWidget(self._show_btn)
        layout.addLayout(show_row)

        # Modelo
        layout.addWidget(QLabel("Modelo (opcional, vacío = por defecto del proveedor)"))
        self.model_input = QLineEdit()
        self.model_input.setEchoMode(QLineEdit.EchoMode.Normal)
        if current_model:
            self.model_input.setText(current_model)
        layout.addWidget(self.model_input)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Guardar")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self._on_provider_change()

    _HINTS = {
        "auto":       "Atlas adivina el proveedor por el prefijo de la clave.",
        "gemini":     "Clave de aistudio.google.com/apikey (empieza por AIza…)",
        "anthropic":  "Clave de console.anthropic.com (empieza por sk-ant-…)",
        "openai":     "Clave de platform.openai.com (empieza por sk-…)",
        "groq":       "Clave GRATIS de console.groq.com (empieza por gsk_…)",
        "openrouter": "Clave de openrouter.ai (empieza por sk-or-…)",
        "deepseek":   "Clave de platform.deepseek.com (empieza por sk-…)",
        "ollama":     "Local: no necesita clave. Requiere Ollama corriendo.",
    }
    _MODEL_PLACEHOLDER = {
        "auto":       "",
        "gemini":     "gemini-2.5-flash-lite",
        "anthropic":  "claude-haiku-4-5",
        "openai":     "gpt-4o-mini",
        "groq":       "openai/gpt-oss-120b",
        "openrouter": "openai/gpt-oss-120b:free",
        "deepseek":   "deepseek-chat",
        "ollama":     "llama3.2",
    }

    def _on_provider_change(self):
        pid = self.provider_combo.currentData()
        self._hint.setText(self._HINTS.get(pid, ""))
        self.model_input.setPlaceholderText(
            self._MODEL_PLACEHOLDER.get(pid, "") or "por defecto"
        )
        # Ollama no necesita key
        self.key_input.setEnabled(pid != "ollama")

    def _toggle_visibility(self, visible: bool):
        self.key_input.setEchoMode(
            QLineEdit.EchoMode.Normal if visible else QLineEdit.EchoMode.Password
        )
        self._show_btn.setText("Ocultar" if visible else "Mostrar")

    def get_key(self) -> str:
        return self.key_input.text().strip()

    def get_provider(self) -> str:
        return self.provider_combo.currentData()

    def get_model(self) -> str:
        return self.model_input.text().strip()


# --- Settings dialog (atajos + visibilidad) ----------------------------------

class _HotkeyCapture(QLineEdit):
    """Campo que captura una combinación de teclas al pulsarla."""
    def __init__(self, combo: str = "", parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setText(combo)
        self.setPlaceholderText("Click aquí y pulsa la combinación…")

    def keyPressEvent(self, e):
        from PyQt6.QtCore import Qt as _Qt
        mods = []
        m = e.modifiers()
        if m & _Qt.KeyboardModifier.ControlModifier: mods.append("<ctrl>")
        if m & _Qt.KeyboardModifier.AltModifier:     mods.append("<alt>")
        if m & _Qt.KeyboardModifier.ShiftModifier:   mods.append("<shift>")
        if m & _Qt.KeyboardModifier.MetaModifier:    mods.append("<cmd>")

        key = e.key()
        special = {
            _Qt.Key.Key_Space: "<space>", _Qt.Key.Key_Return: "<enter>",
            _Qt.Key.Key_Tab: "<tab>", _Qt.Key.Key_Escape: "<esc>",
        }
        if key in special:
            keyname = special[key]
        elif _Qt.Key.Key_F1 <= key <= _Qt.Key.Key_F12:
            keyname = f"<f{key - _Qt.Key.Key_F1 + 1}>"
        else:
            txt = e.text().strip().lower()
            keyname = txt if txt else None

        if keyname and mods:
            self.setText("+".join(mods + [keyname]))
        elif keyname and keyname.startswith("<f"):
            self.setText(keyname)


class SettingsDialog(QDialog):
    def __init__(self, focus_hotkey: str, mute_hotkey: str,
                 show_tool_calls: bool, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Ajustes")
        self.setModal(True)
        self.setFixedWidth(500) if False else self.setFixedWidth(500)
        self.setStyleSheet(f"""
            QDialog {{ background:{C.PANEL}; border:1px solid {C.BORDER_B};
                       border-radius:10px; }}
            QLabel {{ color:{C.TEXT_DIM}; font-size:9pt; background:transparent; }}
            QLineEdit {{
                background:{C.BG}; color:{C.TEXT}; border:1px solid {C.BORDER};
                border-radius:6px; padding:8px 12px; font-size:10pt;
                font-family:Consolas;
            }}
            QLineEdit:focus {{ border:1px solid {C.PRI_DIM}; }}
            QPushButton {{
                background:{C.PANEL_2}; color:{C.TEXT}; border:1px solid {C.BORDER};
                border-radius:6px; padding:8px 18px; font-weight:bold;
            }}
            QPushButton:hover {{ border:1px solid {C.PRI_DIM}; color:{C.PRI}; }}
            QCheckBox {{ color:{C.TEXT}; font-size:10pt; background:transparent; }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        title = QLabel("AJUSTES")
        title.setStyleSheet(
            f"color:{C.PRI}; font-size:11pt; font-weight:bold; "
            f"letter-spacing:3px; background:transparent;"
        )
        layout.addWidget(title)

        # Atajo para traer Atlas al frente
        layout.addWidget(QLabel("Atajo para abrir Atlas (global)"))
        self.focus_input = _HotkeyCapture(focus_hotkey)
        layout.addWidget(self.focus_input)

        # Atajo para mutear
        layout.addWidget(QLabel("Atajo para silenciar/activar micro (global, opcional)"))
        mute_row = QHBoxLayout()
        self.mute_input = _HotkeyCapture(mute_hotkey)
        mute_row.addWidget(self.mute_input, 1)
        clear_mute = QPushButton("limpiar")
        clear_mute.setFixedWidth(80)
        clear_mute.clicked.connect(lambda: self.mute_input.setText(""))
        mute_row.addWidget(clear_mute)
        layout.addLayout(mute_row)

        hint = QLabel("Haz click en el campo y pulsa la combinación "
                      "(ej: Ctrl+Alt+M).")
        hint.setStyleSheet(f"color:{C.TEXT_LOW}; font-size:8pt; background:transparent;")
        layout.addWidget(hint)

        layout.addSpacing(6)

        # Mostrar consultas de herramientas
        from PyQt6.QtWidgets import QCheckBox
        self.show_tools_cb = QCheckBox(
            "Mostrar las consultas de herramientas en el chat"
        )
        self.show_tools_cb.setChecked(show_tool_calls)
        layout.addWidget(self.show_tools_cb)
        cb_hint = QLabel("Si está desactivado, no verás las llamadas internas "
                         "(→ get_time, etc.), solo las respuestas.")
        cb_hint.setStyleSheet(f"color:{C.TEXT_LOW}; font-size:8pt; background:transparent;")
        cb_hint.setWordWrap(True)
        layout.addWidget(cb_hint)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Guardar")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_focus_hotkey(self) -> str:
        return self.focus_input.text().strip()

    def get_mute_hotkey(self) -> str:
        return self.mute_input.text().strip()

    def get_show_tool_calls(self) -> bool:
        return self.show_tools_cb.isChecked()


# --- File drop zone ----------------------------------------------------------

class FileDropZone(QFrame):
    """Zona para arrastrar/soltar o seleccionar un archivo. Notifica con un callback."""

    def __init__(self, on_file, parent=None):
        super().__init__(parent)
        self._on_file = on_file
        self.current_file = None
        self.setAcceptDrops(True)
        self.setFixedHeight(110)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._apply_style(idle=True)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(2)

        self._icon = QLabel("📎")
        self._icon.setStyleSheet("font-size:22pt; background:transparent; border:none;")
        self._icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self._icon)

        self._label = QLabel("Arrastra un archivo aquí\no haz click para elegir")
        self._label.setStyleSheet(
            f"color:{C.TEXT_DIM}; font-size:9pt; background:transparent; border:none;"
        )
        self._label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self._label)

        self._clear = QPushButton("✕ quitar")
        self._clear.setFixedHeight(20)
        self._clear.setStyleSheet(
            f"QPushButton {{ background:transparent; color:{C.TEXT_LOW}; "
            f"border:none; font-size:8pt; }} "
            f"QPushButton:hover {{ color:{C.RED}; }}"
        )
        self._clear.clicked.connect(self.clear_file)
        self._clear.hide()
        lay.addWidget(self._clear)

    def _apply_style(self, idle=True, hover=False):
        border = C.PRI if hover else (C.BORDER if idle else C.GREEN)
        bg = C.PANEL_2 if not hover else C.PANEL
        self.setStyleSheet(
            f"FileDropZone {{ background:{bg}; border:2px dashed {border}; "
            f"border-radius:10px; }}"
        )

    def mousePressEvent(self, _):
        path, _f = QFileDialog.getOpenFileName(self, "Elige un archivo")
        if path:
            self._set_file(path)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
            self._apply_style(hover=True)

    def dragLeaveEvent(self, _):
        self._apply_style(idle=(self.current_file is None))

    def dropEvent(self, e):
        urls = e.mimeData().urls()
        if urls:
            self._set_file(urls[0].toLocalFile())
        self._apply_style(idle=(self.current_file is None))

    def _set_file(self, path: str):
        self.current_file = path
        name = Path(path).name
        if len(name) > 32:
            name = name[:29] + "..."
        self._icon.setText("📄")
        self._label.setText(f"<b style='color:{C.GREEN};'>{name}</b><br>"
                            f"<span style='color:{C.TEXT_LOW}; font-size:8pt;'>"
                            f"listo · pídeme algo sobre él</span>")
        self._clear.show()
        self._apply_style(idle=False)
        try:
            self._on_file(path)
        except Exception:
            pass

    def clear_file(self):
        self.current_file = None
        self._icon.setText("📎")
        self._label.setText("Arrastra un archivo aquí\no haz click para elegir")
        self._clear.hide()
        self._apply_style(idle=True)


# --- Main window -------------------------------------------------------------

class MainWindow(QMainWindow):
    log_signal = pyqtSignal(str, str)
    state_signal = pyqtSignal(str)
    confirm_signal = pyqtSignal(str)

    def __init__(self, agent_factory, listener=None):
        super().__init__()
        from core.config import settings as _s
        self.listener = listener
        self._agent_factory = agent_factory
        self.current_file = None
        self.show_tool_calls = _s.SHOW_TOOL_CALLS
        self._focus_hotkey = None
        self._mute_hotkey = None
        # Confirmación thread-safe para acciones peligrosas
        self._confirm_event = threading.Event()
        self._confirm_result = False
        self.setWindowTitle("ATLAS")
        self.resize(1100, 740)
        self.setMinimumSize(900, 600)

        self.setStyleSheet(f"""
            QMainWindow {{
                background: {C.BG};
            }}
            QLineEdit {{
                background: {C.PANEL};
                color: {C.TEXT};
                border: 1px solid {C.BORDER};
                border-radius: 8px;
                padding: 11px 14px;
                font-size: 11pt;
                selection-background-color: {C.PRI_DIM};
            }}
            QLineEdit:focus {{
                border: 1px solid {C.PRI_DIM};
            }}
            QPushButton {{
                background: {C.PANEL};
                color: {C.TEXT};
                border: 1px solid {C.BORDER};
                border-radius: 8px;
                padding: 10px 16px;
                font-weight: bold;
                font-size: 10pt;
            }}
            QPushButton:hover {{
                border: 1px solid {C.PRI_DIM};
                color: {C.PRI};
            }}
            QPushButton:checked {{
                background: {C.PANEL_2};
                color: {C.RED};
                border: 1px solid {C.RED};
            }}
            QLabel {{ color: {C.TEXT_DIM}; }}
        """)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(16, 12, 16, 16)
        main_layout.setSpacing(10)

        # --- Top bar -------------------------------------------------------
        top_bar = QFrame()
        top_bar.setFixedHeight(40)
        top_bar.setStyleSheet(
            f"QFrame {{ background: {C.PANEL}; border: 1px solid {C.BORDER}; "
            f"border-radius: 8px; }}"
        )
        top_bar_layout = QHBoxLayout(top_bar)
        top_bar_layout.setContentsMargins(12, 0, 12, 0)
        top_bar_layout.setSpacing(8)

        atlas_label = QLabel("▸ ATLAS")
        atlas_label.setStyleSheet(
            f"color:{C.PRI_DIM}; font-family:Consolas; font-size:9pt; "
            f"font-weight:bold; letter-spacing:4px; background:transparent; border:none;"
        )
        top_bar_layout.addWidget(atlas_label)
        top_bar_layout.addStretch()

        self._api_key_btn = QPushButton("⚙  API KEY")
        self._api_key_btn.setFixedHeight(28)
        self._api_key_btn.setStyleSheet(
            f"QPushButton {{ background:{C.PANEL_2}; color:{C.TEXT_DIM}; "
            f"border:1px solid {C.BORDER}; border-radius:6px; "
            f"padding:2px 14px; font-size:9pt; font-weight:bold; }}"
            f"QPushButton:hover {{ color:{C.ACC}; border-color:{C.ACC}; }}"
        )
        self._api_key_btn.clicked.connect(self._on_api_key)
        top_bar_layout.addWidget(self._api_key_btn)

        self._settings_btn = QPushButton("⌨  AJUSTES")
        self._settings_btn.setFixedHeight(28)
        self._settings_btn.setStyleSheet(
            f"QPushButton {{ background:{C.PANEL_2}; color:{C.TEXT_DIM}; "
            f"border:1px solid {C.BORDER}; border-radius:6px; "
            f"padding:2px 14px; font-size:9pt; font-weight:bold; }}"
            f"QPushButton:hover {{ color:{C.PRI}; border-color:{C.PRI_DIM}; }}"
        )
        self._settings_btn.clicked.connect(self._on_settings)
        top_bar_layout.addWidget(self._settings_btn)

        self._fs_btn = QPushButton("⛶  PANTALLA COMPLETA")
        self._fs_btn.setCheckable(True)
        self._fs_btn.setFixedHeight(28)
        self._fs_btn.setStyleSheet(
            f"QPushButton {{ background:{C.PANEL_2}; color:{C.TEXT_DIM}; "
            f"border:1px solid {C.BORDER}; border-radius:6px; "
            f"padding:2px 14px; font-size:9pt; font-weight:bold; }}"
            f"QPushButton:hover {{ color:{C.PRI}; border-color:{C.PRI_DIM}; }}"
            f"QPushButton:checked {{ color:{C.PRI}; border-color:{C.PRI_DIM}; "
            f"background:{C.PANEL}; }}"
        )
        self._fs_btn.clicked.connect(self._on_fullscreen)
        top_bar_layout.addWidget(self._fs_btn)

        main_layout.addWidget(top_bar)

        # F11 shortcut for fullscreen
        fs_shortcut = QShortcut(QKeySequence("F11"), self)
        fs_shortcut.activated.connect(self._toggle_fullscreen)

        # --- Main content row ----------------------------------------------
        content = QWidget()
        root = QHBoxLayout(content)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(14)

        # --- Left column: orb + status -------------------------------------
        left = QFrame()
        left.setFixedWidth(380)
        left.setStyleSheet(f"""
            QFrame {{
                background: {C.PANEL};
                border: 1px solid {C.BORDER};
                border-radius: 10px;
            }}
        """)
        leftL = QVBoxLayout(left)
        leftL.setContentsMargins(18, 18, 18, 18)
        leftL.setSpacing(10)

        title = QLabel("ATLAS")
        title.setStyleSheet(
            f"color:{C.PRI}; font-size:24pt; font-weight:bold; "
            f"letter-spacing:8px; background:transparent; border:none;"
        )
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        leftL.addWidget(title)

        subtitle = QLabel("ASISTENTE PERSONAL · v0.1")
        subtitle.setStyleSheet(
            f"color:{C.TEXT_LOW}; font-size:8pt; letter-spacing:3px; "
            f"background:transparent; border:none;"
        )
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        leftL.addWidget(subtitle)

        leftL.addSpacing(8)

        self.orb = Orb()
        self.orb.setStyleSheet("background:transparent; border:none;")
        leftL.addWidget(self.orb, 1, Qt.AlignmentFlag.AlignCenter)

        self.status_label = QLabel("● online")
        self.status_label.setStyleSheet(
            f"color:{C.GREEN}; font-family:Consolas; font-size:9pt; "
            f"background:transparent; border:none;"
        )
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        leftL.addWidget(self.status_label)

        leftL.addSpacing(6)

        drop_title = QLabel("ARCHIVO")
        drop_title.setStyleSheet(
            f"color:{C.TEXT_DIM}; font-size:8pt; letter-spacing:3px; "
            f"font-weight:bold; background:transparent; border:none;"
        )
        leftL.addWidget(drop_title)

        self.drop_zone = FileDropZone(on_file=self._on_file_uploaded)
        leftL.addWidget(self.drop_zone)

        root.addWidget(left)

        # --- Right column: chat + input ------------------------------------
        right = QFrame()
        right.setStyleSheet(f"""
            QFrame {{
                background: {C.PANEL};
                border: 1px solid {C.BORDER};
                border-radius: 10px;
            }}
        """)
        rightL = QVBoxLayout(right)
        rightL.setContentsMargins(16, 14, 16, 14)
        rightL.setSpacing(10)

        chat_top = QHBoxLayout()
        chat_title = QLabel("CONVERSACIÓN")
        chat_title.setStyleSheet(
            f"color:{C.TEXT_DIM}; font-size:9pt; letter-spacing:3px; "
            f"font-weight:bold; background:transparent; border:none;"
        )
        chat_top.addWidget(chat_title)
        chat_top.addStretch()

        self.mute_btn = QPushButton("🎙  MIC  ON")
        self.mute_btn.setCheckable(True)
        self.mute_btn.clicked.connect(self._on_mute)
        self.mute_btn.setFixedWidth(120)
        chat_top.addWidget(self.mute_btn)

        rightL.addLayout(chat_top)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"color:{C.BORDER}; background:{C.BORDER};")
        sep.setFixedHeight(1)
        rightL.addWidget(sep)

        self.log = ChatLog()
        rightL.addWidget(self.log, 1)

        input_bar = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setPlaceholderText("Escribe un comando o di 'Atlas'…")
        self.input.returnPressed.connect(self._on_send)
        input_bar.addWidget(self.input, 1)

        send = QPushButton("▶")
        send.setFixedWidth(60)
        send.setStyleSheet(f"""
            QPushButton {{
                background: {C.PRI_DIM};
                color: {C.BG};
                border: none;
                border-radius: 8px;
                font-size: 14pt;
                font-weight: bold;
            }}
            QPushButton:hover {{ background: {C.PRI}; }}
        """)
        send.clicked.connect(self._on_send)
        input_bar.addWidget(send)
        rightL.addLayout(input_bar)

        root.addWidget(right, 1)
        main_layout.addWidget(content, 1)

        # Wire signals
        self.log_signal.connect(self._append_log)
        self.state_signal.connect(self.orb.set_state)
        self.state_signal.connect(self._update_status)
        self.confirm_signal.connect(self._show_confirm_dialog)

        self.agent = agent_factory(
            on_state=lambda s: self.state_signal.emit(s),
            on_log=lambda role, text: self.log_signal.emit(role, text),
            on_confirm=self.confirm,
        )

        self.log.append_message("system", "ATLAS conectado. Di 'Atlas' o escribe un comando.")

    # -------------------------------------------------------------------------

    def _update_status(self, state: str):
        colors = {
            "LISTEN":    C.GREEN,
            "LISTENING": C.GREEN,
            "THINKING":  C.ACC,
            "SPEAKING":  C.PRI,
            "IDLE":      C.PRI,
            "ERROR":     C.RED,
        }
        c = colors.get(state, C.PRI)
        label = {
            "LISTEN":    "● escuchando",
            "LISTENING": "● escuchando",
            "THINKING":  "● procesando",
            "SPEAKING":  "● hablando",
            "IDLE":      "● online",
            "ERROR":     "● error",
        }.get(state, "● online")
        self.status_label.setStyleSheet(
            f"color:{c}; font-family:Consolas; font-size:9pt; "
            f"background:transparent; border:none;"
        )
        self.status_label.setText(label)

    def _on_file_uploaded(self, path: str):
        self.current_file = path
        self.log.append_message("system", f"Archivo cargado: {Path(path).name}")

    # --- Log filtrado ------------------------------------------------------

    def _append_log(self, role: str, text: str):
        # Las "consultas" (tool calls) solo se muestran si está activado
        if role == "tool" and not self.show_tool_calls:
            return
        self.log.append_message(role, text)

    # --- Atajos de teclado globales ----------------------------------------

    def _setup_hotkeys(self):
        """Crea los atajos globales a partir de la config. Llamar tras construir."""
        from core.config import settings
        from ui.hotkey import GlobalHotkey
        try:
            if settings.HOTKEY_FOCUS:
                self._focus_hotkey = GlobalHotkey(settings.HOTKEY_FOCUS)
                self._focus_hotkey.triggered.connect(self._bring_to_front)
                self._focus_hotkey.start()
            if settings.HOTKEY_MUTE:
                self._mute_hotkey = GlobalHotkey(settings.HOTKEY_MUTE)
                self._mute_hotkey.triggered.connect(self._toggle_mute_hotkey)
                self._mute_hotkey.start()
        except Exception as e:
            print(f"[ui] hotkeys disabled: {e}")

    def _bring_to_front(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()
        try:
            self.input.setFocus()
        except Exception:
            pass

    def _toggle_mute_hotkey(self):
        # Simular click en el botón de mute (thread-safe vía señal de Qt)
        self.mute_btn.click()

    def _rebind_hotkeys(self, focus_combo: str, mute_combo: str):
        from ui.hotkey import GlobalHotkey
        # Focus
        if self._focus_hotkey:
            self._focus_hotkey.rebind(focus_combo)
        elif focus_combo:
            self._focus_hotkey = GlobalHotkey(focus_combo)
            self._focus_hotkey.triggered.connect(self._bring_to_front)
            self._focus_hotkey.start()
        # Mute
        if self._mute_hotkey:
            self._mute_hotkey.rebind(mute_combo)
        elif mute_combo:
            self._mute_hotkey = GlobalHotkey(mute_combo)
            self._mute_hotkey.triggered.connect(self._toggle_mute_hotkey)
            self._mute_hotkey.start()

    # --- Diálogo de ajustes ------------------------------------------------

    def _on_settings(self):
        import os
        from core.config import settings, BASE_DIR
        dlg = SettingsDialog(
            focus_hotkey=settings.HOTKEY_FOCUS,
            mute_hotkey=settings.HOTKEY_MUTE,
            show_tool_calls=settings.SHOW_TOOL_CALLS,
            parent=self,
        )
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return

        focus_hk = dlg.get_focus_hotkey()
        mute_hk = dlg.get_mute_hotkey()
        show_tools = dlg.get_show_tool_calls()

        # Persistir
        self._write_env_value(BASE_DIR, "HOTKEY_FOCUS", focus_hk)
        self._write_env_value(BASE_DIR, "HOTKEY_MUTE", mute_hk)
        self._write_env_value(BASE_DIR, "SHOW_TOOL_CALLS",
                              "true" if show_tools else "false")

        # Aplicar en caliente
        settings.HOTKEY_FOCUS = focus_hk
        settings.HOTKEY_MUTE = mute_hk
        settings.SHOW_TOOL_CALLS = show_tools
        self.show_tool_calls = show_tools
        self._rebind_hotkeys(focus_hk, mute_hk)

        self.log.append_message("system", "Ajustes guardados.")

    # --- Confirmación de acciones peligrosas (thread-safe) -------------------

    def confirm(self, description: str) -> bool:
        """Llamado desde el hilo del agente. Bloquea hasta que el usuario responde."""
        self._confirm_event.clear()
        self._confirm_result = False
        self.confirm_signal.emit(description)
        # Esperar (máx 60s) a que el usuario responda en el hilo de la UI
        self._confirm_event.wait(timeout=60)
        return self._confirm_result

    def _show_confirm_dialog(self, description: str):
        from PyQt6.QtWidgets import QMessageBox
        box = QMessageBox(self)
        box.setWindowTitle("Confirmar acción")
        box.setIcon(QMessageBox.Icon.Warning)
        box.setText("Atlas quiere ejecutar una acción potencialmente peligrosa:")
        box.setInformativeText(description)
        box.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        box.setDefaultButton(QMessageBox.StandardButton.No)
        result = box.exec()
        self._confirm_result = (result == QMessageBox.StandardButton.Yes)
        self._confirm_event.set()

    def _on_send(self):
        text = self.input.text().strip()
        if not text:
            return
        self.input.clear()
        self.handle_command(text)

    def handle_command(self, text: str):
        # Si hay un archivo cargado, añadir su ruta al mensaje para que el agente
        # pueda usar la tool file_processor.
        cf = getattr(self, "current_file", None)
        if cf:
            text = f"{text}\n[archivo adjunto: {cf}]"
        threading.Thread(target=self.agent.chat, args=(text,), daemon=True).start()

    def _on_mute(self, checked: bool):
        if self.listener:
            self.listener.set_muted(checked)
        self.mute_btn.setText("🔇  MIC OFF" if checked else "🎙  MIC  ON")

    def _on_api_key(self):
        import os
        from core.config import settings, BASE_DIR
        dlg = ApiKeyDialog(
            current_key=settings.GEMINI_API_KEY,
            current_provider=settings.LLM_PROVIDER,
            current_model=settings.GEMINI_MODEL,
            parent=self,
        )
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return

        new_key = dlg.get_key()
        new_provider = dlg.get_provider()
        new_model = dlg.get_model()

        # Ollama no necesita key; el resto sí
        if new_provider != "ollama" and not new_key:
            self.log.append_message("system", "Falta la API key.")
            return

        # Persistir en .env
        self._write_env_value(BASE_DIR, "GEMINI_API_KEY", new_key)
        self._write_env_value(BASE_DIR, "LLM_PROVIDER", new_provider)
        self._write_env_value(BASE_DIR, "GEMINI_MODEL", new_model)

        # Actualizar settings + entorno en caliente
        settings.GEMINI_API_KEY = new_key
        settings.LLM_PROVIDER = new_provider
        settings.GEMINI_MODEL = new_model
        os.environ["GEMINI_API_KEY"] = new_key
        os.environ["LLM_PROVIDER"] = new_provider
        os.environ["GEMINI_MODEL"] = new_model

        prov_label = dict(_PROVIDERS).get(new_provider, new_provider)
        self.log.append_message(
            "system", f"Reconectando con {prov_label}…"
        )
        try:
            self.agent = self._agent_factory(
                on_state=lambda s: self.state_signal.emit(s),
                on_log=lambda role, text: self.log_signal.emit(role, text),
                on_confirm=self.confirm,
            )
            self.log.append_message(
                "system", f"Conectado: {prov_label} · modelo {self.agent.model}"
            )
        except Exception as e:
            self.log.append_message("system", f"Error al conectar: {e}")

    @staticmethod
    def _write_env_value(base_dir: Path, key: str, value: str):
        """Escribe o actualiza una variable en .env."""
        env_path = base_dir / ".env"
        lines = []
        if env_path.exists():
            lines = env_path.read_text(encoding="utf-8").splitlines()
        updated = False
        for i, line in enumerate(lines):
            stripped = line.lstrip()
            if stripped.startswith(f"{key}=") and not stripped.startswith("#"):
                lines[i] = f"{key}={value}"
                updated = True
                break
        if not updated:
            lines.append(f"{key}={value}")
        env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def _on_fullscreen(self, checked: bool):
        if checked:
            self.showFullScreen()
            self._fs_btn.setText("⛶  VENTANA")
        else:
            self.showNormal()
            self._fs_btn.setText("⛶  PANTALLA COMPLETA")

    def _toggle_fullscreen(self):
        self._fs_btn.setChecked(not self._fs_btn.isChecked())
        self._on_fullscreen(self._fs_btn.isChecked())


def run(agent_factory, listener_factory=None):
    import sys
    app = QApplication(sys.argv)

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

    win.show()
    sys.exit(app.exec())
