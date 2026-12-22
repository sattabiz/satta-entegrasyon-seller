"""Logo'ya erişim olmadan ekranı denemek için demo katalog ve demo bridge.

Ayarlardaki "Logo demo verisi" kutusuyla açılır. Cari kodları Satta stub'ındaki
customer.erp_id değerleriyle (120.01.001, 120.01.002, 120.01.003) uyumludur;
120.01.003'ün geçmiş siparişi yoktur.
"""
import itertools
from datetime import date
from typing import List, Optional

from app.domain.models import CatalogItem, Customer, LogoOrderResult

_CUSTOMERS = [Customer(1001, "120.01.001", "Müşteri A"), Customer(1002, "120.01.002", "Müşteri B")]
_OTHER_CUSTOMERS = [Customer(1003, "120.01.003", "Müşteri C")]  # siparişi olmayan cari

_ITEMS = [
    CatalogItem(1, "150.40.60", "Mavi poşet 40x60 baskılı", "ADET", 20.0, "SS-0912", date(2026, 10, 14), "308901", 1001, "Müşteri A"),
    CatalogItem(2, "120.25.00", "Shrink film 25 µm", "KG", 20.0, "SS-0847", date(2026, 9, 2), "308850", 1001, "Müşteri A"),
    CatalogItem(3, "110.20.00", "Ürün X · 200 µm", "KG", 20.0, "SS-0931", date(2026, 12, 5), "308950", 1001, "Müşteri A"),
    CatalogItem(4, "120.50.17", "Stretch film 50 cm 17 µ", "KOLI", 20.0, "SS-0801", date(2026, 8, 18), "308947", 1002, "Müşteri B"),
    CatalogItem(5, "130.18.200", "Rulo naylon 180 cm 200 µ", "RULO", 20.0, "SS-0801", date(2026, 8, 18), "308948", 1002, "Müşteri B"),
    CatalogItem(6, "160.30.40", "Baskılı torba 30x40", "ADET", 20.0),
]


class DemoCatalogRepository:
    def all_products(self) -> List[CatalogItem]:
        return list(_ITEMS)

    def past_items(self, customer_ref: int) -> List[CatalogItem]:
        return [item for item in _ITEMS if item.last_customer_ref == customer_ref]

    def ordering_customers(self) -> List[Customer]:
        return list(_CUSTOMERS)

    def customer_by_code(self, code: str) -> Optional[Customer]:
        return next((c for c in _CUSTOMERS + _OTHER_CUSTOMERS if c.code == code), None)

    def order_fiche_no(self, logical_ref: int) -> str:
        return ""

    def order_logical_ref(self, fiche_no: str) -> int:
        return 0

    def red_no_max_length(self) -> Optional[int]:
        return 51


class DemoLogoOrderWriter:
    _numbers = itertools.count(1001)

    def test_connection(self) -> str:
        return "Demo mod: Logo bağlantısı simüle edildi."

    def create_sales_order(self, payload: dict) -> LogoOrderResult:
        number = next(self._numbers)
        return LogoOrderResult(fiche_no="DEMO-{:05d}".format(number), logical_ref=50000 + number)
