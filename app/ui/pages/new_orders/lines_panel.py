"""Sol alt: seçili siparişin kalemleri, başlık şeridi ve Logo'ya Gönder."""
from typing import Callable, Optional

from app.core.qt import QAbstractItemView, QFrame, QTableView, Signal
from app.domain.models import Order, OrderLine
from app.domain.reference_no import build_reference_no
from app.ui import strings
from app.ui.components import HeaderStrip, badge, button, configure_table, label, vbox
from app.ui.delegates.product_cell import ProductCellDelegate
from app.ui.models.lines_model import LinesTableModel
from app.ui.models.roles import OBJECT_ROLE
from app.ui.theme import TOKENS

S = strings.Lines
COLUMN_WIDTHS = (60, 0, 120, 70, 140)


class LinesPanel(QFrame):
    send_requested = Signal(object)        # Order
    line_selected = Signal(object)         # OrderLine veya None
    lines_edited = Signal(object)          # Order

    def __init__(
        self,
        on_stock: Callable[[OrderLine, bool], bool],
        on_red_no: Callable[[OrderLine, str], bool],
        parent=None,
    ):
        super().__init__(parent)
        self.setProperty("role", "panel")
        layout = vbox(self, spacing=0)

        strip = HeaderStrip()
        self.title = label(S.EMPTY_TITLE, "section")
        self.sent_badge = badge("", "muted")
        self.sent_badge.hide()
        self.send_button = button(S.SEND, "primary")
        strip.row.addWidget(self.title)
        strip.row.addWidget(self.sent_badge)
        strip.row.addStretch(1)
        strip.row.addWidget(self.send_button)
        layout.addWidget(strip)

        body = vbox(margin=TOKENS.space.md)
        self.model = LinesTableModel(on_stock, on_red_no, self)
        self.table = configure_table(QTableView(), self.model, stretch_column=1, column_widths=COLUMN_WIDTHS)
        self.table.setItemDelegateForColumn(LinesTableModel.COL_PRODUCT, ProductCellDelegate(self.table))
        self.table.setEditTriggers(
            QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed | QAbstractItemView.AnyKeyPressed
        )
        self.reference_preview = label("", "hint")
        body.addWidget(self.table)
        body.addWidget(self.reference_preview)
        layout.addLayout(body)

        self.send_button.clicked.connect(self._request_send)
        self.table.selectionModel().currentRowChanged.connect(lambda current, _p: self.line_selected.emit(self.selected_line()))
        self.model.dataChanged.connect(lambda *_: self._after_edit())
        self.set_order(None)

    def set_order(self, order: Optional[Order]) -> None:
        self.model.set_order(order)
        if order is None:
            self.title.setText(S.EMPTY_TITLE)
        else:
            self.title.setText(S.TITLE.format(order.order_no, order.customer_name))
        self.sent_badge.setVisible(bool(order and order.is_sent))
        if order and order.is_sent:
            self.sent_badge.setText(S.SENT_BADGE.format(order.logo_order_no))
        # Brief: buton aktif kalır, kontroller tıklanınca mesajla anlatılır.
        self.send_button.setEnabled(order is not None)
        self._update_reference_preview()
        self.line_selected.emit(None)

    def selected_line(self) -> Optional[OrderLine]:
        index = self.table.currentIndex()
        return index.data(OBJECT_ROLE) if index.isValid() else None

    def refresh_line(self, line_id: int) -> None:
        self.model.refresh_line(line_id)

    def set_busy(self, busy: bool) -> None:
        self.send_button.setEnabled(not busy and self.model.order is not None)

    def _request_send(self) -> None:
        self.table.setFocus()  # açık kırmızı no düzenlemesini kaydeder
        if self.model.order is not None:
            self.send_requested.emit(self.model.order)

    def _after_edit(self) -> None:
        self._update_reference_preview()
        if self.model.order is not None:
            self.lines_edited.emit(self.model.order)

    def _update_reference_preview(self) -> None:
        order = self.model.order
        reference = build_reference_no(line.red_no for line in order.logo_lines) if order else ""
        self.reference_preview.setText(S.REFERENCE_PREVIEW.format(reference) if reference else "")
