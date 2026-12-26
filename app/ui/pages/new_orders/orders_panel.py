"""Sol üst: sipariş listesi, arama ve Logo durumu filtresi."""
from typing import List, Optional

from app.core.qt import QModelIndex, QTableView, Signal
from app.domain.models import Order
from app.ui import strings
from app.ui.components import Panel, SearchField, button, combo, configure_table, hbox, label
from app.ui.models.orders_model import STATUS_NOT_SENT, STATUS_OPTIONS, OrdersFilterProxy, OrdersTableModel
from app.ui.models.roles import OBJECT_ROLE

S = strings.Orders
COLUMN_WIDTHS = (100, 0, 100, 70, 100, 140)


class OrdersPanel(Panel):
    order_selected = Signal(object)        # Order veya None
    refresh_requested = Signal()
    status_changed = Signal()              # Logo durumu seçimi değişti

    def __init__(self, parent=None):
        super().__init__(parent)
        self.search = SearchField(S.SEARCH_PLACEHOLDER)
        self.status = combo(STATUS_OPTIONS)
        self.refresh_button = button(S.REFRESH, "secondary")

        toolbar = hbox()
        toolbar.addWidget(self.search, 1)
        toolbar.addWidget(label(S.STATUS_LABEL))
        toolbar.addWidget(self.status)
        toolbar.addWidget(self.refresh_button)
        self.body.addLayout(toolbar)

        self.model = OrdersTableModel(self)
        self.proxy = OrdersFilterProxy(self)
        self.proxy.setSourceModel(self.model)
        self.table = configure_table(QTableView(), self.proxy, stretch_column=1, column_widths=COLUMN_WIDTHS)
        self.body.addWidget(self.table)

        self.search.search_changed.connect(self._filter_changed)
        self.status.currentIndexChanged.connect(lambda _i: self._status_changed())
        self.refresh_button.clicked.connect(self.refresh_requested.emit)
        self.table.selectionModel().currentRowChanged.connect(lambda current, _prev: self._emit_selection())

    def set_orders(self, orders: List[Order], pending_ids=()) -> None:
        selected = self.selected_order()
        self.model.set_orders(orders, pending_ids)
        self.select_order(selected.id if selected else None)

    def wants_sent(self) -> bool:
        """Seçili Logo durumu gönderilmiş siparişleri de gerektiriyor mu ("gönderildi" ya da "Tümü")."""
        return self.status.currentData() != STATUS_NOT_SENT

    def selected_order(self) -> Optional[Order]:
        index = self.table.currentIndex()
        return index.data(OBJECT_ROLE) if index.isValid() else None

    def select_order(self, order_id: Optional[int]) -> None:
        row = self.model.row_of(order_id) if order_id is not None else -1
        proxy_index = self.proxy.mapFromSource(self.model.index(row, 0)) if row >= 0 else None
        if proxy_index is not None and proxy_index.isValid():
            self.table.setCurrentIndex(proxy_index)
        else:
            self.table.clearSelection()
            self.table.setCurrentIndex(QModelIndex())
        self._emit_selection()

    def refresh_order(self, order_id: int) -> None:
        self.model.refresh_order(order_id)
        self.proxy.invalidateFilter()

    def set_busy(self, busy: bool) -> None:
        self.refresh_button.setEnabled(not busy)

    def _status_changed(self) -> None:
        self._filter_changed()
        self.status_changed.emit()

    def _filter_changed(self) -> None:
        self.proxy.set_search(self.search.text())
        self.proxy.set_status(self.status.currentData())
        if self.selected_order() is None:
            self._emit_selection()

    def _emit_selection(self) -> None:
        self.order_selected.emit(self.selected_order())
