from typing import List, Optional

from app.core.qt import QAbstractListModel, QModelIndex, QSortFilterProxyModel, Qt
from app.domain.models import CatalogItem
from app.ui.models.roles import OBJECT_ROLE


class CatalogListModel(QAbstractListModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._items: List[CatalogItem] = []

    def set_items(self, items: List[CatalogItem]) -> None:
        self.beginResetModel()
        self._items = list(items)
        self.endResetModel()

    def item_at(self, row: int) -> Optional[CatalogItem]:
        return self._items[row] if 0 <= row < len(self._items) else None

    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._items)

    def data(self, index, role=Qt.DisplayRole):
        item = self.item_at(index.row())
        if item is None:
            return None
        if role == OBJECT_ROLE:
            return item
        if role == Qt.DisplayRole:
            return item.name
        return None


class CatalogFilterProxy(QSortFilterProxyModel):
    """Ürün adı/kodu araması: yazılan her kelime adda veya kodda geçmeli."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._words: List[str] = []

    def set_search(self, text: str) -> None:
        self._words = text.casefold().split()
        self.invalidateFilter()

    def filterAcceptsRow(self, source_row, source_parent) -> bool:
        if not self._words:
            return True
        item = self.sourceModel().item_at(source_row)
        return item is not None and all(word in item.search_text for word in self._words)
