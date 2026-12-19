from typing import Optional

from app.core.qt import QLabel, QWidget, refresh_style


def label(text: str = "", role: str = "", parent: Optional[QWidget] = None, wrap: bool = False) -> QLabel:
    """role: title | app-title | section | muted | hint | success"""
    widget = QLabel(text, parent)
    if role:
        widget.setProperty("role", role)
    widget.setWordWrap(wrap)
    return widget


def badge(text: str, tone: str = "danger") -> QLabel:
    """tone: danger | muted"""
    return label(text, "badge-" + tone)


def set_role(widget: QLabel, role: str) -> None:
    widget.setProperty("role", role)
    refresh_style(widget)
