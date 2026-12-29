"""Yeni Siparişler sayfası: panelleri bağlar, akışı yönetir.

Soldan sağa çalışılır: sipariş seç -> kalem seç -> katalogda ürüne tıkla (kalem
ve ürün aynı renge boyanır, sıradaki kaleme geçilir) -> "Seçili Kalem(ler)i
Eşleştir" ile eşleşmeler toplu olarak Satta'ya gönderilir -> Logo'ya Gönder açılır.
Uzak çağrılar (Satta, Logo SQL, LogoBridge) TaskRunner ile arka planda çalışır.
"""
from typing import Dict, List, Optional

from app.core.qt import QSplitter, Qt, QWidget, Signal
from app.core.tasks import TaskRunner
from app.domain.models import CatalogItem, Order, OrderLine, ShipAddress
from app.domain.logo_order import SPECIAL_CODE, join_red_numbers
from app.services import order_service as steps
from app.services import send_service as send_steps
from app.services.context import AppContext
from app.ui import strings
from app.ui.components import StepsDialog, ask, confirm, show_error, show_warning, vbox
from app.ui.components.dialogs import error_text
from app.ui.components.steps_dialog import DONE, FAILED, RUNNING
from app.ui.pages.new_orders.address_dialog import AddressDialog
from app.ui.pages.new_orders.catalogue_panel import CataloguePanel
from app.ui.pages.new_orders.lines_panel import LinesPanel
from app.ui.pages.new_orders.orders_panel import OrdersPanel
from app.ui.pages.new_orders.setup_notice import SetupNotice
from app.ui.theme import TOKENS


class NewOrdersPage(QWidget):
    status_message = Signal(str)
    settings_requested = Signal()          # kurulum şeridindeki "Ayarlara Git"

    def __init__(self, context: AppContext, tasks: TaskRunner, parent=None):
        super().__init__(parent)
        self.setObjectName("Canvas")
        self._ctx = context
        self._tasks = tasks
        self._customers_loaded = False
        self._matching = False
        self._sent_loaded = False              # eldeki liste gönderilmiş siparişleri de içeriyor mu
        self._refresh_no = 0                   # yalnızca son istenen listenin sonucu işlenir

        self.setup_notice = SetupNotice()
        self.orders_panel = OrdersPanel()
        self.lines_panel = LinesPanel(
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
        layout = vbox(self, margin=TOKENS.space.md)
        layout.addWidget(self.setup_notice)
        layout.addWidget(main, 1)

        self.setup_notice.settings_requested.connect(self.settings_requested.emit)

        self.orders_panel.refresh_requested.connect(self._refresh_requested)
        self.orders_panel.status_changed.connect(self._status_changed)
        self.orders_panel.order_selected.connect(self._order_selected)
        self.lines_panel.send_requested.connect(self._send)
        self.lines_panel.line_selected.connect(lambda _line: self._update_pairing())
        self.lines_panel.lines_edited.connect(self._lines_edited)
        self.catalogue.customer_changed.connect(self._load_past_items)
        self.catalogue.all_products_needed.connect(self._load_all_products)
        self.catalogue.item_picked.connect(self._match)
        self.catalogue.match_requested.connect(self._send_matches)
        self.catalogue.clear_requested.connect(self._clear_matches)

    # --- Siparişler -------------------------------------------------------------
    def refresh(self) -> None:
        """Siparişleri seçili Logo durumuna göre Satta'dan okur.

        Bilgileri henüz girilmemiş taraf (yeni kurulum) aranmaz; hata penceresi yerine
        kurulum şeridi gösterilir.
        """
        self.setup_notice.update_state(self._ctx.satta_ready, self._ctx.logo_ready)
        if self._ctx.logo_ready and not self._customers_loaded:
            self._load_customers()
        include_sent = self.orders_panel.wants_sent()
        self._refresh_no += 1
        refresh_no = self._refresh_no
        if not self._ctx.satta_ready:
            self._sent_loaded = False
            self._orders_loaded([])
            self.status_message.emit(strings.Setup.SATTA_STATUS)
            return
        self.status_message.emit(strings.Orders.LOADING)
        self.orders_panel.set_busy(True)

        def work():
            self._ctx.sender.retry_pending()
            return self._ctx.orders.fetch_orders(include_sent)

        def loaded(orders):
            if refresh_no == self._refresh_no:
                self._sent_loaded = include_sent
                self._orders_loaded(orders)

        def failed(error):
            if refresh_no == self._refresh_no:
                self._orders_failed(error)

        self._tasks.run(work, loaded, failed)

    def _status_changed(self) -> None:
        """Gönderilmiş siparişler yalnızca istendiğinde okunur; eldeki liste yetiyorsa filtre yeterlidir."""
        if self.orders_panel.wants_sent() and not self._sent_loaded:
            self.refresh()

    def _refresh_requested(self) -> None:
        """Yenile: siparişlerle birlikte Logo kataloğu da yeniden okunur (Logo'da açılan yeni ürünler)."""
        self._ctx.catalog.invalidate()
        self._customers_loaded = False
        had_all = self.catalogue.has_all_items()
        self.catalogue.set_all_items([])
        self.refresh()
        if had_all:
            self._load_all_products()

    def reload_after_settings(self) -> None:
        self._sent_loaded = False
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
        self.catalogue.set_customer_enabled(order is not None)
        self._preset_customer(order)

    def _preset_customer(self, order: Optional[Order]) -> None:
        """Siparişin Logo carisini bulur ve Geçmiş ürünler'de seçer.

        Önce cari koduyla (Satta client_erp_id), bulunamazsa müşteri adıyla aranır.
        """
        S = strings.Catalogue
        if order is None:
            self.catalogue.preset_customer(None)
            return
        if not self._ctx.logo_ready:
            self.catalogue.preset_customer(None, strings.Setup.LOGO_HINT)
            return
        code, name = order.customer_code, order.customer_name
        if not code and not name:
            self.catalogue.preset_customer(None, S.CUSTOMER_NO_CODE)
            return
        self.catalogue.preset_customer(None, S.CUSTOMER_SEARCHING.format(code or name))

        def found(result):
            customer, by_name = result
            current = self.orders_panel.selected_order()
            if current is None or current.id != order.id:
                return                      # katip bu arada başka siparişe geçti
            if customer is None:
                hint = S.CUSTOMER_NOT_FOUND.format(code) if code else S.CUSTOMER_NO_CODE
                self.catalogue.preset_customer(None, hint)
            else:
                self.catalogue.preset_customer(customer, S.CUSTOMER_BY_NAME if by_name else "")

        def failed(error):
            self.catalogue.set_customer_hint("")
            show_error(self, error)

        self._tasks.run(lambda: self._ctx.catalog.customer_for_order(code, name), found, failed)

    # --- Katalog ------------------------------------------------------------------
    def _load_customers(self) -> None:
        def loaded(customers):
            self._customers_loaded = True
            self.catalogue.set_customers(customers)
            self._preset_customer(self.orders_panel.selected_order())

        self._tasks.run(self._ctx.catalog.customers, loaded, lambda error: show_error(self, error))

    def _load_past_items(self, customer_ref: Optional[int]) -> None:
        if customer_ref is None:
            self.catalogue.set_past_items([])
            return

        def loaded(items):
            if self.catalogue.current_customer_ref() == customer_ref:
                self.catalogue.set_past_items(items)
                if not items:
                    self.catalogue.set_customer_hint(strings.Catalogue.CUSTOMER_NO_HISTORY)

        self._tasks.run(lambda: self._ctx.catalog.past_items(customer_ref), loaded, lambda e: show_error(self, e))

    def _load_all_products(self) -> None:
        if not self._ctx.logo_ready:
            self.status_message.emit(strings.Setup.LOGO_HINT)
            return
        self.status_message.emit(strings.Catalogue.LOADING)

        def loaded(items):
            self.catalogue.set_all_items(items)
            self.status_message.emit("")

        self._tasks.run(self._ctx.catalog.all_products, loaded, lambda e: show_error(self, e))

    def _lines_edited(self, order: Order) -> None:
        self.orders_panel.refresh_order(order.id)
        self._update_pairing()

    # --- Eşleştirme -------------------------------------------------------------
    def _match(self, item: Optional[CatalogItem]) -> None:
        """Katalogda tıklanan ürünü seçili kaleme eşler; Satta'ya henüz gitmez (_send_matches).

        Kalem seçili değilse tıklama yalnızca ürünü seçer. Satta'da zaten eşleşmiş kalem
        için önce onay istenir; onaylanırsa yeni ürün eşleşmeyi değiştirmek üzere bekler.
        """
        M = strings.Match
        order, line = self.lines_panel.model.order, self.lines_panel.selected_line()
        if order is None or item is None or order.is_sent or self._matching:
            return
        if line is None:
            self.status_message.emit(M.SELECT_LINE)
            return
        if line.is_matched and not line.is_planned and line.erp_id != item.code:
            text = M.REMATCH_TEXT.format(line.position, line.logo_product, item.name, item.code)
            if not ask(self, M.REMATCH_TITLE, text):
                return
        elif line.is_matched and not line.is_planned:
            self.status_message.emit(M.ALREADY_MATCHED.format(line.position, item.name))
            return
        try:
            warning = self._ctx.orders.plan_match(order, line, item)
        except Exception as error:  # noqa: BLE001
            show_error(self, error, M.NOT_ALLOWED_TITLE)
            return
        self.lines_panel.refresh_line(line.id)
        self.orders_panel.refresh_order(order.id)
        self.status_message.emit(M.PLANNED.format(line.position, item.name))
        if warning:
            show_warning(self, M.UNIT_TITLE, warning)
        self._select_next_unmatched(order, line)
        self._update_pairing()

    def _select_next_unmatched(self, order: Order, after: OrderLine) -> None:
        """Sıradaki eşleşmemiş kaleme geçer; o kalem kendi rengini alır."""
        waiting = [line for line in order.lines if line.needs_match and not line.is_planned]
        following = [line for line in waiting if line.position > after.position] or waiting
        if following:
            self.lines_panel.select_line(following[0].id)

    def _clear_matches(self) -> None:
        order = self.lines_panel.model.order
        if order is None:
            return
        count = self._ctx.orders.clear_plans(order)
        self.lines_panel.refresh_all()
        self.orders_panel.refresh_order(order.id)
        self.status_message.emit(strings.Match.CLEARED.format(count))
        self._update_pairing()

    def _update_pairing(self) -> None:
        """Katalogdaki renkleri alttaki tabloya uydurur: seçili kalem ve bekleyen eşleşmeler."""
        order, line = self.lines_panel.model.order, self.lines_panel.selected_line()
        active = line.position if line is not None and self.lines_panel.model.pair_color(line) else None
        planned: Dict[str, List[int]] = {}
        for planned_line in order.planned_lines if order else []:
            planned.setdefault(planned_line.planned_item.code, []).append(planned_line.position)
        self.catalogue.set_pairing(active, planned)
        self.catalogue.set_match_state(len(order.planned_lines) if order else 0, self._matching)

    def _send_matches(self) -> None:
        """Bekleyen eşleşmeleri ilerleme penceresiyle Satta'ya gönderir."""
        T = strings.MatchSend
        order = self.lines_panel.model.order
        snapshot = self._ctx.orders.planned_snapshot(order) if order else []
        if not snapshot:
            show_warning(self, strings.Match.NOTHING_TITLE, strings.Match.NOTHING_TEXT)
            return
        dialog = StepsDialog(T.TITLE, self)
        dialog.add_step(steps.STEP_PREPARED, T.STEP_PREPARE)
        dialog.add_step(steps.STEP_SENDING, T.STEP_SEND)
        for line in order.planned_lines:
            dialog.add_step(line.id, T.ROW.format(line.position, line.planned_item.name, line.planned_item.code), indent=True)
        dialog.set_state(steps.STEP_PREPARED, RUNNING)
        self._matching = True
        self.lines_panel.set_busy(True)
        self._update_pairing()
        dialog.open()

        def progress(event):
            step, line_id, error = event
            if step == steps.STEP_PREPARED:
                dialog.set_state(steps.STEP_PREPARED, DONE)
                dialog.set_state(steps.STEP_SENDING, RUNNING)
            elif step == steps.STEP_SENDING:
                dialog.set_state(line_id, RUNNING)
            elif step == steps.STEP_DONE:
                dialog.set_state(line_id, DONE)
            elif step == steps.STEP_FAILED:
                dialog.set_state(line_id, FAILED, error)

        def finished(results):
            self._ctx.orders.apply_match_results(order, results)
            failed_count = sum(1 for result in results if not result.ok)
            dialog.set_state(steps.STEP_SENDING, FAILED if failed_count else DONE)
            if failed_count:
                dialog.finish(False, T.PARTIAL.format(failed_count), T.CLOSE)
            else:
                dialog.finish(True, T.DONE, T.CLOSE)
            self._after_matches_sent(order)
            self.status_message.emit(T.STATUS_DONE.format(len(results) - failed_count))

        def failed(error):
            for key in (steps.STEP_PREPARED, steps.STEP_SENDING):
                if dialog.state(key) == RUNNING:
                    dialog.set_state(key, FAILED, error_text(error))
            dialog.finish(False, T.FAILED, T.CLOSE)
            self._after_matches_sent(order)

        self._tasks.run(
            lambda report: self._ctx.orders.send_matches(snapshot, report), finished, failed, on_progress=progress
        )

    def _after_matches_sent(self, order: Order) -> None:
        self._matching = False
        self.lines_panel.set_busy(False)
        self.lines_panel.refresh_all()
        self.orders_panel.refresh_order(order.id)
        self._update_pairing()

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
        red_numbers = join_red_numbers(line.red_no for line in order.logo_lines) or strings.Common.DASH
        text = S.CONFIRM_TEXT.format(order.order_no, len(order.logo_lines), stock_count, SPECIAL_CODE, red_numbers)
        if not confirm(self, S.CONFIRM_TITLE, text):
            return

        self.lines_panel.set_busy(True)
        self.status_message.emit(S.ADDRESS_LOADING)

        def cancelled():
            self.lines_panel.set_busy(False)
            self.status_message.emit(S.ADDRESS_CANCELLED.format(order.order_no))

        def loaded(addresses):
            """Adres her siparişte katibe seçtirilir; carinin hiç adresi yoksa adressiz gönderim sorulur."""
            address = None
            if addresses:
                address = AddressDialog.pick(self, S.ADDRESS_TEXT.format(order.order_no, order.customer_name), addresses)
                if address is None:
                    return cancelled()
            elif not ask(self, S.ADDRESS_NONE_TITLE, S.ADDRESS_NONE_TEXT.format(order.customer_name)):
                return cancelled()
            self._send_to_logo(order, address)

        def failed(error):
            self.lines_panel.set_busy(False)
            self.status_message.emit("")
            show_error(self, error)

        self._tasks.run(lambda: self._ctx.sender.ship_addresses(order), loaded, failed)

    def _send_to_logo(self, order: Order, address: Optional[ShipAddress]) -> None:
        S = strings.Send
        dialog = self._send_dialog(order)
        self.lines_panel.set_busy(True)
        self.status_message.emit(S.SENDING.format(order.order_no))
        dialog.open()

        def progress(event):
            key, state, detail = event
            dialog.set_state(key, state, detail)

        def sent(outcome):
            order.logo_order_no = outcome.logo_order_no
            self._finish_send(order)
            if outcome.satta_saved:
                text = S.DONE_TEXT.format(order.order_no, outcome.logical_ref, outcome.fiche_no or "-")
            else:
                text = S.SATTA_PENDING_TEXT.format(outcome.logical_ref)
            if outcome.notice:                     # pencere açık kalır ki katip okuyabilsin
                text += "\n\n" + outcome.notice
            dialog.finish(outcome.satta_saved and not outcome.notice, text, S.CLOSE)

        def failed(error):
            self.lines_panel.set_busy(False)
            self.status_message.emit("")
            created = self._ctx.pending.logo_order_no(order.id)
            if created:  # Logo siparişi oluştu ama referansı okunamadı: tekrar gönderilmesin
                order.logo_order_no = created
                self._finish_send(order)
            dialog.finish(False, S.FAILED_AFTER_LOGO if created else S.FAILED, S.CLOSE)

        self._tasks.run(lambda report: self._ctx.sender.send(order, report, address), sent, failed, on_progress=progress)

    def _send_dialog(self, order: Order) -> StepsDialog:
        S = strings.Send
        dialog = StepsDialog(S.STEPS_TITLE.format(order.order_no), self)
        dialog.add_step(send_steps.STEP_CHECK_SATTA, S.STEP_CHECK_SATTA)
        dialog.add_step(send_steps.STEP_CHECK_LOGO, S.STEP_CHECK_LOGO)
        dialog.add_step(send_steps.STEP_LOGO_ORDER, S.STEP_LOGO_ORDER.format(len(order.logo_lines)))
        dialog.add_step(send_steps.STEP_RED_NOS, S.STEP_RED_NOS)
        for line in order.logo_lines:
            if line.red_no.strip():
                dialog.add_step(send_steps.red_no_step(line.id), S.RED_NO_ROW.format(line.position, line.red_no.strip()), indent=True)
        dialog.add_step(send_steps.STEP_ORDER_REF, S.STEP_ORDER_REF)
        return dialog

    def _finish_send(self, order: Order) -> None:
        pending_ids = [item["order_id"] for item in self._ctx.pending.all()]
        self.orders_panel.set_orders(self._ctx.orders.orders, pending_ids)
        self.lines_panel.set_busy(False)
        self.status_message.emit("")
