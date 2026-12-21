from typing import Callable, Optional

from app.core.qt import QAbstractTableModel, QColor, QModelIndex, Qt
from app.domain.models import Order, OrderLine
from app.ui import strings
from app.ui.formatting import format_quantity
from app.ui.delegates.painting import pair_color
from app.ui.models.roles import OBJECT_ROLE, PAIR_COLOR_ROLE
from app.ui.theme import TOKENS

S = strings.Lines


class LinesTableModel(QAbstractTableModel):
    """Seçili siparişin kalemleri. Stok kutusu ve kırmızı no düzenlenebilir.

    Düzenlemeler servis fonksiyonlarına (on_stock / on_red_no) iletilir; kural
    kontrolleri (hangi kalem düzenlenebilir) domain modelindedir.

    Eşleşme rengi (PAIR_COLOR_ROLE): seçili kalem ve katalogdan ürün seçilmiş
    (Satta'ya henüz gönderilmemiş) kalemler kendi renklerini alır.
    """

    COLUMNS = (S.COL_ITEM, S.COL_PRODUCT, S.COL_QTY, S.COL_STOCK, S.COL_RED_NO)
    COL_PRODUCT, COL_QTY, COL_STOCK, COL_RED_NO = 1, 2, 3, 4

    def __init__(
        self,
        on_stock: Callable[[OrderLine, bool], bool],
        on_red_no: Callable[[OrderLine, str], bool],
        parent=None,
    ):
        super().__init__(parent)
        self._order: Optional[Order] = None
        self._on_stock = on_stock
        self._on_red_no = on_red_no
        self._current_line_id: Optional[int] = None

    def set_order(self, order: Optional[Order]) -> None:
        self.beginResetModel()
        self._order = order
        self._current_line_id = None
        self.endResetModel()

    def set_current_line(self, line_id: Optional[int]) -> None:
        previous, self._current_line_id = self._current_line_id, line_id
        for changed in {previous, line_id} - {None}:
            self.refresh_line(changed)

    def pair_color(self, line: OrderLine):
        if self._order is None or self._order.is_sent or line.is_stock:
            return None
        if line.is_planned or line.id == self._current_line_id:
            return pair_color(line.position)
        return None

    @property
    def order(self) -> Optional[Order]:
        return self._order

    def line_at(self, row: int) -> Optional[OrderLine]:
        lines = self._order.lines if self._order else []
        return lines[row] if 0 <= row < len(lines) else None

    def refresh_line(self, line_id: int) -> None:
        lines = self._order.lines if self._order else []
        for row, line in enumerate(lines):
            if line.id == line_id:
                self.dataChanged.emit(self.index(row, 0), self.index(row, len(self.COLUMNS) - 1))

    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() or not self._order else len(self._order.lines)

    def columnCount(self, parent=QModelIndex()) -> int:
        return len(self.COLUMNS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return self.COLUMNS[section]
        return None

    def flags(self, index):
        base = Qt.ItemIsEnabled | Qt.ItemIsSelectable
        line = self.line_at(index.row())
        if line is None or self._order is None or self._order.is_sent:
            return base
        if index.column() == self.COL_STOCK and line.stock_editable:
            return base | Qt.ItemIsUserCheckable
        if index.column() == self.COL_RED_NO and not line.is_stock:
            return base | Qt.ItemIsEditable
        return base

    def data(self, index, role=Qt.DisplayRole):
        line = self.line_at(index.row())
        if line is None:
            return None
        column = index.column()
        if role == OBJECT_ROLE:
            return line
        if role == PAIR_COLOR_ROLE:
            return self.pair_color(line)
        if role == Qt.CheckStateRole and column == self.COL_STOCK:
            return Qt.Checked if line.is_stock else Qt.Unchecked
        if role in (Qt.DisplayRole, Qt.EditRole):
            return self._display(line, column, role)
        if role == Qt.ForegroundRole and column == self.COL_RED_NO and line.is_stock:
            return QColor(TOKENS.color.text_muted)
        if role == Qt.TextAlignmentRole and column == self.COL_STOCK:
            return int(Qt.AlignCenter)
        return None

    def setData(self, index, value, role=Qt.EditRole) -> bool:
        line = self.line_at(index.row())
        if line is None:
            return False
        if role == Qt.CheckStateRole and index.column() == self.COL_STOCK:
            changed = self._on_stock(line, _is_checked(value))
        elif role == Qt.EditRole and index.column() == self.COL_RED_NO:
            changed = self._on_red_no(line, str(value or ""))
        else:
            return False
        if changed:
            self.dataChanged.emit(self.index(index.row(), 0), self.index(index.row(), len(self.COLUMNS) - 1))
        return changed

    def _display(self, line: OrderLine, column: int, role) -> str:
        if column == 0:
            return str(line.position)
        if column == self.COL_PRODUCT:
            return line.display_product
        if column == self.COL_QTY:
            return format_quantity(line.amount, line.unit)
        if column == self.COL_RED_NO:
            if line.is_stock:
                return "" if role == Qt.EditRole else S.STOCK_PLACEHOLDER
            return line.red_no
        return ""


def _is_checked(value) -> bool:
    """PySide2 int, PySide6 Qt.CheckState gönderir."""
    try:
        return int(value) == int(Qt.Checked)
    except TypeError:
        return value == Qt.Checked
