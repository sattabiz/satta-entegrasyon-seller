"""Kurulum şeridi: Satta ya da Logo bilgileri henüz girilmemişse sayfanın üstünde görünür."""
from app.core.qt import QFrame, Signal
from app.ui import strings
from app.ui.components import button, hbox, label, vbox
from app.ui.theme import TOKENS

S = strings.Setup


class SetupNotice(QFrame):
    settings_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setProperty("role", "notice")
        row = hbox(self, margin=TOKENS.space.md)
        texts = vbox(spacing=TOKENS.space.xs)
        self.satta = label(S.SATTA_MISSING, wrap=True)
        self.logo = label(S.LOGO_MISSING, wrap=True)
        texts.addWidget(label(S.TITLE, "title"))
        texts.addWidget(self.satta)
        texts.addWidget(self.logo)
        self.settings_button = button(S.OPEN_SETTINGS, "primary")
        row.addLayout(texts, 1)
        row.addWidget(self.settings_button)

        self.settings_button.clicked.connect(self.settings_requested.emit)
        self.hide()

    def update_state(self, satta_ready: bool, logo_ready: bool) -> None:
        """Yalnızca eksik olan taraf yazılır; ikisi de hazırsa şerit gizlenir."""
        self.satta.setVisible(not satta_ready)
        self.logo.setVisible(not logo_ready)
        self.setVisible(not (satta_ready and logo_ready))
