"""Logo'ya Gönder: her siparişte carinin sevkiyat adresini seçme penceresi."""
from typing import List, Optional

from app.core.qt import QDialog, QListWidget, Qt, QWidget, qt_exec
from app.domain.models import ShipAddress
from app.ui import strings
from app.ui.components import button, hbox, label, vbox
from app.ui.formatting import format_date
from app.ui.theme import TOKENS

S = strings.Send


class AddressDialog(QDialog):
    """Hiçbir adres önceden seçili gelmez; seçilene kadar gönderme butonu kapalıdır."""

    def __init__(self, parent: Optional[QWidget], text: str, addresses: List[ShipAddress]):
        super().__init__(parent)
        self._addresses = addresses
        self.setWindowTitle(S.ADDRESS_TITLE)
        self.setModal(True)
        self.setMinimumWidth(480)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        layout = vbox(self, margin=TOKENS.space.lg, spacing=TOKENS.space.md)
        layout.addWidget(label(text, wrap=True))
        self.list = QListWidget()
        self.list.setWordWrap(True)
        for address in addresses:
            last_used = S.ADDRESS_LAST_USED.format(format_date(address.last_used)) if address.last_used else ""
            self.list.addItem("\n".join(part for part in (address.label, address.address, last_used) if part))
        layout.addWidget(self.list, 1)

        footer = hbox(spacing=TOKENS.space.sm)
        footer.addStretch(1)
        self.cancel_button = button(S.ADDRESS_CANCEL, "secondary")
        self.ok_button = button(S.ADDRESS_OK, "primary")
        self.ok_button.setEnabled(False)
        footer.addWidget(self.cancel_button)
        footer.addWidget(self.ok_button)
        layout.addLayout(footer)

        self.list.itemSelectionChanged.connect(lambda: self.ok_button.setEnabled(self.selected() is not None))
        self.cancel_button.clicked.connect(self.reject)
        self.ok_button.clicked.connect(self.accept)

    def selected(self) -> Optional[ShipAddress]:
        rows = self.list.selectedIndexes()
        return self._addresses[rows[0].row()] if rows else None

    @classmethod
    def pick(cls, parent: QWidget, text: str, addresses: List[ShipAddress]) -> Optional[ShipAddress]:
        """Seçilen adres; vazgeçilirse None."""
        dialog = cls(parent, text, addresses)
        return dialog.selected() if qt_exec(dialog) == QDialog.Accepted else None
