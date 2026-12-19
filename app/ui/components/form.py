from typing import Optional

from app.core.qt import QFormLayout, QGroupBox, QWidget
from app.ui.components.labels import label
from app.ui.theme import TOKENS


class FormGroup(QGroupBox):
    """Başlıklı form bölümü (buyer ayarlar sayfasındaki QGroupBox + QFormLayout)."""

    def __init__(self, title: str, hint: str = "", parent: Optional[QWidget] = None):
        super().__init__(title, parent)
        self.form = QFormLayout(self)
        self.form.setHorizontalSpacing(TOKENS.space.md)
        self.form.setVerticalSpacing(TOKENS.space.sm)
        if hint:
            self.form.addRow(label(hint, "hint"))

    def add_row(self, caption: str, widget: QWidget) -> QWidget:
        self.form.addRow(caption, widget)
        return widget

    def add_widget(self, widget: QWidget) -> QWidget:
        self.form.addRow(widget)
        return widget
