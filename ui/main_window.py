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
    QDialogButtonBox,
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

class ApiKeyDialog(QDialog):
    def __init__(self, current_key: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Cambiar API Key")
        self.setModal(True)
        self.setFixedWidth(480)
        self.setStyleSheet(f"""
            QDialog {{
                background: {C.PANEL};
                border: 1px solid {C.BORDER_B};
                border-radius: 10px;
            }}
            QLabel {{
                color: {C.TEXT_DIM};
                font-size: 9pt;
                background: transparent;
            }}
            QLineEdit {{
                background: {C.BG};
                color: {C.TEXT};
                border: 1px solid {C.BORDER};
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 10pt;
                font-family: Consolas;
            }}
            QLineEdit:focus {{ border: 1px solid {C.PRI_DIM}; }}
            QPushButton {{
                background: {C.PANEL_2};
                color: {C.TEXT};
                border: 1px solid {C.BORDER};
                border-radius: 6px;
                padding: 8px 18px;
                font-weight: bold;
            }}
            QPushButton:hover {{ border: 1px solid {C.PRI_DIM}; color: {C.PRI}; }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        title = QLabel("GEMINI API KEY")
        title.setStyleSheet(
            f"color:{C.PRI}; font-size:11pt; font-weight:bold; "
            f"letter-spacing:3px; background:transparent;"
        )
        layout.addWidget(title)

        hint = QLabel("Obtén tu clave gratuita en aistudio.google.com/apikey")
        hint.setStyleSheet(f"color:{C.TEXT_LOW}; font-size:8pt; background:transparent;")
        layout.addWidget(hint)

        self.key_input = QLineEdit()
        self.key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.key_input.setPlaceholderText("AIza…")
        if current_key:
            self.key_input.setText(current_key)
        layout.addWidget(self.key_input)

        # Show/hide toggle
        show_row = QHBoxLayout()
        show_row.addStretch()
        self._show_btn = QPushButton("Mostrar")
        self._show_btn.setCheckable(True)
        self._show_btn.setFixedWidth(90)
        self._show_btn.setStyleSheet(
            f"QPushButton {{ background:transparent; color:{C.TEXT_LOW}; "
            f"border:none; font-size:8pt; padding:2px 6px; }}"
            f"QPushButton:hover {{ color:{C.PRI}; }}"
        )
        self._show_btn.toggled.connect(self._toggle_visibility)
        show_row.addWidget(self._show_btn)
        layout.addLayout(show_row)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Guardar")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _toggle_visibility(self, visible: bool):
        self.key_input.setEchoMode(
            QLineEdit.EchoMode.Normal if visible else QLineEdit.EchoMode.Password
        )
        self._show_btn.setText("Ocultar" if visible else "Mostrar")

    def get_key(self) -> str:
        return self.key_input.text().strip()


# --- Main window -------------------------------------------------------------

class MainWindow(QMainWindow):
    log_signal = pyqtSignal(str, str)
    state_signal = pyqtSignal(str)

    def __init__(self, agent_factory, listener=None):
        super().__init__()
        self.listener = listener
        self._agent_factory = agent_factory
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
        self.log_signal.connect(self.log.append_message)
        self.state_signal.connect(self.orb.set_state)
        self.state_signal.connect(self._update_status)

        self.agent = agent_factory(
            on_state=lambda s: self.state_signal.emit(s),
            on_log=lambda role, text: self.log_signal.emit(role, text),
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

    def _on_send(self):
        text = self.input.text().strip()
        if not text:
            return
        self.input.clear()
        self.handle_command(text)

    def handle_command(self, text: str):
        threading.Thread(target=self.agent.chat, args=(text,), daemon=True).start()

    def _on_mute(self, checked: bool):
        if self.listener:
            self.listener.set_muted(checked)
        self.mute_btn.setText("🔇  MIC OFF" if checked else "🎙  MIC  ON")

    def _on_api_key(self):
        from core.config import settings, BASE_DIR
        dlg = ApiKeyDialog(current_key=settings.GEMINI_API_KEY, parent=self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        new_key = dlg.get_key()
        if not new_key:
            return
        self._write_env_key(BASE_DIR, new_key)
        settings.GEMINI_API_KEY = new_key
        self.log.append_message("system", "API Key actualizada. Reconectando agente…")
        self.agent = self._agent_factory(
            on_state=lambda s: self.state_signal.emit(s),
            on_log=lambda role, text: self.log_signal.emit(role, text),
        )
        self.log.append_message("system", "Agente reconectado con la nueva clave.")

    @staticmethod
    def _write_env_key(base_dir: Path, new_key: str):
        env_path = base_dir / ".env"
        if env_path.exists():
            lines = env_path.read_text(encoding="utf-8").splitlines()
            updated = False
            for i, line in enumerate(lines):
                if line.startswith("GEMINI_API_KEY"):
                    lines[i] = f"GEMINI_API_KEY={new_key}"
                    updated = True
                    break
            if not updated:
                lines.append(f"GEMINI_API_KEY={new_key}")
            env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        else:
            env_path.write_text(f"GEMINI_API_KEY={new_key}\n", encoding="utf-8")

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
