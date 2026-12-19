from typing import Iterable, Optional, Tuple

from app.core.qt import QComboBox, QLineEdit, QTimer, QWidget, Signal

SEARCH_DEBOUNCE_MS = 200


def text_field(placeholder: str = "", read_only: bool = False) -> QLineEdit:
    widget = QLineEdit()
    widget.setPlaceholderText(placeholder)
    widget.setReadOnly(read_only)
    return widget


def password_field(placeholder: str = "") -> QLineEdit:
    widget = text_field(placeholder)
    widget.setEchoMode(QLineEdit.Password)
    return widget


def combo(options: Iterable[Tuple[str, object]] = ()) -> QComboBox:
    """options: (görünen metin, veri) çiftleri."""
    widget = QComboBox()
    for text, data in options:
        widget.addItem(text, data)
    return widget


def select_combo_data(widget: QComboBox, data: object) -> bool:
    index = widget.findData(data)
    if index >= 0:
        widget.setCurrentIndex(index)
    return index >= 0


class SearchField(QLineEdit):
    """Yazmayı bitirince (kısa gecikmeyle) search_changed yayan arama kutusu."""

    search_changed = Signal(str)

    def __init__(self, placeholder: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setPlaceholderText(placeholder)
        self.setClearButtonEnabled(True)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(SEARCH_DEBOUNCE_MS)
        self._timer.timeout.connect(lambda: self.search_changed.emit(self.text()))
        self.textChanged.connect(lambda _text: self._timer.start())
