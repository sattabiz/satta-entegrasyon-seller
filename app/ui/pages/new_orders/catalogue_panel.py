"""Sağ: Logo kataloğu. İki sekme (Geçmiş ürünler / Tüm ürünler) ve eşleştirme butonu."""
from typing import Callable, List, Optional

from app.core.qt import QComboBox, QFrame, QListView, QTabWidget, Signal
from app.domain.models import CatalogItem, Customer
from app.ui import strings
from app.ui.components import SearchField, button, configure_list, hbox, label, vbox
from app.ui.components.inputs import select_combo_data
from app.ui.delegates.catalog_item import CatalogItemDelegate
from app.ui.models.catalog_model import CatalogFilterProxy, CatalogListModel
from app.ui.models.roles import OBJECT_ROLE
from app.ui.theme import TOKENS

S = strings.Catalogue


class CatalogueTab(QFrame):
    """Tek sekme: (isteğe bağlı müşteri seçimi) + ürün adı araması + liste."""

    item_activated = Signal(object)        # CatalogItem (çift tık)

    def __init__(self, with_customer_filter: bool, parent=None):
        super().__init__(parent)
        layout = vbox(self, margin=TOKENS.space.lg)
        self.customer: Optional[QComboBox] = None
        if with_customer_filter:
            self.customer = QComboBox()
            layout.addWidget(label(S.CUSTOMER))
            layout.addWidget(self.customer)

        self.search = SearchField(S.SEARCH_PLACEHOLDER)
        layout.addWidget(label(S.PRODUCT_NAME))
        layout.addWidget(self.search)

        self.model = CatalogListModel(self)
        self.proxy = CatalogFilterProxy(self)
        self.proxy.setSourceModel(self.model)
        self.list = configure_list(QListView())
        self.list.setModel(self.proxy)
        self.list.setItemDelegate(CatalogItemDelegate(self.list))
        self.count = label("", "hint")
        layout.addWidget(self.list, 1)
        layout.addWidget(self.count)

        self.search.search_changed.connect(self._apply_search)
        self.list.doubleClicked.connect(lambda index: self.item_activated.emit(index.data(OBJECT_ROLE)))

    def set_items(self, items: List[CatalogItem]) -> None:
        self.model.set_items(items)
        self._update_count()

    def selected_item(self) -> Optional[CatalogItem]:
        index = self.list.currentIndex()
        return index.data(OBJECT_ROLE) if index.isValid() else None

    def _apply_search(self, text: str) -> None:
        self.proxy.set_search(text)
        self._update_count()

    def _update_count(self) -> None:
        self.count.setText(S.COUNT.format(self.proxy.rowCount()))


class CataloguePanel(QFrame):
    match_requested = Signal(object)       # CatalogItem
    customer_changed = Signal(object)      # müşteri LOGICALREF veya None
    all_products_needed = Signal()
    refresh_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setProperty("role", "panel")
        layout = vbox(self, margin=0, spacing=0)

        self.tabs = QTabWidget()
        self.past = CatalogueTab(with_customer_filter=True)
        self.all = CatalogueTab(with_customer_filter=False)
        self.tabs.addTab(self.past, S.TAB_PAST)
        self.tabs.addTab(self.all, S.TAB_ALL)
        layout.addWidget(self.tabs, 1)

        footer = hbox(margin=TOKENS.space.lg)
        self.refresh_button = button(S.REFRESH, "ghost")
        self.match_button = button(S.MATCH, "primary")
        footer.addWidget(self.refresh_button)
        footer.addWidget(self.match_button, 1)
        layout.addLayout(footer)

        self.past.customer.currentIndexChanged.connect(lambda _i: self.customer_changed.emit(self.current_customer_ref()))
        self.tabs.currentChanged.connect(self._tab_changed)
        self.match_button.clicked.connect(self._request_match)
        self.refresh_button.clicked.connect(self.refresh_requested.emit)
        for tab in (self.past, self.all):
            tab.item_activated.connect(self.match_requested.emit)

    def set_customers(self, customers: List[Customer]) -> None:
        current = self.current_customer_ref()
        combo = self.past.customer
        combo.blockSignals(True)
        combo.clear()
        combo.addItem(S.CUSTOMER_NONE, None)
        for customer in customers:
            combo.addItem("{} ({})".format(customer.name, customer.code), customer.ref)
        select_combo_data(combo, current)
        combo.blockSignals(False)

    def preset_customer(self, customer_ref: Optional[int]) -> None:
        """Sipariş seçildiğinde müşteri filtresini client_erp_id'ye ayarlar (katip değiştirebilir)."""
        if not select_combo_data(self.past.customer, customer_ref):
            self.past.customer.setCurrentIndex(0)
        self.customer_changed.emit(self.current_customer_ref())

    def current_customer_ref(self) -> Optional[int]:
        return self.past.customer.currentData()

    def set_past_items(self, items: List[CatalogItem]) -> None:
        self.past.set_items(items)

    def set_all_items(self, items: List[CatalogItem]) -> None:
        self.all.set_items(items)

    def has_all_items(self) -> bool:
        return self.all.model.rowCount() > 0

    def set_match_enabled(self, enabled: bool) -> None:
        self.match_button.setEnabled(enabled)

    def _current_tab(self) -> CatalogueTab:
        return self.tabs.currentWidget()

    def _request_match(self) -> None:
        self.match_requested.emit(self._current_tab().selected_item())

    def _tab_changed(self, _index: int) -> None:
        if self._current_tab() is self.all and not self.has_all_items():
            self.all_products_needed.emit()
