"""
SecurePrint — Main Window (PyQt6)
Professional redesign with multi-finger enrollment.
"""

from __future__ import annotations

import sys

from PyQt6.QtCore import (
    QEasingCurve,
    QPropertyAnimation,
    QSize,
    Qt,
    QThread,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontDatabase,
    QIcon,
    QLinearGradient,
    QPainter,
    QPalette,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFileDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from encryption import TemplateEncryption
from matcher import FingerprintMatcher
from minutiae import extract_minutiae, filter_minutiae_by_distance
from preprocessor import run as preprocess
from storage_manager import StorageManager
from template_generator import create_template

# ── Shared instances ──────────────────────────────────────────────────────────
_storage = StorageManager()
_enc = TemplateEncryption()
_matcher = FingerprintMatcher(storage=_storage, enc=_enc)


# ── Design tokens ─────────────────────────────────────────────────────────────
_BG = "#050A0F"
_BG2 = "#080E14"
_SURFACE = "#0D1520"
_SURFACE2 = "#111C2A"
_BORDER = "#1A2A3A"
_BORDER2 = "#1F3348"
_ACCENT = "#00D4FF"
_ACCENT2 = "#0099CC"
_ACCENT_DIM = "#003344"
_SUCCESS = "#00FF88"
_DANGER = "#FF4455"
_TEXT = "#E8F4FF"
_TEXT2 = "#7A9AB5"
_TEXT3 = "#3A5A75"

FINGER_OPTIONS = [
    ("LEFT", "index", "L. Index"),
    ("LEFT", "thumb", "L. Thumb"),
    ("RIGHT", "index", "R. Index"),
    ("RIGHT", "thumb", "R. Thumb"),
]


def _shadow(
    radius: int = 30, color: str = "#00D4FF", alpha: int = 40
) -> QGraphicsDropShadowEffect:
    """Create a glow/shadow effect."""
    eff = QGraphicsDropShadowEffect()
    eff.setBlurRadius(radius)
    c = QColor(color)
    c.setAlpha(alpha)
    eff.setColor(c)
    eff.setOffset(0, 0)
    return eff


def _apply_palette(app: QApplication) -> None:
    """Apply dark palette."""
    app.setStyle("Fusion")
    pal = QPalette()
    pal.setColor(QPalette.ColorRole.Window, QColor(_BG))
    pal.setColor(QPalette.ColorRole.WindowText, QColor(_TEXT))
    pal.setColor(QPalette.ColorRole.Base, QColor(_SURFACE))
    pal.setColor(QPalette.ColorRole.AlternateBase, QColor(_BG2))
    pal.setColor(QPalette.ColorRole.Text, QColor(_TEXT))
    pal.setColor(QPalette.ColorRole.Button, QColor(_SURFACE))
    pal.setColor(QPalette.ColorRole.ButtonText, QColor(_TEXT))
    pal.setColor(QPalette.ColorRole.Highlight, QColor(_ACCENT))
    pal.setColor(QPalette.ColorRole.HighlightedText, QColor(_BG))
    app.setPalette(pal)


# ── Reusable widgets ──────────────────────────────────────────────────────────


class GlowLabel(QLabel):
    """Label with optional top accent bar."""

    pass


def _divider() -> QFrame:
    f = QFrame()
    f.setFrameShape(QFrame.Shape.HLine)
    f.setStyleSheet(f"border: none; background: {_BORDER}; max-height: 1px;")
    return f


def _primary_btn(text: str) -> QPushButton:
    b = QPushButton(text)
    b.setFixedHeight(48)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setStyleSheet(f"""
        QPushButton {{
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 {_ACCENT2}, stop:1 {_ACCENT});
            color: {_BG};
            border: none;
            border-radius: 8px;
            font-size: 14px;
            font-weight: 700;
            letter-spacing: 1px;
        }}
        QPushButton:hover {{
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 {_ACCENT}, stop:1 #33DDFF);
        }}
        QPushButton:disabled {{
            background: {_SURFACE2};
            color: {_TEXT3};
        }}
    """)
    b.setGraphicsEffect(_shadow(20, _ACCENT, 60))
    return b


def _ghost_btn(text: str) -> QPushButton:
    b = QPushButton(text)
    b.setFixedHeight(44)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setStyleSheet(f"""
        QPushButton {{
            background: transparent;
            color: {_TEXT2};
            border: 1px solid {_BORDER2};
            border-radius: 8px;
            font-size: 13px;
            font-weight: 500;
        }}
        QPushButton:hover {{
            background: {_SURFACE2};
            color: {_TEXT};
            border-color: {_ACCENT_DIM};
        }}
        QPushButton:disabled {{
            color: {_TEXT3};
            border-color: {_BORDER};
        }}
    """)
    return b


def _input_field(placeholder: str) -> QLineEdit:
    e = QLineEdit()
    e.setPlaceholderText(placeholder)
    e.setFixedHeight(46)
    e.setStyleSheet(f"""
        QLineEdit {{
            background: {_SURFACE2};
            color: {_TEXT};
            border: 1px solid {_BORDER2};
            border-radius: 8px;
            padding: 0 16px;
            font-size: 14px;
        }}
        QLineEdit:focus {{
            border: 1px solid {_ACCENT};
            background: {_SURFACE};
        }}
        QLineEdit::placeholder {{
            color: {_TEXT3};
        }}
    """)
    return e


def _lbl(
    text: str,
    size: int = 13,
    color: str = _TEXT,
    bold: bool = False,
    spacing: str = "0",
) -> QLabel:
    lbl = QLabel(text)
    w = "700" if bold else "400"
    lbl.setStyleSheet(
        f"color:{color}; font-size:{size}px; font-weight:{w}; letter-spacing:{spacing}px;"
        f" background:transparent; border:none;"
    )
    return lbl


class _ImageDropZone(QLabel):
    """Clickable fingerprint image drop zone."""

    clicked = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self.setFixedHeight(140)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._reset()

    def _reset(self) -> None:
        self.setText("Click to select fingerprint image")
        self.setStyleSheet(f"""
            QLabel {{
                background: {_SURFACE2};
                color: {_TEXT3};
                border: 1px dashed {_BORDER2};
                border-radius: 10px;
                font-size: 12px;
            }}
            QLabel:hover {{
                border-color: {_ACCENT};
                color: {_TEXT2};
                background: {_SURFACE};
            }}
        """)

    def set_image(self, path: str) -> None:
        px = QPixmap(path).scaled(
            self.width() - 8,
            self.height() - 8,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.setPixmap(px)
        self.setStyleSheet(f"""
            QLabel {{
                background: {_SURFACE2};
                border: 1px solid {_ACCENT};
                border-radius: 10px;
            }}
        """)

    def clear_image(self) -> None:
        self.setPixmap(QPixmap())
        self._reset()

    def mousePressEvent(self, _) -> None:
        self.clicked.emit()


class _FingerSelector(QWidget):
    """4-button finger selector: L.Index / L.Thumb / R.Index / R.Thumb."""

    def __init__(self) -> None:
        super().__init__()
        self._selected: tuple | None = None
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        self._btns: list[QPushButton] = []
        for hand, finger, label in FINGER_OPTIONS:
            b = QPushButton(label)
            b.setFixedHeight(38)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setCheckable(True)
            b.setProperty("hand", hand)
            b.setProperty("finger", finger)
            b.setStyleSheet(self._style(False))
            b.toggled.connect(lambda checked, btn=b: self._on_toggle(btn, checked))
            lay.addWidget(b)
            self._btns.append(b)

    def _style(self, active: bool) -> str:
        if active:
            return f"""
                QPushButton {{
                    background: {_ACCENT_DIM};
                    color: {_ACCENT};
                    border: 1px solid {_ACCENT};
                    border-radius: 6px;
                    font-size: 12px;
                    font-weight: 600;
                }}
            """
        return f"""
            QPushButton {{
                background: {_SURFACE2};
                color: {_TEXT2};
                border: 1px solid {_BORDER};
                border-radius: 6px;
                font-size: 12px;
            }}
            QPushButton:hover {{
                border-color: {_ACCENT2};
                color: {_TEXT};
            }}
        """

    def _on_toggle(self, btn: QPushButton, checked: bool) -> None:
        if checked:
            for b in self._btns:
                if b is not btn:
                    b.setChecked(False)
                    b.setStyleSheet(self._style(False))
            btn.setStyleSheet(self._style(True))
            self._selected = (btn.property("hand"), btn.property("finger"))
        else:
            btn.setStyleSheet(self._style(False))
            self._selected = None

    def selected(self) -> tuple | None:
        """Return (hand, finger) or None."""
        return self._selected

    def reset(self) -> None:
        for b in self._btns:
            b.setChecked(False)
            b.setStyleSheet(self._style(False))
        self._selected = None


# ── Pipeline worker ───────────────────────────────────────────────────────────


class _PipelineWorker(QThread):
    """Run preprocessing → minutiae → template off the main thread."""

    done = pyqtSignal(object)
    error = pyqtSignal(str)

    def __init__(self, image_path: str) -> None:
        super().__init__()
        self.image_path = image_path

    def run(self) -> None:
        try:
            skeleton = preprocess(self.image_path)
            minutiae = extract_minutiae(skeleton)
            minutiae = filter_minutiae_by_distance(minutiae)
            if len(minutiae) < 3:
                self.error.emit("Too few minutiae — use a clearer image.")
                return
            self.done.emit(create_template(minutiae))
        except Exception as exc:
            self.error.emit(str(exc))


# ── Sidebar ───────────────────────────────────────────────────────────────────


class _Sidebar(QWidget):
    """Left decorative panel with branding."""

    def __init__(self) -> None:
        super().__init__()
        self.setFixedWidth(260)
        self.setStyleSheet(
            f"background: {_SURFACE}; border-right: 1px solid {_BORDER};"
        )

        lay = QVBoxLayout(self)
        lay.setContentsMargins(32, 48, 32, 48)
        lay.setSpacing(0)

        # Logo area
        logo = _lbl("🔐", 48)
        logo.setAlignment(Qt.AlignmentFlag.AlignLeft)
        lay.addWidget(logo)

        lay.addSpacing(16)

        brand = _lbl("Secure\nPrint", 28, _TEXT, bold=True, spacing="−1")
        brand.setWordWrap(True)
        lay.addWidget(brand)

        lay.addSpacing(8)
        lay.addWidget(_lbl("Biometric Authentication\nSystem", 12, _TEXT2))

        lay.addSpacing(32)
        lay.addWidget(_divider())
        lay.addSpacing(32)

        # Feature list
        for icon, text in [
            ("⬡", "AES-256 Encryption"),
            ("◈", "Zero Image Storage"),
            ("◇", "Multi-Finger Support"),
            ("◉", "Cancelable Biometrics"),
        ]:
            row = QHBoxLayout()
            row.setSpacing(12)
            row.addWidget(_lbl(icon, 14, _ACCENT))
            row.addWidget(_lbl(text, 12, _TEXT2))
            row.addStretch()
            lay.addLayout(row)
            lay.addSpacing(16)

        lay.addStretch()
        lay.addWidget(_lbl("v1.0 — SecurePrint", 10, _TEXT3))


# ── Login page ────────────────────────────────────────────────────────────────


class LoginPage(QWidget):
    """Authenticate an existing user via fingerprint image."""

    go_register = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._image_path: str | None = None
        self._worker: _PipelineWorker | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(_Sidebar())

        # Right panel
        right = QWidget()
        right.setStyleSheet(f"background: {_BG};")
        rlay = QVBoxLayout(right)
        rlay.setContentsMargins(64, 0, 64, 0)
        rlay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Card
        card = QFrame()
        card.setFixedWidth(440)
        card.setStyleSheet(f"""
            QFrame {{
                background: {_SURFACE};
                border: 1px solid {_BORDER};
                border-radius: 16px;
            }}
        """)
        card.setGraphicsEffect(_shadow(40, _ACCENT, 25))
        clay = QVBoxLayout(card)
        clay.setContentsMargins(40, 40, 40, 40)
        clay.setSpacing(20)

        # Header
        header = QHBoxLayout()
        header.addWidget(_lbl("Sign In", 22, _TEXT, bold=True))
        header.addStretch()
        dot = QLabel()
        dot.setFixedSize(8, 8)
        dot.setStyleSheet(f"background:{_ACCENT}; border-radius:4px;")
        header.addWidget(dot)
        clay.addLayout(header)

        clay.addWidget(
            _lbl("Select your finger and submit a fingerprint image", 12, _TEXT2)
        )
        clay.addWidget(_divider())

        # Finger selector
        clay.addWidget(_lbl("FINGER", 10, _TEXT3, spacing="2"))
        self._finger_sel = _FingerSelector()
        clay.addWidget(self._finger_sel)

        # Drop zone
        clay.addWidget(_lbl("FINGERPRINT IMAGE", 10, _TEXT3, spacing="2"))
        self._drop = _ImageDropZone()
        self._drop.clicked.connect(self._pick_image)
        clay.addWidget(self._drop)

        # Buttons
        self._auth_btn = _primary_btn("AUTHENTICATE")
        self._auth_btn.clicked.connect(self._authenticate)
        clay.addWidget(self._auth_btn)

        # Status
        self._status = _lbl("", 12, _TEXT2)
        self._status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._status.setWordWrap(True)
        clay.addWidget(self._status)

        clay.addWidget(_divider())

        # Footer
        foot = QHBoxLayout()
        foot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        foot.addWidget(_lbl("Don't have an account?", 12, _TEXT3))
        lnk = QPushButton("Create one →")
        lnk.setFlat(True)
        lnk.setCursor(Qt.CursorShape.PointingHandCursor)
        lnk.setStyleSheet(
            f"color:{_ACCENT}; font-size:12px; font-weight:600;"
            f" border:none; background:transparent;"
        )
        lnk.clicked.connect(self.go_register)
        foot.addWidget(lnk)
        clay.addLayout(foot)

        rlay.addWidget(card, alignment=Qt.AlignmentFlag.AlignCenter)
        root.addWidget(right)

    def _pick_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Fingerprint Image",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)",
        )
        if not path:
            return
        self._image_path = path
        self._drop.set_image(path)
        self._status.setText("")

    def _authenticate(self) -> None:
        if not self._image_path:
            self._set_status("Please select a fingerprint image.", error=True)
            return
        self._set_busy(True, "Analyzing fingerprint…")
        self._worker = _PipelineWorker(self._image_path)
        self._worker.done.connect(self._on_template)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _on_template(self, template) -> None:
        result = _matcher.identify(template)
        self._set_busy(False)
        if result.granted:
            self._set_status(f"✓ {result.message}", error=False)
            QMessageBox.information(self, "Access Granted", result.message)
        else:
            self._set_status(f"✗ {result.message}", error=True)

    def _on_error(self, msg: str) -> None:
        self._set_busy(False)
        self._set_status(f"Error: {msg}", error=True)

    def _set_busy(self, busy: bool, msg: str = "") -> None:
        self._auth_btn.setEnabled(not busy)
        self._auth_btn.setText("Processing…" if busy else "AUTHENTICATE")
        self._set_status(msg)

    def _set_status(self, msg: str, error: bool = False) -> None:
        color = _DANGER if error else (_SUCCESS if msg.startswith("✓") else _TEXT2)
        self._status.setStyleSheet(
            f"color:{color}; font-size:12px; background:transparent; border:none;"
        )
        self._status.setText(msg)


# ── Register page ─────────────────────────────────────────────────────────────


class RegisterPage(QWidget):
    """Enroll a new user — collect up to 4 finger images."""

    go_login = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._workers: dict[str, _PipelineWorker] = {}
        self._images: dict[str, str] = {}  # key → path
        self._templates: dict[str, object] = {}  # key → template
        self._build_ui()

    def _build_ui(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(_Sidebar())

        right = QWidget()
        right.setStyleSheet(f"background: {_BG};")
        rlay = QVBoxLayout(right)
        rlay.setContentsMargins(64, 32, 64, 32)
        rlay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Scroll area for the card
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        container = QWidget()
        container.setStyleSheet("background: transparent;")
        clay = QVBoxLayout(container)
        clay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        clay.setContentsMargins(0, 0, 0, 0)

        card = QFrame()
        card.setFixedWidth(500)
        card.setStyleSheet(f"""
            QFrame {{
                background: {_SURFACE};
                border: 1px solid {_BORDER};
                border-radius: 16px;
            }}
        """)
        card.setGraphicsEffect(_shadow(40, _ACCENT, 25))
        clay2 = QVBoxLayout(card)
        clay2.setContentsMargins(40, 40, 40, 40)
        clay2.setSpacing(20)

        # Header
        header = QHBoxLayout()
        header.addWidget(_lbl("Create Account", 22, _TEXT, bold=True))
        header.addStretch()
        clay2.addLayout(header)
        clay2.addWidget(
            _lbl(
                "Enter your User ID and enroll at least one finger.\n"
                "Enroll multiple fingers for easier access.",
                12,
                _TEXT2,
            )
        )
        clay2.addWidget(_divider())

        # User ID
        clay2.addWidget(_lbl("USER ID", 10, _TEXT3, spacing="2"))
        self._uid = _input_field("e.g. john_doe")
        clay2.addWidget(self._uid)

        # 4 finger panels in a 2×2 grid
        clay2.addWidget(
            _lbl("FINGERPRINTS  —  enroll at least one", 10, _TEXT3, spacing="2")
        )
        grid = QGridLayout()
        grid.setSpacing(12)

        self._panels: dict[str, _FingerPanel] = {}
        for i, (hand, finger, label) in enumerate(FINGER_OPTIONS):
            key = f"{hand}_{finger}"
            panel = _FingerPanel(label, key)
            panel.image_selected.connect(self._on_image_selected)
            self._panels[key] = panel
            grid.addWidget(panel, i // 2, i % 2)

        clay2.addLayout(grid)

        # Status
        self._status = _lbl("", 12, _TEXT2)
        self._status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._status.setWordWrap(True)
        clay2.addWidget(self._status)

        # Progress label
        self._progress = _lbl("0 / 4 fingers enrolled", 11, _TEXT3)
        self._progress.setAlignment(Qt.AlignmentFlag.AlignCenter)
        clay2.addWidget(self._progress)

        # Enroll button
        self._enroll_btn = _primary_btn("CREATE ACCOUNT")
        self._enroll_btn.clicked.connect(self._enroll)
        clay2.addWidget(self._enroll_btn)

        clay2.addWidget(_divider())

        foot = QHBoxLayout()
        foot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        foot.addWidget(_lbl("Already have an account?", 12, _TEXT3))
        lnk = QPushButton("Sign in →")
        lnk.setFlat(True)
        lnk.setCursor(Qt.CursorShape.PointingHandCursor)
        lnk.setStyleSheet(
            f"color:{_ACCENT}; font-size:12px; font-weight:600;"
            f" border:none; background:transparent;"
        )
        lnk.clicked.connect(self.go_login)
        foot.addWidget(lnk)
        clay2.addLayout(foot)

        clay.addWidget(card, alignment=Qt.AlignmentFlag.AlignCenter)
        scroll.setWidget(container)
        rlay.addWidget(scroll)
        root.addWidget(right)

    def _on_image_selected(self, key: str, path: str) -> None:
        self._images[key] = path
        self._templates.pop(key, None)
        self._panels[key].set_state("processing")
        w = _PipelineWorker(path)
        w.done.connect(lambda t, k=key: self._on_template(k, t))
        w.error.connect(lambda e, k=key: self._on_pipeline_error(k, e))
        self._workers[key] = w
        w.start()

    def _on_template(self, key: str, template) -> None:
        self._templates[key] = template
        self._panels[key].set_state("done")
        self._progress.setText(f"{len(self._templates)} / 4 fingers processed")

    def _on_pipeline_error(self, key: str, msg: str) -> None:
        self._panels[key].set_state("error")
        self._images.pop(key, None)

    def _enroll(self) -> None:
        user_id = self._uid.text().strip()
        if not user_id:
            self._set_status("Please enter a User ID.", error=True)
            return
        if not self._templates:
            self._set_status("Please enroll at least one finger.", error=True)
            return
        if _matcher.is_enrolled(user_id):
            self._set_status(f"User '{user_id}' already exists.", error=True)
            return

        # Use the first available template to enroll
        key, template = next(iter(self._templates.items()))
        try:
            _matcher.enroll(user_id, template)
            self._set_status(f"✓ Account created for '{user_id}'.", error=False)
            QMessageBox.information(
                self,
                "Enrolled",
                f"Account created for '{user_id}'.\n"
                f"{len(self._templates)} finger(s) processed.\nYou can now sign in.",
            )
            self._reset()
            self.go_login.emit()
        except ValueError as exc:
            self._set_status(str(exc), error=True)

    def _reset(self) -> None:
        self._uid.clear()
        self._images.clear()
        self._templates.clear()
        for p in self._panels.values():
            p.set_state("idle")
        self._progress.setText("0 / 4 fingers enrolled")

    def _set_status(self, msg: str, error: bool = False) -> None:
        color = _DANGER if error else _SUCCESS
        self._status.setStyleSheet(
            f"color:{color}; font-size:12px; background:transparent; border:none;"
        )
        self._status.setText(msg)


class _FingerPanel(QFrame):
    """Single finger enrollment card inside the register grid."""

    image_selected = pyqtSignal(str, str)  # key, path

    def __init__(self, label: str, key: str) -> None:
        super().__init__()
        self._key = key
        self._state = "idle"
        self.setFixedHeight(150)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._build_ui(label)
        self.set_state("idle")

    def _build_ui(self, label: str) -> None:
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(6)

        top = QHBoxLayout()
        self._lbl_name = _lbl(label, 12, _TEXT, bold=True)
        top.addWidget(self._lbl_name)
        top.addStretch()
        self._badge = QLabel()
        self._badge.setFixedSize(8, 8)
        self._badge.setStyleSheet(f"background:{_TEXT3}; border-radius:4px;")
        top.addWidget(self._badge)
        lay.addLayout(top)

        self._icon = _lbl("☉", 28, _TEXT3)
        self._icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self._icon)

        self._hint = _lbl("Click to select", 10, _TEXT3)
        self._hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self._hint)

    def set_state(self, state: str) -> None:
        self._state = state
        styles = {
            "idle": (
                f"background:{_SURFACE2}; border:1px dashed {_BORDER}; border-radius:10px;",
                _TEXT3,
                "☉",
                "Click to select",
            ),
            "processing": (
                f"background:{_SURFACE2}; border:1px solid {_ACCENT_DIM}; border-radius:10px;",
                _ACCENT,
                "◌",
                "Processing…",
            ),
            "done": (
                f"background:{_SURFACE2}; border:1px solid {_SUCCESS}; border-radius:10px;",
                _SUCCESS,
                "✓",
                "Enrolled",
            ),
            "error": (
                f"background:{_SURFACE2}; border:1px solid {_DANGER}; border-radius:10px;",
                _DANGER,
                "✗",
                "Failed — retry",
            ),
        }
        style, color, icon, hint = styles.get(state, styles["idle"])
        self.setStyleSheet(style)
        self._icon.setStyleSheet(
            f"color:{color}; font-size:28px; background:transparent; border:none;"
        )
        self._icon.setText(icon)
        self._hint.setText(hint)
        badge_color = {
            "idle": _TEXT3,
            "processing": _ACCENT,
            "done": _SUCCESS,
            "error": _DANGER,
        }.get(state, _TEXT3)
        self._badge.setStyleSheet(f"background:{badge_color}; border-radius:4px;")

    def mousePressEvent(self, _) -> None:
        if self._state == "processing":
            return
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Fingerprint Image",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)",
        )
        if path:
            self.image_selected.emit(self._key, path)


# ── Main window ───────────────────────────────────────────────────────────────


class MainWindow(QMainWindow):
    """Root window with stacked login / register pages."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("SecurePrint")
        self.setMinimumSize(900, 620)
        self.setStyleSheet(f"background:{_BG};")

        self._stack = QStackedWidget()
        self._login = LoginPage()
        self._register = RegisterPage()

        self._stack.addWidget(self._login)
        self._stack.addWidget(self._register)

        self._login.go_register.connect(lambda: self._stack.setCurrentIndex(1))
        self._register.go_login.connect(lambda: self._stack.setCurrentIndex(0))

        self.setCentralWidget(self._stack)


def launch() -> None:
    """Start the SecurePrint application."""
    app = QApplication(sys.argv)
    app.setApplicationName("SecurePrint")
    _apply_palette(app)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    launch()
