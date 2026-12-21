"""Adım adım ilerleme penceresi.

Her adım bir satırdır: bekliyor (○), çalışıyor (dönen işaret), bitti (✓), hata (✕).
Alt adımlar girintili gösterilir; hata metni satırın altında yazar. Her şey
başarılıysa pencere kısa bir süre sonra kendiliğinden kapanır; hata varsa katip
okuyabilsin diye açık kalır ve Kapat butonu çıkar. İş sürerken kapatılamaz.
"""
from typing import Dict, Optional

from app.core.qt import QDialog, QTimer, QWidget, Qt
from app.ui.components.buttons import button
from app.ui.components.labels import label, set_role
from app.ui.components.layout import hbox, vbox
from app.ui.theme import TOKENS

WAITING, RUNNING, DONE, FAILED = "waiting", "running", "done", "failed"
AUTO_CLOSE_MS = 1200
_SPINNER = "◐◓◑◒"
_SPIN_MS = 120
_ICONS = {WAITING: "○", DONE: "✓", FAILED: "✕"}
_ICON_WIDTH = 18
_INDENT = TOKENS.space.xl


class _StepRow(QWidget):
    def __init__(self, text: str, indent: bool, parent=None):
        super().__init__(parent)
        column = vbox(self, spacing=0)
        row = hbox(spacing=TOKENS.space.sm)
        row.setContentsMargins(_INDENT if indent else 0, 0, 0, 0)
        self.icon = label()
        self.icon.setFixedWidth(_ICON_WIDTH)
        self.icon.setAlignment(Qt.AlignCenter)
        self.text = label(text, "" if indent else "section")
        row.addWidget(self.icon)
        row.addWidget(self.text, 1)
        column.addLayout(row)
        self.detail = label("", "hint", wrap=True)
        self.detail.setContentsMargins((_INDENT if indent else 0) + _ICON_WIDTH + TOKENS.space.sm, 0, 0, 0)
        self.detail.hide()
        column.addWidget(self.detail)
        self.state = WAITING
        self.set_state(WAITING)

    def set_state(self, state: str, detail: str = "", frame: int = 0) -> None:
        self.state = state
        glyph = _SPINNER[frame % len(_SPINNER)] if state == RUNNING else _ICONS[state]
        self.icon.setText(glyph)
        if self.icon.property("role") != "step-" + state:
            set_role(self.icon, "step-" + state)
        if detail:
            self.detail.setText(detail)
        self.detail.setVisible(bool(detail))


class StepsDialog(QDialog):
    def __init__(self, title: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(480)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        layout = vbox(self, margin=TOKENS.space.lg, spacing=TOKENS.space.sm)
        self._steps_layout = vbox(spacing=TOKENS.space.sm)
        layout.addLayout(self._steps_layout)
        self.summary = label("", "hint", wrap=True)
        self.summary.hide()
        layout.addWidget(self.summary)
        footer = hbox()
        footer.addStretch(1)
        self.close_button = button("", "secondary")
        self.close_button.hide()
        self.close_button.clicked.connect(self.accept)
        footer.addWidget(self.close_button)
        layout.addLayout(footer)

        self._rows: Dict[object, _StepRow] = {}
        self._finished = False
        self._frame = 0
        self._spinner = QTimer(self)
        self._spinner.timeout.connect(self._spin)
        self._spinner.start(_SPIN_MS)

    def add_step(self, key: object, text: str, indent: bool = False) -> None:
        row = _StepRow(text, indent, self)
        self._rows[key] = row
        self._steps_layout.addWidget(row)

    def set_state(self, key: object, state: str, detail: str = "") -> None:
        row = self._rows.get(key)
        if row is not None:
            row.set_state(state, detail, self._frame)

    def state(self, key: object) -> Optional[str]:
        row = self._rows.get(key)
        return row.state if row is not None else None

    def finish(self, ok: bool, summary: str, close_text: str) -> None:
        """ok: kısa süre sonra kendiliğinden kapanır. Değilse özet ve Kapat butonu gösterilir."""
        self._finished = True
        self._spinner.stop()
        self.summary.setText(summary)
        self.summary.setVisible(bool(summary))
        if ok:
            QTimer.singleShot(AUTO_CLOSE_MS, self.accept)
        else:
            self.close_button.setText(close_text)
            self.close_button.show()
            self.close_button.setFocus()

    def reject(self) -> None:  # Esc / pencere kapatma: iş bitmeden kapanmaz
        if self._finished:
            super().reject()

    def _spin(self) -> None:
        self._frame += 1
        for row in self._rows.values():
            if row.state == RUNNING:
                row.set_state(RUNNING, row.detail.text() if row.detail.isVisible() else "", self._frame)
