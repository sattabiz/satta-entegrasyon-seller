from typing import Optional

from app.core.qt import QFrame, QHBoxLayout, QVBoxLayout, QWidget
from app.ui.theme import TOKENS


def vbox(parent: Optional[QWidget] = None, margin: int = 0, spacing: int = TOKENS.space.sm) -> QVBoxLayout:
    layout = QVBoxLayout(parent) if parent is not None else QVBoxLayout()
    layout.setContentsMargins(margin, margin, margin, margin)
    layout.setSpacing(spacing)
    return layout


def hbox(parent: Optional[QWidget] = None, margin: int = 0, spacing: int = TOKENS.space.sm) -> QHBoxLayout:
    layout = QHBoxLayout(parent) if parent is not None else QHBoxLayout()
    layout.setContentsMargins(margin, margin, margin, margin)
    layout.setSpacing(spacing)
    return layout


class Panel(QFrame):
    """Beyaz, kenarlıklı yüzey. İçerik self.body'ye eklenir."""

    def __init__(self, parent: Optional[QWidget] = None, padding: int = TOKENS.space.md):
        super().__init__(parent)
        self.setProperty("role", "panel")
        self.body = vbox(self, margin=padding)


class HeaderStrip(QFrame):
    """Panelin üstündeki gri başlık şeridi (sipariş başlığı + Logo'ya Gönder)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setProperty("role", "strip")
        self.row = hbox(self, margin=TOKENS.space.md)
