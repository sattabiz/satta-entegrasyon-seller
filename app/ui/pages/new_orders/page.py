"""Yeni Siparişler sayfası: panelleri bağlar, akışı yönetir.

Soldan sağa çalışılır: sipariş seç -> kalem seç -> katalogdan ürün seç.
Uzak çağrılar (Satta, Logo SQL, LogoBridge) TaskRunner ile arka planda çalışır.
"""
from typing import Optional

from app.core.qt import QSplitter, Qt, QWidget, Signal
from app.core.tasks import TaskRunner
from app.domain.models import CatalogItem, Order
from app.domain.reference_no import build_reference_no
from app.services.context import AppContext
from app.ui import strings
from app.ui.components import ask, confirm, show_error, show_info, show_warning, vbox
from app.ui.pages.new_orders.catalogue_panel import CataloguePanel
from app.ui.pages.new_orders.lines_panel import LinesPanel
from app.ui.pages.new_orders.orders_panel import OrdersPanel
from app.ui.theme import TOKENS


class NewOrdersPage(QWidget):
    status_message = Signal(str)

    def __init__(self, context: AppContext, tasks: TaskRunner, parent=None):
        super().__init__(parent)
        self.setObjectName("Canvas")
        self._ctx = context
        self._tasks = tasks
        self._customers_loaded = False

        self.orders_panel = OrdersPanel()
        self.lines_panel = LinesPanel(
            on_stock=lambda line, ticked: self._ctx.orders.set_stock_ticked(line, ticked),
            on_red_no=lambda line, red_no: self._ctx.orders.set_red_no(line, red_no),
        )
        self.catalogue = CataloguePanel()

        left = QSplitter(Qt.Vertical)
        left.addWidget(self.orders_panel)
        left.addWidget(self.lines_panel)
        left.setSizes([320, 360])
        main = QSplitter(Qt.Horizontal)
        main.addWidget(left)
        main.addWidget(self.catalogue)
        main.setSizes([800, 360])
        main.setStretchFactor(0, 1)
        vbox(self, margin=TOKENS.space.md).addWidget(main)

        self.orders_panel.refresh_requested.connect(self.refresh)
        self.orders_panel.order_selected.connect(self._order_selected)
        self.lines_panel.send_requested.connect(self._send)
        self.lines_panel.lines_edited.connect(lambda order: self.orders_panel.refresh_order(order.id))
        self.catalogue.customer_changed.connect(self._load_past_items)
        self.catalogue.all_products_needed.connect(self._load_all_products)
        self.catalogue.refresh_requested.connect(self._refresh_catalogue)
        self.catalogue.match_requested.connect(self._match)

    # --- Siparişler -------------------------------------------------------------
    def refresh(self) -> None:
        self.status_message.emit(strings.Orders.LOADING)
        self.orders_panel.set_busy(True)

        def work():
            self._ctx.sender.retry_pending()
            return self._ctx.orders.fetch_orders()

        self._tasks.run(work, self._orders_loaded, self._orders_failed)
        if not self._customers_loaded:
            self._load_customers()

    def reload_after_settings(self) -> None:
        self._customers_loaded = False
        self.catalogue.set_all_items([])
        self.catalogue.set_past_items([])
        self.refresh()

    def _orders_loaded(self, orders) -> None:
        self._ctx.orders.adopt_orders(orders)
        pending_ids = [item["order_id"] for item in self._ctx.pending.all()]
        self.orders_panel.set_orders(self._ctx.orders.orders, pending_ids)
        self.orders_panel.set_busy(False)
        self.status_message.emit(strings.Orders.LOADED.format(len(orders)))

    def _orders_failed(self, error: Exception) -> None:
        self.orders_panel.set_busy(False)
        self.status_message.emit("")
        show_error(self, error)

    def _order_selected(self, order: Optional[Order]) -> None:
        self.lines_panel.set_order(order)
        self.catalogue.preset_customer(order.client_erp_id if order else None)

    # --- Katalog ------------------------------------------------------------------
    def _load_customers(self) -> None:
        def loaded(customers):
            self._customers_loaded = True
            self.catalogue.set_customers(customers)
            order = self.orders_panel.selected_order()
            self.catalogue.preset_customer(order.client_erp_id if order else None)

        self._tasks.run(self._ctx.catalog.customers, loaded, lambda error: show_error(self, error))

    def _load_past_items(self, customer_ref: Optional[int]) -> None:
        if customer_ref is None:
            self.catalogue.set_past_items([])
            return

        def loaded(items):
            if self.catalogue.current_customer_ref() == customer_ref:
                self.catalogue.set_past_items(items)

        self._tasks.run(lambda: self._ctx.catalog.past_items(customer_ref), loaded, lambda e: show_error(self, e))

    def _load_all_products(self) -> None:
        self.status_message.emit(strings.Catalogue.LOADING)

        def loaded(items):
            self.catalogue.set_all_items(items)
            self.status_message.emit("")

        self._tasks.run(self._ctx.catalog.all_products, loaded, lambda e: show_error(self, e))

    def _refresh_catalogue(self) -> None:
        had_all = self.catalogue.has_all_items()
        self._ctx.catalog.invalidate()
        self._customers_loaded = False
        self._load_customers()
        if had_all:
            self._load_all_products()

    # --- Eşleştirme -------------------------------------------------------------
    def _match(self, item: Optional[CatalogItem]) -> None:
        M = strings.Match
        order, line = self.lines_panel.model.order, self.lines_panel.selected_line()
        if order is None or line is None:
            show_warning(self, M.NO_LINE_TITLE, M.NO_LINE_TEXT)
            return
        if item is None:
            show_warning(self, M.NO_PRODUCT_TITLE, M.NO_PRODUCT_TEXT)
            return
        try:
            self._ctx.orders.validate_match(order, line)
        except Exception as error:  # noqa: BLE001
            show_error(self, error, M.NOT_ALLOWED_TITLE)
            return

        self.catalogue.set_match_enabled(False)
        self.status_message.emit(M.MATCHING.format(line.position))

        def matched(product_id):
            warning = self._ctx.orders.apply_match(line, item, product_id)
            self.lines_panel.refresh_line(line.id)
            self.orders_panel.refresh_order(order.id)
            self.catalogue.set_match_enabled(True)
            self.status_message.emit(M.DONE.format(line.position, item.name))
            if warning:
                show_warning(self, M.UNIT_TITLE, warning)

        def failed(error):
            self.catalogue.set_match_enabled(True)
            self.status_message.emit("")
            show_error(self, error)

        self._tasks.run(lambda: self._ctx.orders.request_match(order, line, item), matched, failed)

    # --- Logo'ya Gönder ---------------------------------------------------------
    def _send(self, order: Order) -> None:
        S = strings.Send
        check = self._ctx.sender.check(order)
        if not check.can_send:
            show_warning(self, S.CANNOT_SEND_TITLE, "\n\n".join(check.errors))
            return
        if check.warnings and not ask(self, S.WARNINGS_TITLE, S.WARNINGS_TEXT.format("\n".join("• " + w for w in check.warnings))):
            return
        stock_count = len(order.lines) - len(order.logo_lines)
        reference = build_reference_no(line.red_no for line in order.logo_lines) or strings.Common.DASH
        if not confirm(self, S.CONFIRM_TITLE, S.CONFIRM_TEXT.format(order.order_no, len(order.logo_lines), stock_count, reference)):
            return

        self.lines_panel.set_busy(True)
        self.status_message.emit(S.SENDING.format(order.order_no))

        def sent(outcome):
            order.logo_order_no = outcome.logo_order_no
            self._finish_send(order)
            if outcome.satta_saved:
                show_info(self, S.DONE_TITLE, S.DONE_TEXT.format(order.order_no, outcome.logo_order_no))
            else:
                show_warning(self, S.SATTA_PENDING_TITLE, S.SATTA_PENDING_TEXT.format(outcome.logo_order_no, outcome.message))

        def failed(error):
            self.lines_panel.set_busy(False)
            self.status_message.emit("")
            show_error(self, error)

        self._tasks.run(lambda: self._ctx.sender.send(order), sent, failed)

    def _finish_send(self, order: Order) -> None:
        pending_ids = [item["order_id"] for item in self._ctx.pending.all()]
        self.orders_panel.set_orders(self._ctx.orders.orders, pending_ids)
        self.lines_panel.set_busy(False)
        self.status_message.emit("")
