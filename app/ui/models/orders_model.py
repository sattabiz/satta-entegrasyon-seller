from typing import List, Optional

from app.core.qt import QAbstractTableModel, QColor, QModelIndex, QSortFilterProxyModel, Qt
from app.domain.models import Order
from app.ui import strings
from app.ui.formatting import format_date
from app.ui.models.roles import OBJECT_ROLE
from app.ui.theme import TOKENS

S = strings.Orders

STATUS_NOT_SENT = "not_sent"
STATUS_SENT = "sent"
STATUS_ALL = "all"
STATUS_OPTIONS = ((S.STATUS_NOT_SENT, STATUS_NOT_SENT), (S.STATUS_SENT, STATUS_SENT), (S.STATUS_ALL, STATUS_ALL))


class OrdersTableModel(QAbstractTableModel):
    COLUMNS = (S.COL_ORDER_NO, S.COL_CUSTOMER, S.COL_DATE, S.COL_ITEMS, S.COL_UNMATCHED, S.COL_LOGO_ORDER)
    COL_UNMATCHED, COL_LOGO = 4, 5

    def __init__(self, parent=None):
        super().__init__(parent)
        self._orders: List[Order] = []
        self._pending_ids = set()

    def set_orders(self, orders: List[Order], pending_ids=()) -> None:
        self.beginResetModel()
        self._orders = list(orders)
        self._pending_ids = set(pending_ids)
        self.endResetModel()

    def refresh_order(self, order_id: int) -> None:
        for row, order in enumerate(self._orders):
            if order.id == order_id:
                self.dataChanged.emit(self.index(row, 0), self.index(row, len(self.COLUMNS) - 1))

    def order_at(self, row: int) -> Optional[Order]:
        return self._orders[row] if 0 <= row < len(self._orders) else None

    def row_of(self, order_id: int) -> int:
        return next((row for row, order in enumerate(self._orders) if order.id == order_id), -1)

    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._orders)

    def columnCount(self, parent=QModelIndex()) -> int:
        return len(self.COLUMNS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return self.COLUMNS[section]
        return None

    def data(self, index, role=Qt.DisplayRole):
        order = self.order_at(index.row())
        if order is None:
            return None
        column = index.column()
        if role == OBJECT_ROLE:
            return order
        if role == Qt.DisplayRole:
            return self._display(order, column)
        if role == Qt.ForegroundRole:
            if column == self.COL_UNMATCHED and order.unmatched_count:
                return QColor(TOKENS.color.danger)
            if column == self.COL_LOGO and not order.is_sent:
                return QColor(TOKENS.color.text_muted)
        return None

    def _display(self, order: Order, column: int) -> str:
        if column == 0:
            return order.order_no
        if column == 1:
            return order.customer_name
        if column == 2:
            return format_date(order.order_date)
        if column == 3:
            return str(order.item_count)
        if column == self.COL_UNMATCHED:
            return str(order.unmatched_count)
        if not order.is_sent:
            return strings.Common.DASH
        return order.logo_order_no + (S.PENDING_SUFFIX if order.id in self._pending_ids else "")


class OrdersFilterProxy(QSortFilterProxyModel):
    """Arama (sipariş no / müşteri) ve Logo durumu filtresi."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._needle = ""
        self._status = STATUS_NOT_SENT

    def set_search(self, text: str) -> None:
        self._needle = text.strip().casefold()
        self.invalidateFilter()

    def set_status(self, status: str) -> None:
        self._status = status
        self.invalidateFilter()

    def filterAcceptsRow(self, source_row, source_parent) -> bool:
        order = self.sourceModel().order_at(source_row)
        if order is None:
            return False
        if self._status == STATUS_NOT_SENT and order.is_sent:
            return False
        if self._status == STATUS_SENT and not order.is_sent:
            return False
        if self._needle:
            haystack = "{} {}".format(order.order_no, order.customer_name).casefold()
            return self._needle in haystack
        return True
