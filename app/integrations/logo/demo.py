"""Logo'ya erişim olmadan ekranı denemek için demo katalog ve demo bridge.

LOGO_USE_DEMO=1 ortam değişkeniyle açılır. Cari kodları Satta stub'ındaki
client_erp_id değerleriyle (120.01.001, 120.01.002, 120.01.003) uyumludur;
120.01.003'ün geçmiş siparişi yoktur.
"""
import itertools
from datetime import date
from typing import Dict, List, Optional

from app.domain.models import CatalogItem, Customer, LogoOrderResult, ShipAddress

_CUSTOMERS = [Customer(1001, "120.01.001", "Müşteri A"), Customer(1002, "120.01.002", "Müşteri B")]
_OTHER_CUSTOMERS = [Customer(1003, "120.01.003", "Müşteri C")]  # siparişi olmayan cari

# A: iki adres, B: tek adres, C: adres yok
_SHIP_ADDRESSES = {
    1001: [
        ShipAddress(12, "02", "Fabrika", date(2026, 12, 5), "Sanayi Sitesi 5. Blok, Mersin"),
        ShipAddress(11, "01", "Merkez", date(2026, 9, 2), "Atatürk Cad. No: 1, Adana"),
    ],
    1002: [ShipAddress(13, "01", "Merkez")],
}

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

    def ship_addresses(self, customer_ref: int) -> List[ShipAddress]:
        return list(_SHIP_ADDRESSES.get(customer_ref, []))

    def order_ship_ref(self, logical_ref: int) -> int:
        return DemoLogoOrderWriter.ship_refs.get(logical_ref, 0)

    def order_fiche_no(self, logical_ref: int) -> str:
        return ""

    def order_logical_ref(self, fiche_no: str) -> int:
        return 0

    def red_no_max_length(self) -> Optional[int]:
        return 51


class DemoLogoOrderWriter:
    _numbers = itertools.count(1001)
    ship_refs: Dict[int, int] = {}               # demo sipariş referansı -> sevkiyat adresi

    def test_connection(self) -> str:
        return "Demo mod: Logo bağlantısı simüle edildi."

    def create_sales_order(self, payload: dict) -> LogoOrderResult:
        number = next(self._numbers)
        customer = next(c for c in _CUSTOMERS + _OTHER_CUSTOMERS if c.code == payload["customer_code"])
        for address in _SHIP_ADDRESSES.get(customer.ref, []):
            if address.code == payload["ship_address_code"]:
                self.ship_refs[50000 + number] = address.ref
        return LogoOrderResult(fiche_no="DEMO-{:05d}".format(number), logical_ref=50000 + number)
