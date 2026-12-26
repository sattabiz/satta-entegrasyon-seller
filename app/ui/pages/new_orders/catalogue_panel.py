"""Sağ: Logo kataloğu. İki sekme (Geçmiş ürünler / Tüm ürünler) ve eşleştirme butonları.

- Listede bir ürüne tıklamak, alttaki tabloda seçili kaleme o ürünü eşler (aynı renk).
- Seçili Kalemi / Kalemleri Eşleştir: eşleşmeleri Satta'ya gönderir.
- Eşleşmeleri Kaldır: Satta'ya gönderilmemiş eşleşmeleri geri alır; yalnızca eşleşme varken görünür.
"""
from typing import Dict, List, Optional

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

    item_clicked = Signal(object)          # CatalogItem (katip tıkladı)

    def __init__(self, with_customer_filter: bool, parent=None):
        super().__init__(parent)
        layout = vbox(self, margin=TOKENS.space.lg)
        self.customer: Optional[QComboBox] = None
        if with_customer_filter:
            self.customer = QComboBox()
            self.customer_hint = label("", "hint")
            self.customer_hint.setWordWrap(True)
            self.customer_hint.hide()
            layout.addWidget(label(S.CUSTOMER))
            layout.addWidget(self.customer)
            layout.addWidget(self.customer_hint)

        self.search = SearchField(S.SEARCH_PLACEHOLDER)
        layout.addWidget(label(S.PRODUCT_NAME))
        layout.addWidget(self.search)

        self.model = CatalogListModel(self)
        self.proxy = CatalogFilterProxy(self)
        self.proxy.setSourceModel(self.model)
        self.list = configure_list(QListView())
        self.list.setModel(self.proxy)
        self.delegate = CatalogItemDelegate(self.list)
        self.list.setItemDelegate(self.delegate)
        self.count = label("", "hint")
        layout.addWidget(self.list, 1)
        layout.addWidget(self.count)

        self.search.search_changed.connect(self._apply_search)
        self.list.clicked.connect(lambda index: self.item_clicked.emit(index.data(OBJECT_ROLE)))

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
    item_picked = Signal(object)           # CatalogItem: seçili kaleme eşle
    match_requested = Signal()             # eşleşmeleri Satta'ya gönder
    clear_requested = Signal()             # gönderilmemiş eşleşmeleri kaldır
    customer_changed = Signal(object)      # müşteri LOGICALREF veya None
    all_products_needed = Signal()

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
        self.clear_button = button(S.CLEAR_MATCHES, "ghost")
        self.match_button = button(S.MATCH_ONE, "primary")
        footer.addWidget(self.clear_button)
        footer.addWidget(self.match_button, 1)
        layout.addLayout(footer)

        self.past.customer.currentIndexChanged.connect(self._customer_picked)
        self.tabs.currentChanged.connect(self._tab_changed)
        self.match_button.clicked.connect(self.match_requested.emit)
        self.clear_button.clicked.connect(self.clear_requested.emit)
        for tab in (self.past, self.all):
            tab.item_clicked.connect(self.item_picked.emit)
        self.set_match_state(0, busy=False)
        self.set_customer_enabled(False)

    def set_customer_enabled(self, enabled: bool) -> None:
        """Müşteri seçimi yalnızca bir sipariş seçiliyken açıktır."""
        self.past.customer.setEnabled(enabled)
        self.past.customer.setItemText(0, self._no_customer_text())

    def _no_customer_text(self) -> str:
        return S.CUSTOMER_NONE if self.past.customer.isEnabled() else S.CUSTOMER_NO_ORDER

    def set_customers(self, customers: List[Customer]) -> None:
        current = self.current_customer_ref()
        combo = self.past.customer
        combo.blockSignals(True)
        combo.clear()
        combo.addItem(self._no_customer_text(), None)
        for customer in customers:
            self._add_customer_item(customer)
        select_combo_data(combo, current)
        combo.blockSignals(False)

    def preset_customer(self, customer: Optional[Customer], hint: str = "") -> None:
        """Sipariş seçildiğinde Geçmiş ürünler sekmesinde siparişin carisini seçer (katip değiştirebilir).

        Cari listede yoksa (siparişi olmayan cari) listeye eklenir.
        """
        combo = self.past.customer
        combo.blockSignals(True)
        if customer is None:
            combo.setCurrentIndex(0)
        elif not select_combo_data(combo, customer.ref):
            self._add_customer_item(customer)
            select_combo_data(combo, customer.ref)
        combo.blockSignals(False)
        self.set_customer_hint(hint)
        self.customer_changed.emit(self.current_customer_ref())

    def set_customer_hint(self, text: str) -> None:
        self.past.customer_hint.setText(text)
        self.past.customer_hint.setVisible(bool(text))

    def _add_customer_item(self, customer: Customer) -> None:
        self.past.customer.addItem("{} ({})".format(customer.name, customer.code), customer.ref)

    def current_customer_ref(self) -> Optional[int]:
        return self.past.customer.currentData()

    def set_past_items(self, items: List[CatalogItem]) -> None:
        self.past.set_items(items)

    def set_all_items(self, items: List[CatalogItem]) -> None:
        self.all.set_items(items)

    def has_all_items(self) -> bool:
        return self.all.model.rowCount() > 0

    def set_match_state(self, planned_count: int, busy: bool) -> None:
        """Buton metni ve durumları: 1 eşleşme -> 'Seçili Kalemi', 2+ -> 'Seçili Kalemleri Eşleştir (n)'.

        Gönderilecek eşleşme yoksa buton kapalıdır; nedeni ipucunda yazar.
        """
        text = S.MATCH_MANY.format(planned_count) if planned_count > 1 else S.MATCH_ONE
        self.match_button.setText(text)
        self.match_button.setEnabled(planned_count > 0 and not busy)
        self.match_button.setToolTip("" if planned_count else S.MATCH_DISABLED)
        self.clear_button.setVisible(planned_count > 0)   # yalnızca eşleşme varken görünür
        self.clear_button.setEnabled(not busy)

    def set_pairing(self, active_position: Optional[int], planned: Dict[str, List[int]]) -> None:
        """Eşleşme renkleri: seçili kalemin sırası ve ürün kodu -> eşleştirildiği kalem sıraları."""
        for tab in (self.past, self.all):
            tab.delegate.set_pairing(active_position, planned)
            tab.list.viewport().update()

    def _customer_picked(self, _index: int) -> None:
        self.set_customer_hint("")
        self.customer_changed.emit(self.current_customer_ref())

    def _current_tab(self) -> CatalogueTab:
        return self.tabs.currentWidget()

    def _tab_changed(self, _index: int) -> None:
        if self._current_tab() is self.all and not self.has_all_items():
            self.all_products_needed.emit()
