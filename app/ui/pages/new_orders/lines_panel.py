"""Sol alt: seçili siparişin kalemleri, başlık şeridi ve Logo'ya Gönder.

Logo'ya Gönder yalnızca her kalem Satta'da eşleşmiş ya da stok ise açıktır;
kapalıyken nedeni ipucunda yazar.
"""
from typing import Callable, Optional

from app.core.qt import QAbstractItemView, QFrame, Qt, QTableView, Signal
from app.domain.models import Order, OrderLine
from app.domain.logo_order import join_red_numbers
from app.ui import strings
from app.ui.components import HeaderStrip, badge, button, configure_table, label, vbox
from app.ui.delegates.pair_tint import PairTintDelegate
from app.ui.delegates.product_cell import ProductCellDelegate
from app.ui.delegates.red_no_cell import RedNoCellDelegate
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
        self.model = LinesTableModel(on_red_no, self)
        self.table = configure_table(QTableView(), self.model, stretch_column=1, column_widths=COLUMN_WIDTHS)
        self.table.setItemDelegate(PairTintDelegate(self.table))
        self.table.setItemDelegateForColumn(LinesTableModel.COL_PRODUCT, ProductCellDelegate(self.table))
        self.table.setItemDelegateForColumn(LinesTableModel.COL_RED_NO, RedNoCellDelegate(self.table))
        self.table.setEditTriggers(
            QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed | QAbstractItemView.AnyKeyPressed
        )
        self.reference_preview = label("", "hint")
        body.addWidget(self.table)
        body.addWidget(self.reference_preview)
        layout.addLayout(body)

        self._busy = False
        self.send_button.clicked.connect(self._request_send)
        self.table.clicked.connect(self._cell_clicked)
        self.table.selectionModel().currentRowChanged.connect(lambda current, _p: self._line_changed())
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
        self._update_reference_preview()
        self.update_actions()
        self.line_selected.emit(None)

    def selected_line(self) -> Optional[OrderLine]:
        index = self.table.currentIndex()
        return index.data(OBJECT_ROLE) if index.isValid() else None

    def select_line(self, line_id: int) -> None:
        lines = self.model.order.lines if self.model.order else []
        row = next((row for row, line in enumerate(lines) if line.id == line_id), -1)
        if row >= 0:
            self.table.setCurrentIndex(self.model.index(row, 0))

    def refresh_line(self, line_id: int) -> None:
        self.model.refresh_line(line_id)
        self.update_actions()

    def refresh_all(self) -> None:
        order = self.model.order
        for line in order.lines if order else []:
            self.model.refresh_line(line.id)
        self._update_reference_preview()
        self.update_actions()

    def set_busy(self, busy: bool) -> None:
        self._busy = busy
        self.update_actions()

    def update_actions(self) -> None:
        order = self.model.order
        ready = bool(order and order.ready_for_logo)
        self.send_button.setEnabled(ready and not self._busy)
        self.send_button.setToolTip("" if ready or order is None else _send_blocked_reason(order))

    def _cell_clicked(self, index) -> None:
        """Kırmızı no kutusu, görünen her metin kutusu gibi tek tıklamayla da yazmaya açılır."""
        if self.model.flags(index) & Qt.ItemIsEditable:
            self.table.edit(index)

    def _line_changed(self) -> None:
        line = self.selected_line()
        self.model.set_current_line(line.id if line else None)
        self.update_actions()
        self.line_selected.emit(line)

    def _request_send(self) -> None:
        self.table.setFocus()  # açık kırmızı no düzenlemesini kaydeder
        if self.model.order is not None:
            self.send_requested.emit(self.model.order)

    def _after_edit(self) -> None:
        self._update_reference_preview()
        self.update_actions()
        if self.model.order is not None:
            self.lines_edited.emit(self.model.order)

    def _update_reference_preview(self) -> None:
        order = self.model.order
        reference = join_red_numbers(line.red_no for line in order.logo_lines) if order else ""
        self.reference_preview.setText(S.REFERENCE_PREVIEW.format(reference) if reference else "")


def _send_blocked_reason(order: Order) -> str:
    if order.is_sent:
        return S.SEND_DISABLED_SENT
    if order.planned_lines:
        return S.SEND_DISABLED_PLANNED
    return S.SEND_DISABLED_UNMATCHED
