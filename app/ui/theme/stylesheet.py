"""Uygulamanın tek stil sayfası; token'lardan üretilir.

Bileşenler stil yazmaz; dinamik property ile "sınıf" alır:
    variant: primary | secondary | ghost | nav          (QPushButton)
    state:   success | error                            (geçici geri bildirim)
    role:    panel | strip | nav | title | section | muted | hint | badge-danger | badge-muted
Yeni bir görünüm gerekiyorsa burada bir kural eklenir, bileşene stil yazılmaz.
"""
from app.core.qt import QApplication, QFont
from app.ui.theme.tokens import TOKENS, Tokens


def build_stylesheet(t: Tokens = TOKENS) -> str:
    c, s, r, f, m = t.color, t.space, t.radius, t.font, t.size
    return f"""
* {{
    font-family: "{f.family}";
    font-size: {f.size_md}px;
    color: {c.text};
}}
QMainWindow, QWidget#Canvas, QStackedWidget, QSplitter {{
    background: {c.canvas};
}}
QStatusBar {{
    background: {c.chrome};
    color: {c.text_secondary};
}}

/* ---- Yüzeyler ---- */
QFrame[role="panel"] {{
    background: {c.surface};
    border: 1px solid {c.border};
}}
QFrame[role="strip"] {{
    background: {c.surface_muted};
    border: none;
    border-bottom: 1px solid {c.border};
}}
QFrame[role="notice"] {{
    background: {c.selection};
    border: 1px solid {c.primary};
    border-radius: {r.sm}px;
}}
QFrame[role="nav"] {{
    background: {c.chrome};
    border: none;
    border-right: 1px solid {c.border};
}}
QSplitter::handle {{
    background: {c.canvas};
}}
QSplitter::handle:hover {{
    background: {c.border_strong};
}}

/* ---- Yazı rolleri ---- */
QLabel[role="title"] {{ font-size: {f.size_lg}px; font-weight: bold; }}
QLabel[role="app-title"] {{ font-size: {f.size_xl}px; font-weight: bold; }}
QLabel[role="section"] {{ font-weight: bold; }}
QLabel[role="muted"] {{ color: {c.text_muted}; }}
QLabel[role="hint"] {{ color: {c.text_secondary}; font-size: {f.size_sm}px; }}
QLabel[role="success"] {{ color: {c.success}; font-weight: bold; }}
QLabel[role="step-waiting"] {{ color: {c.text_muted}; font-weight: bold; }}
QLabel[role="step-running"] {{ color: {c.primary}; font-weight: bold; font-size: {f.size_lg}px; }}
QLabel[role="step-done"] {{ color: {c.success}; font-weight: bold; }}
QLabel[role="step-failed"] {{ color: {c.danger}; font-weight: bold; }}
QLabel[role="badge-danger"] {{
    color: {c.danger}; background: {c.danger_soft};
    border-radius: {r.pill}px; padding: 1px {s.sm}px; font-size: {f.size_sm}px;
}}
QLabel[role="badge-muted"] {{
    color: {c.text_secondary}; background: {c.header};
    border-radius: {r.pill}px; padding: 1px {s.sm}px; font-size: {f.size_sm}px;
}}

/* ---- Butonlar ---- */
QPushButton {{
    min-height: {m.control_height - 2}px;
    padding: 0 {s.lg}px;
    border-radius: {r.md}px;
    border: 1px solid {c.border_strong};
    background: {c.surface};
}}
QPushButton:hover {{ background: {c.header}; }}
QPushButton:disabled {{ color: {c.text_muted}; background: {c.surface_muted}; border-color: {c.border}; }}
QPushButton[variant="primary"] {{
    background: {c.primary}; border-color: {c.primary};
    color: {c.text_inverse}; font-weight: bold;
}}
QPushButton[variant="primary"]:hover {{ background: {c.primary_hover}; border-color: {c.primary_hover}; }}
QPushButton[variant="primary"]:pressed {{ background: {c.primary_pressed}; }}
QPushButton[variant="primary"]:disabled {{ background: {c.border_strong}; border-color: {c.border_strong}; }}
QPushButton[variant="ghost"] {{ border-color: transparent; background: transparent; color: {c.primary}; }}
QPushButton[variant="ghost"]:hover {{ background: {c.selection}; }}
QPushButton[variant="nav"] {{
    text-align: left; border: none; border-radius: {r.md}px;
    background: transparent; padding: 0 {s.md}px; min-height: {m.control_height + 4}px;
}}
QPushButton[variant="nav"]:hover {{ background: {c.header}; }}
QPushButton[variant="nav"]:checked {{ background: {c.surface}; color: {c.primary}; font-weight: bold; }}
QPushButton[state="success"] {{ background: {c.success}; border-color: {c.success}; color: {c.text_inverse}; }}
QPushButton[state="error"] {{ background: {c.danger}; border-color: {c.danger}; color: {c.text_inverse}; }}

/* ---- Girişler ---- */
QLineEdit, QComboBox, QSpinBox {{
    min-height: {m.control_height - 2}px;
    padding: 0 {s.sm}px;
    border: 1px solid {c.border_strong};
    border-radius: {r.sm}px;
    background: {c.surface};
    selection-background-color: {c.selection};
    selection-color: {c.text};
}}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{ border-color: {c.primary}; }}
QLineEdit:read-only {{ background: {c.surface_muted}; color: {c.text_secondary}; }}
QComboBox:disabled {{ background: {c.surface_muted}; color: {c.text_muted}; border-color: {c.border}; }}
QComboBox QAbstractItemView {{ selection-background-color: {c.selection}; selection-color: {c.text}; }}
QCheckBox {{ spacing: {s.sm}px; }}

/* ---- Tablo ve liste ---- */
QTableView, QListView {{
    background: {c.surface};
    border: 1px solid {c.border};
    gridline-color: {c.border_subtle};
    selection-background-color: {c.selection};
    selection-color: {c.text};
    outline: 0;
}}
QTableView::item {{ padding: 0 {s.sm}px; border-bottom: 1px solid {c.border_subtle}; }}
QTableView::item:selected, QListView::item:selected {{ background: {c.selection}; color: {c.text}; }}
QTableView QLineEdit {{ min-height: 0; padding: 0 {s.xs}px; }}  /* hücre içi düzenleme kutusu */
QHeaderView::section {{
    background: {c.header};
    border: none;
    border-bottom: 1px solid {c.border};
    border-right: 1px solid {c.border_subtle};
    padding: {s.xs + 2}px {s.sm}px;
    font-weight: bold;
}}

/* ---- Sekmeler ---- */
QTabWidget::pane {{ border: none; background: {c.surface}; }}
QTabBar::tab {{
    background: {c.header};
    color: {c.text_secondary};
    padding: {s.sm}px {s.lg}px;
    border: none;
    border-right: 1px solid {c.border};
    min-width: 120px;
}}
QTabBar::tab:selected {{
    background: {c.surface};
    color: {c.text};
    font-weight: bold;
    border-bottom: 3px solid {c.primary};
}}

/* ---- Form grupları ---- */
QGroupBox {{
    background: {c.surface};
    border: 1px solid {c.border};
    border-radius: {r.md}px;
    margin-top: {s.lg + 2}px;
    padding: {s.md}px;
    font-weight: bold;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: {s.md}px;
    padding: 0 {s.xs}px;
}}
QGroupBox QLabel, QGroupBox QLineEdit, QGroupBox QCheckBox, QGroupBox QComboBox, QGroupBox QSpinBox {{
    font-weight: normal;
}}
"""


def apply_theme(app: QApplication) -> None:
    app.setFont(QFont(TOKENS.font.family, 10))
    app.setStyleSheet(build_stylesheet())
