"""
EngInventory theme — matches the ENGIVENTORY mockups.

Usage (in src/main.py, right after QApplication is created):

    from src.ui.theme import apply_theme
    app = QApplication(sys.argv)
    apply_theme(app)

Optional building blocks (Header, NavBar, Card, StatCard, PillTabs) are
included below for rebuilding screens to match the mockup layouts.
"""
import os
from typing import Any, Callable, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QColor, QPalette, QPixmap, QIcon
from PySide6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QVBoxLayout, QLabel, QPushButton,
    QButtonGroup, QWidget, QGraphicsDropShadowEffect, QMessageBox, QMainWindow,
)

# ── Palette (sampled from the mockups) ──────────────────────────────
BG        = "#5F5040"   # page background (brown)
HEADER    = "#F2D687"   # top bar / nav bar / input fill (gold)
CARD      = "#F8EAB8"   # card / panel fill (cream)
DARK      = "#5A3A31"   # primary buttons, dark text
TEXT      = "#5A3A31"
TEXT_SOFT = "#6B5544"
ON_BG     = "#F8EAB8"   # big titles on the brown background
DANGER    = "#8B0000"   # overdue numbers

FONT_FAMILY = "Poppins"  # falls back automatically if not installed

QSS = f"""
* {{
    font-family: "{FONT_FAMILY}", "Segoe UI", "Helvetica Neue", Arial;
    font-size: 14px;
    color: {TEXT};
}}
QMainWindow, QDialog, QWidget#page, QStackedWidget, QScrollArea, QScrollArea > QWidget > QWidget {{
    background: {BG};
}}

/* Labels sitting directly on the brown background */
QLabel {{ color: {ON_BG}; background: transparent; }}
QLabel#pageTitle  {{ font-size: 40px; font-weight: 800; color: {ON_BG}; }}
QLabel#pageSub    {{ font-size: 18px; color: {ON_BG}; }}

/* Cards (QFrame with property card=true, or any QGroupBox) */
QFrame[card="true"], QGroupBox {{
    background: {CARD};
    border: none;
    border-radius: 22px;
}}
QGroupBox {{ margin-top: 0; padding: 48px 18px 18px 18px; font-size: 22px; font-weight: 700; }}
QGroupBox::title {{ subcontrol-origin: padding; left: 20px; top: 14px; color: {TEXT}; }}
QFrame[card="true"] QLabel, QGroupBox QLabel, QDialog QLabel {{ color: {TEXT}; }}
QLabel#cardTitle  {{ font-size: 24px; font-weight: 700; color: {TEXT}; }}
QLabel#cardSub    {{ font-size: 13px; color: {TEXT_SOFT}; }}
QLabel#fieldLabel {{ font-size: 13px; color: {TEXT_SOFT}; }}
QLabel#statTitle  {{ font-size: 16px; font-weight: 700; color: {TEXT}; }}
QLabel#statValue  {{ font-size: 54px; font-weight: 800; color: {TEXT}; }}
QLabel#statValue[danger="true"], QLabel#statTitle[danger="true"] {{ color: {DANGER}; }}
QFrame[card="true"][accent="true"] {{ background: {HEADER}; }}

/* Header bar */
QFrame#header {{ background: {HEADER}; border-bottom: 2px solid #8A6F4E; }}
QFrame#header QLabel {{ color: {TEXT}; }}
QLabel#brand {{ font-size: 26px; font-weight: 900; letter-spacing: 1px; }}

/* Inputs — gold pills */
QLineEdit, QComboBox, QDateEdit, QSpinBox, QDoubleSpinBox, QTextEdit, QPlainTextEdit {{
    background: {HEADER};
    border: none;
    border-radius: 16px;
    padding: 8px 18px;
    min-height: 22px;
    font-size: 15px;
    color: {TEXT};
    selection-background-color: {DARK};
    selection-color: {HEADER};
}}
QTextEdit, QPlainTextEdit {{ border-radius: 14px; }}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QSpinBox:focus {{
    border: 2px solid {DARK};
}}
QComboBox::drop-down, QDateEdit::drop-down {{ border: none; width: 30px; }}
QComboBox QAbstractItemView {{
    background: {CARD}; border: 1px solid {DARK}; border-radius: 8px;
    selection-background-color: {HEADER}; selection-color: {TEXT}; outline: none;
}}
QSpinBox::up-button, QSpinBox::down-button {{ width: 0; border: none; }}

/* Buttons */
QPushButton {{
    background: {DARK};
    color: {HEADER};
    border: none;
    border-radius: 18px;
    padding: 10px 26px;
    font-size: 16px;
    font-weight: 700;
}}
QPushButton:hover   {{ background: #6E4A3F; }}
QPushButton:pressed {{ background: #452B24; }}
QPushButton:disabled {{ background: #9C8A7A; color: #E8DDB8; }}
QPushButton[secondary="true"] {{ background: {BG}; color: {HEADER}; }}
QPushButton[light="true"] {{ background: {HEADER}; color: {TEXT}; }}
QPushButton[light="true"]:hover {{ background: #EBCB6E; }}

/* Pill tabs (Borrow / Return / Overdue) */
QPushButton[tab="true"] {{
    background: {CARD}; color: {TEXT}; border-radius: 14px; padding: 10px; font-size: 18px;
}}
QPushButton[tab="true"]:checked {{ background: {HEADER}; }}
QTabWidget::pane {{ border: none; background: transparent; }}
QTabBar::tab {{
    background: {CARD}; color: {TEXT}; border-radius: 14px; padding: 10px 40px;
    margin-right: 22px; font-size: 17px; font-weight: 700;
}}
QTabBar::tab:selected {{ background: {HEADER}; }}

/* Bottom nav bar */
QFrame#navBar {{ background: {HEADER}; border-radius: 40px; }}
QPushButton[nav="true"] {{
    background: transparent; color: {TEXT}; border-radius: 34px;
    min-width: 68px; min-height: 68px; max-width: 68px; max-height: 68px;
    font-size: 28px; padding: 0;
}}
QPushButton[nav="true"]:checked {{ background: {BG}; color: {HEADER}; }}
QPushButton[navSide="true"] {{
    background: {HEADER}; color: {TEXT}; border-radius: 40px;
    min-width: 150px; min-height: 80px; font-size: 32px; padding: 0;
}}

/* Tables (Inventory) */
QTableView, QTableWidget, QListView, QListWidget, QTreeView {{
    background: {CARD};
    alternate-background-color: {CARD};
    border: none;
    border-radius: 18px;
    gridline-color: #8A6F4E;
    color: {TEXT};
    selection-background-color: {HEADER};
    selection-color: {TEXT};
    font-size: 14px;
}}
QTableView::item, QListView::item {{ padding: 8px; border-bottom: 1px dashed #8A6F4E; }}
QHeaderView {{ background: transparent; }}
QHeaderView::section {{
    background: {CARD}; color: {TEXT}; border: none;
    border-right: 1px solid #8A6F4E; border-bottom: 2px solid #8A6F4E;
    padding: 14px; font-size: 17px;
}}
QTableCornerButton::section {{ background: {CARD}; border: none; }}
QCheckBox, QRadioButton {{ color: {TEXT}; }}
QCheckBox::indicator {{ width: 24px; height: 24px; border-radius: 12px; background: {DARK}; }}
QCheckBox::indicator:checked {{ background: #8C7B70; image: none; border: 3px solid {DARK}; }}

/* Scrollbars */
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 6px; }}
QScrollBar::handle:vertical {{ background: {DARK}; border-radius: 5px; min-height: 30px; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 6px; }}
QScrollBar::handle:horizontal {{ background: {DARK}; border-radius: 5px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}

/* Message boxes */
QMessageBox {{ background: {CARD}; }}
QMessageBox QLabel {{ color: {TEXT}; }}
QToolTip {{ background: {CARD}; color: {TEXT}; border: 1px solid {DARK}; }}
"""


def apply_theme(app: QApplication) -> None:
    """Apply the ENGIVENTORY look to the whole application."""
    app.setStyle("Fusion")  # makes QSS render consistently on macOS
    pal = app.palette()
    pal.setColor(QPalette.Window, QColor(BG))
    pal.setColor(QPalette.Base, QColor(HEADER))
    pal.setColor(QPalette.Text, QColor(TEXT))
    pal.setColor(QPalette.WindowText, QColor(ON_BG))
    pal.setColor(QPalette.Button, QColor(DARK))
    pal.setColor(QPalette.ButtonText, QColor(HEADER))
    pal.setColor(QPalette.Highlight, QColor(HEADER))
    pal.setColor(QPalette.HighlightedText, QColor(TEXT))
    app.setPalette(pal)
    app.setFont(QFont(FONT_FAMILY, 13))
    app.setStyleSheet(QSS)
    logo = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo.png")
    if os.path.exists(logo):
        app.setWindowIcon(QIcon(logo))


# ── Optional building blocks for mockup-style layouts ───────────────

def _shadow(w: QWidget) -> None:
    eff = QGraphicsDropShadowEffect(w)
    eff.setBlurRadius(18)
    eff.setOffset(0, 3)
    eff.setColor(QColor(0, 0, 0, 60))
    w.setGraphicsEffect(eff)


class Card(QFrame):
    """Cream rounded panel. Card("Borrow Equipment", "Select equipment…")."""
    def __init__(self, title: str = "", subtitle: str = "", accent: bool = False, parent=None):
        super().__init__(parent)
        self.setProperty("card", True)
        self.setProperty("accent", accent)
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(24, 18, 24, 20)
        self.body.setSpacing(6)
        if title:
            t = QLabel(title); t.setObjectName("cardTitle"); self.body.addWidget(t)
        if subtitle:
            s = QLabel(subtitle); s.setObjectName("cardSub"); self.body.addWidget(s)

    def add_field(self, label: str, widget: QWidget) -> QWidget:
        lab = QLabel(label); lab.setObjectName("fieldLabel")
        self.body.addWidget(lab)
        self.body.addWidget(widget)
        return widget


class StatCard(QFrame):
    """Big-number tile (Borrowed 25 / Overdue 04)."""
    def __init__(self, title: str, value="0", accent=False, danger=False, parent=None):
        super().__init__(parent)
        self.setProperty("card", True)
        self.setProperty("accent", accent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 18, 16, 18)
        self.title = QLabel(title); self.title.setObjectName("statTitle")
        self.value = QLabel(str(value)); self.value.setObjectName("statValue")
        for lab in (self.title, self.value):
            lab.setAlignment(Qt.AlignCenter)
            lab.setProperty("danger", danger)
            lay.addWidget(lab)

    def set_value(self, v, pad: int = 0) -> None:
        self.value.setText(str(v).zfill(pad) if pad else str(v))


LOGO_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo.png")


class Header(QFrame):
    """Gold top bar: logo + ENGIVENTORY on the left, Log Out on the right."""
    logoutClicked = Signal()

    def __init__(self, logo_path=LOGO_PATH, username=None, parent=None):
        super().__init__(parent)
        self.setObjectName("header")
        self.setFixedHeight(84)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(28, 0, 28, 0)
        lay.setSpacing(12)
        if logo_path and os.path.exists(logo_path):
            logo = QLabel()
            logo.setPixmap(QPixmap(logo_path).scaledToHeight(60, Qt.SmoothTransformation))
            lay.addWidget(logo)
        brand = QLabel("ENGIVENTORY"); brand.setObjectName("brand")
        lay.addWidget(brand)
        lay.addSpacing(18)
        self.menu_pos = lay.count()  # File / Edit buttons are inserted here
        lay.addStretch()
        if username:
            who = QLabel(f"👤  {username}")
            who.setStyleSheet("font-size: 16px; font-weight: 600;")
            lay.addWidget(who)
            lay.addSpacing(10)
        logout = QPushButton("Log Out")
        logout.setCursor(Qt.PointingHandCursor)
        logout.clicked.connect(self.logoutClicked.emit)
        lay.addWidget(logout)


def add_header(window: QMainWindow, user: Any = None,
               on_logout: Optional[Callable[[], None]] = None) -> Header:
    """Put the gold logo bar (logo, File/Edit menus, user name, Log Out) at the
    top of a QMainWindow. The window's existing menus are moved into the bar as
    buttons, so Export / Backup / Restore / Undo stay reachable. O(1)."""
    try:
        name = _name_of(user)
    except Exception:
        name = None
    header = Header(username=name)

    # Move the window's menus (File, Edit, ...) into the header as buttons.
    old_bar = window.menuBar()
    menus = [a.menu() for a in old_bar.actions() if a.menu() is not None]
    for i, menu in enumerate(menus):
        menu.setParent(header, Qt.Popup)  # keep the menu alive after the old bar is replaced
        btn = QPushButton(menu.title().replace("&", ""))
        btn.setProperty("light", True)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setMenu(menu)
        header.layout().insertWidget(header.menu_pos + i, btn)

    def confirm_logout() -> None:
        ans = QMessageBox.question(window, "Log Out", "Are you sure you want to log out?")
        if ans == QMessageBox.StandardButton.Yes:
            if on_logout is not None:
                on_logout()
            else:
                window.close()

    header.logoutClicked.connect(confirm_logout)
    window.setMenuWidget(header)
    if os.path.exists(LOGO_PATH):
        window.setWindowIcon(QIcon(LOGO_PATH))
    return header


class NavBar(QWidget):
    """Bottom bar: back · [home inventory add transactions users settings] · logout.
    Emits pageRequested(index) when a centre icon is clicked."""
    pageRequested = Signal(int)
    backClicked = Signal()
    logoutClicked = Signal()

    ICONS = ["⌂", "📦", "📋", "🕘", "👥", "⚙"]
    TIPS = ["Dashboard", "Inventory", "Equipment Details", "Transactions", "Users", "Settings"]

    def __init__(self, parent=None):
        super().__init__(parent)
        outer = QHBoxLayout(self)
        outer.setContentsMargins(20, 8, 20, 16)
        back = QPushButton("⇦"); back.setProperty("navSide", True); back.setToolTip("Back")
        back.clicked.connect(self.backClicked.emit)
        outer.addWidget(back)
        outer.addStretch()

        bar = QFrame(); bar.setObjectName("navBar")
        bl = QHBoxLayout(bar); bl.setContentsMargins(14, 6, 14, 6); bl.setSpacing(28)
        self.group = QButtonGroup(self); self.group.setExclusive(True)
        for i, (icon, tip) in enumerate(zip(self.ICONS, self.TIPS)):
            b = QPushButton(icon); b.setProperty("nav", True); b.setCheckable(True)
            b.setToolTip(tip)
            self.group.addButton(b, i); bl.addWidget(b)
        self.group.idClicked.connect(self.pageRequested.emit)
        outer.addWidget(bar)

        outer.addStretch()
        out = QPushButton("⇨"); out.setProperty("navSide", True); out.setToolTip("Log out")
        out.clicked.connect(self.logoutClicked.emit)
        outer.addWidget(out)

    def set_current(self, index: int) -> None:
        btn = self.group.button(index)
        if btn:
            btn.setChecked(True)


class PillTabs(QWidget):
    """Borrow / Return / Overdue style switcher. Connect .changed to a QStackedWidget."""
    changed = Signal(int)

    def __init__(self, labels, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self); lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(24)
        self.group = QButtonGroup(self)
        for i, text in enumerate(labels):
            b = QPushButton(text); b.setProperty("tab", True); b.setCheckable(True)
            self.group.addButton(b, i); lay.addWidget(b)
        self.group.button(0).setChecked(True)
        self.group.idClicked.connect(self.changed.emit)


def page_title(title: str, subtitle: str = "") -> QWidget:
    """Big cream title + subtitle on the brown background ('EQUIPMENT TRANSACTIONS')."""
    w = QWidget()
    lay = QVBoxLayout(w); lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(0)
    t = QLabel(title.upper()); t.setObjectName("pageTitle"); lay.addWidget(t)
    if subtitle:
        s = QLabel(subtitle); s.setObjectName("pageSub"); lay.addWidget(s)
    return w
