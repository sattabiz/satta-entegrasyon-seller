from typing import Optional

from app.core.qt import QPushButton, QTimer, QWidget, refresh_style

FEEDBACK_MS = 2500


def button(text: str, variant: str = "secondary", parent: Optional[QWidget] = None) -> QPushButton:
    """variant: primary | secondary | ghost"""
    widget = QPushButton(text, parent)
    widget.setProperty("variant", variant)
    return widget


def nav_button(text: str, parent: Optional[QWidget] = None) -> QPushButton:
    widget = button(text, "nav", parent)
    widget.setCheckable(True)
    return widget


def flash_feedback(widget: QPushButton, text: str, ok: bool, restore_text: str) -> None:
    """Butonu kısa süre başarılı/başarısız gösterir (buyer'daki 'Ayarları Kaydet' davranışı)."""
    widget.setText(text)
    widget.setProperty("state", "success" if ok else "error")
    refresh_style(widget)

    def restore() -> None:
        widget.setText(restore_text)
        widget.setProperty("state", "")
        refresh_style(widget)

    QTimer.singleShot(FEEDBACK_MS, restore)
