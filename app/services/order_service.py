"""Yeni Siparişler: listeleme, stok işareti, kırmızı numara ve eşleştirme.

Uzak çağrılar (fetch_orders, request_match) arka plan thread'inde çalışır ve
paylaşılan durumu değiştirmez. Sonuçlar arayüz thread'inde adopt_orders /
apply_match ile işlenir.

Katibin girdiği stok işaretleri ve kırmızı numaralar Logo'ya gönderilene kadar
Satta'ya yazılmaz (Logo siparişi oluşunca SendService yazar); liste
yenilendiğinde kaybolmasınlar diye burada taslak olarak saklanır.

Eşleştirme iki adımdır:
1. plan_match: katip kaleme katalogdan ürün seçer; yalnızca uygulamada durur.
2. send_matches: bekleyen eşleşmeler toplu olarak Satta'ya yazılır:
   satış ürünü oluştur (409 ise var olanı al) -> kalemi o ürüne bağla
   (PATCH products_proposals, seller_company_product_id). Başarılı olanlar
   apply_match_results ile kaleme işlenir; sonraki listede Satta kalemi
   eşleşmiş olarak döndürür.

Satta v2 sipariş listesi eşleşen ürünün yalnızca Logo kodunu verir; adı ve
birimi Logo kataloğundan (önbellekten) tamamlanır.
"""
import logging
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

from app.core.errors import AppError
from app.domain.models import CatalogItem, MatchResult, Order, OrderLine, SellProduct
from app.domain.send_rules import unit_warning_for
from app.integrations.satta.api import SattaSellerApi
from app.services.catalog_service import CatalogService
from app.services.pending_writebacks import PendingWritebacks

log = logging.getLogger(__name__)


@dataclass
class _Draft:
    stock_ticked: bool = False
    red_no: str = ""
    planned_item: Optional[CatalogItem] = None


# send_matches ilerleme bildirimleri: (adım, kalem id, hata metni)
STEP_PREPARED = "prepared"
STEP_SENDING = "sending"
STEP_DONE = "done"
STEP_FAILED = "failed"
Report = Callable[[Tuple[str, Optional[int], str]], None]


class OrderService:
    def __init__(
        self,
        api: SattaSellerApi,
        pending: PendingWritebacks,
        catalog: Optional[CatalogService] = None,
    ):
        self._api = api
        self._catalog = catalog
        self._pending = pending
        self._drafts: Dict[int, _Draft] = {}
        self.orders: List[Order] = []

    # --- Liste ----------------------------------------------------------------
    def fetch_orders(self, include_sent: bool = False) -> List[Order]:
        orders = self._api.list_new_orders(include_sent)
        pending = {item["order_id"]: item["logo_order_no"] for item in self._pending.all()}  # yeniden gönderimi engeller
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
                if draft.planned_item is not None and not order.is_sent and not line.is_stock:
                    line.planned_item = draft.planned_item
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
            line.planned_item = None                     # stok kalemi eşleştirilmez; bekleyen seçim kalkar
            self._draft(line).planned_item = None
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

    def plan_match(self, order: Order, line: OrderLine, item: CatalogItem) -> str:
        """Arayüz thread'inde: kaleme ürün seçer (Satta'ya henüz yazılmaz). Birim uyarısı döner."""
        self.validate_match(order, line)
        line.planned_item = item
        self._draft(line).planned_item = item
        return unit_warning_for(line, item.unit)

    def clear_plans(self, order: Order) -> int:
        """Siparişin Satta'ya gönderilmemiş eşleşmelerini kaldırır; kaldırılan sayısını döner."""
        lines = order.planned_lines
        for line in lines:
            line.planned_item = None
            self._draft(line).planned_item = None
        return len(lines)

    @staticmethod
    def planned_snapshot(order: Order) -> List[Tuple[int, CatalogItem, str]]:
        """Arayüz thread'inde: arka plana verilecek (kalem id, Logo ürünü, Satta kategorisi) listesi."""
        return [(line.id, line.planned_item, line.category_name) for line in order.planned_lines]

    def send_matches(self, snapshot: List[Tuple[int, CatalogItem, str]], report: Report) -> List[MatchResult]:
        """Arka planda: bekleyen eşleşmeleri Satta'ya yazar. Bir kalemin hatası diğerlerini durdurmaz."""
        prepared: List[Tuple[int, Optional[SellProduct], str]] = []
        for line_id, item, category in snapshot:
            product = sell_product(item, category)
            prepared.append((line_id, product, _missing_fields(product)))
        report((STEP_PREPARED, None, ""))

        results: List[MatchResult] = []
        created: Dict[str, int] = {}                     # aynı Logo ürünü birden çok kaleme seçildiyse
        for line_id, product, problem in prepared:
            report((STEP_SENDING, line_id, ""))
            if problem:
                results.append(MatchResult(line_id, error=problem))
                report((STEP_FAILED, line_id, problem))
                continue
            try:
                product_id = created.get(product.erp_id)
                if product_id is None:
                    product_id = self._api.create_sell_product(product)
                    created[product.erp_id] = product_id
                self._api.link_line(line_id, product_id)
            except Exception as exc:  # noqa: BLE001 - hata kalemin satırında gösterilir
                log.warning("Eşleşme Satta'ya yazılamadı (kalem %s): %s", line_id, exc)
                results.append(MatchResult(line_id, error=str(exc)))
                report((STEP_FAILED, line_id, str(exc)))
                continue
            log.info("Kalem %s Satta'da ürün %s (%s) ile eşleşti", line_id, product_id, product.erp_id)
            results.append(MatchResult(line_id, product_id=product_id))
            report((STEP_DONE, line_id, ""))
        return results

    def apply_match_results(self, order: Order, results: List[MatchResult]) -> None:
        """Arayüz thread'inde: başarılı eşleşmeleri kaleme işler; hatalılar beklemede kalır."""
        for result in results:
            line = order.line_by_id(result.line_id)
            if line is None or not result.ok or line.planned_item is None:
                continue
            self._draft(line).planned_item = None
            _set_matched(line, result.product_id, line.planned_item)
            line.planned_item = None

    def _draft(self, line: OrderLine) -> _Draft:
        return self._drafts.setdefault(line.id, _Draft())


def sell_product(item: CatalogItem, category_text: str) -> SellProduct:
    """Satta'ya gidecek ürün: kod, ad, birim ve KDV Logo ürününden; kategori Satta kaleminden."""
    return SellProduct(
        erp_id=item.code.strip(),
        product_name=item.name.strip(),
        unit=item.unit.strip(),
        category_text=category_text.strip(),
        tax_rate=item.vat_rate,
    )


def _missing_fields(product: SellProduct) -> str:
    missing = [name for name, value in (("Logo kodu", product.erp_id), ("ürün adı", product.product_name)) if not value]
    return "Logo ürününde {} boş; Satta'ya gönderilemez.".format(" ve ".join(missing)) if missing else ""


def _set_matched(line: OrderLine, product_id: int, item: CatalogItem) -> None:
    line.seller_company_product_id = product_id
    line.erp_id = item.code
    line.product_name = item.name
    line.product_unit = item.unit
    line.seller_unit = item.unit                 # Satta ürünü bu birimle oluşturuldu
    line.stock_ticked = False
