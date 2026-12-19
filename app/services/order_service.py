"""Yeni Siparişler: listeleme, stok işareti, kırmızı numara ve eşleştirme.

Uzak çağrılar (fetch_orders, request_match) arka plan thread'inde çalışır ve
paylaşılan durumu değiştirmez. Sonuçlar arayüz thread'inde adopt_orders /
apply_match ile işlenir.

Katibin girdiği stok işaretleri ve kırmızı numaralar Logo'ya gönderilene kadar
Satta'da tutulmaz (agent-brief, API #4); liste yenilendiğinde kaybolmasınlar
diye burada taslak olarak saklanır.

Satta v2 sipariş listesi eşleşen ürünün yalnızca Logo kodunu verir; adı ve
birimi Logo kataloğundan (önbellekten) tamamlanır.
"""
import logging
from dataclasses import dataclass
from typing import Dict, List, Optional

from app.config.schema import TAX_SOURCE_LOGO_ITEM, PpmRules
from app.core.errors import AppError
from app.domain.models import CatalogItem, Order, OrderLine, ProductUpsert
from app.domain.send_rules import unit_warning
from app.integrations.satta.api import SattaSellerApi
from app.services.catalog_service import CatalogService
from app.services.pending_writebacks import PendingWritebacks

log = logging.getLogger(__name__)


@dataclass
class _Draft:
    stock_ticked: bool = False
    red_no: str = ""


class OrderService:
    def __init__(
        self,
        api: SattaSellerApi,
        rules: PpmRules,
        pending: PendingWritebacks,
        catalog: Optional[CatalogService] = None,
    ):
        self._api = api
        self._catalog = catalog
        self._rules = rules
        self._pending = pending
        self._drafts: Dict[int, _Draft] = {}
        self.orders: List[Order] = []

    # --- Liste ----------------------------------------------------------------
    def fetch_orders(self) -> List[Order]:
        orders = self._api.list_new_orders()
        pending = {item["order_id"]: item["logo_order_no"] for item in self._pending.all()}
        for order in orders:
            if not order.is_sent and order.id in pending:
                order.logo_order_no = pending[order.id]
        self._fill_products_from_catalog(orders)
        return orders

    def _fill_products_from_catalog(self, orders: List[Order]) -> None:
        """Eşleşmiş kalemlerde eksik ürün adı/birimini Logo kataloğundan doldurur."""
        missing = [
            line
            for order in orders
            for line in order.lines
            if line.is_matched and line.erp_id and not (line.product_name and line.product_unit)
        ]
        if not missing or self._catalog is None:
            return
        try:
            items = {item.code: item for item in self._catalog.all_products()}
        except AppError as exc:  # Logo SQL ayarlı değilse siparişler yine listelenir
            log.warning("Ürün adı/birimi Logo kataloğundan alınamadı: %s", exc)
            return
        for line in missing:
            item = items.get(line.erp_id)
            if item is not None:
                line.product_name = line.product_name or item.name
                line.product_unit = line.product_unit or item.unit

    def adopt_orders(self, orders: List[Order]) -> None:
        for order in orders:
            for line in order.lines:
                draft = self._drafts.get(line.id)
                if draft is None:
                    continue
                if line.stock_editable:
                    line.stock_ticked = draft.stock_ticked
                if not line.red_no:
                    line.red_no = draft.red_no
        self.orders = orders

    def order(self, order_id: int) -> Optional[Order]:
        return next((order for order in self.orders if order.id == order_id), None)

    # --- Kalem düzenleme ------------------------------------------------------
    def set_stock_ticked(self, line: OrderLine, ticked: bool) -> bool:
        if not line.stock_editable:
            return False
        line.stock_ticked = ticked
        if ticked:
            line.red_no = ""
        self._draft(line).stock_ticked = ticked
        self._draft(line).red_no = line.red_no
        return True

    def set_red_no(self, line: OrderLine, red_no: str) -> bool:
        if line.is_stock:
            return False
        line.red_no = red_no.strip()
        self._draft(line).red_no = line.red_no
        return True

    # --- Eşleştirme -----------------------------------------------------------
    def validate_match(self, order: Order, line: OrderLine) -> None:
        if order.is_sent:
            raise AppError("Bu sipariş Logo'ya gönderilmiş; kalemleri değiştirilemez.")
        if line.is_stock:
            raise AppError("Stok kalemleri eşleştirilmez ve Logo'ya gönderilmez.")

    def request_match(self, order: Order, line: OrderLine, item: CatalogItem) -> int:
        """Arka planda: find-or-create + kaleme atama. company_product id döner."""
        tax_rate = item.vat_rate if self._rules.tax_rate_source == TAX_SOURCE_LOGO_ITEM else line.tax_rate
        product_id = self._api.find_or_create_product(
            ProductUpsert(
                erp_id=item.code,
                product_name=item.name,
                unit=item.unit,
                category_id=line.category_id,
                tax_rate=tax_rate,
            )
        )
        self._api.assign_product(order.id, line.id, product_id)
        return product_id

    @staticmethod
    def apply_match(line: OrderLine, item: CatalogItem, company_product_id: int) -> str:
        """Arayüz thread'inde: kalemi günceller, birim uyarısı varsa döndürür."""
        line.seller_company_product_id = company_product_id
        line.erp_id = item.code
        line.product_name = item.name
        line.product_unit = item.unit
        line.stock_ticked = False
        return unit_warning(line)

    def _draft(self, line: OrderLine) -> _Draft:
        return self._drafts.setdefault(line.id, _Draft())
