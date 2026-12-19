"""Satta API'leri test ortamına çıkana kadar kullanılan sahte uygulama.

Veriler, agent-brief'teki yanıt şekliyle JSON olarak tutulur ve gerçek
mapper'lardan geçirilir; böylece mapper'lar da stub ile birlikte sınanır.
Durum, uygulama açık kaldığı sürece bellekte saklanır.
"""
import copy
import itertools
import threading
from typing import Any, Dict, List

from app.domain.models import Order, ProductUpsert
from app.integrations.satta import mappers

_SAMPLE_RESPONSE: Dict[str, Any] = {
    "orders": [
        {
            "id": 10482,
            "customer_company_name": "Müşteri A",
            "order_date": "2026-12-09",
            "client_erp_id": 1001,
            "seller_erp_order_no": None,
            "products_proposals": [
                {"products_proposal_id": 1, "name": "Ürün X · 200 µm", "amount": 1200, "unit": "kg",
                 "category_id": 7, "tax_rate": 20, "seller_company_product_id": 501, "erp_id": "110.20.00",
                 "product_name": "Ürün X · 200 µm", "product_unit": "KG", "stock_item": False},
                {"products_proposal_id": 2, "name": "Mavi poşet 40x60, baskılı", "amount": 5000, "unit": "adet",
                 "category_id": 7, "tax_rate": 20},
                {"products_proposal_id": 3, "name": "Shrink film 25 µm", "amount": 800, "unit": "kg",
                 "category_id": 7, "tax_rate": 20},
                {"products_proposal_id": 4, "name": "Stok ürünü Y", "amount": 300, "unit": "adet",
                 "category_id": 9, "tax_rate": 20, "seller_company_product_id": 610, "erp_id": "ACC-0042",
                 "product_name": "Stok ürünü Y", "product_unit": "ADET", "stock_item": True},
            ],
        },
        {
            "id": 10479,
            "customer_company_name": "Müşteri B",
            "order_date": "2026-12-09",
            "client_erp_id": 1002,
            "products_proposals": [
                {"products_proposal_id": 5, "name": "Stretch film 50 cm", "amount": 20, "unit": "koli",
                 "category_id": 7, "tax_rate": 20, "seller_company_product_id": 502, "erp_id": "120.50.17",
                 "product_name": "Stretch film 50 cm 17 µ", "product_unit": "KOLI"},
                {"products_proposal_id": 6, "name": "Rulo naylon 180 cm", "amount": 8, "unit": "rulo",
                 "category_id": 7, "tax_rate": 20, "seller_company_product_id": 503, "erp_id": "130.18.200",
                 "product_name": "Rulo naylon 180 cm 200 µ", "product_unit": "RULO"},
            ],
        },
        {
            "id": 10471,
            "customer_company_name": "Müşteri C",
            "order_date": "2026-12-08",
            "client_erp_id": None,
            "products_proposals": [
                {"products_proposal_id": 7, "name": "Gölgeleme tülü %50", "amount": 10, "unit": "rulo",
                 "category_id": 9, "tax_rate": 20, "seller_company_product_id": 611, "erp_id": "ACC-0100",
                 "product_name": "Gölgeleme tülü %50", "product_unit": "RULO", "stock_item": True},
                {"products_proposal_id": 8, "name": "Baskılı torba 30x40", "amount": 2000, "unit": "adet",
                 "category_id": 7, "tax_rate": 20},
            ],
        },
        {
            "id": 10455,
            "customer_company_name": "Müşteri A",
            "order_date": "2026-12-05",
            "client_erp_id": 1001,
            "seller_erp_order_no": "SS-0931",
            "products_proposals": [
                {"products_proposal_id": 9, "name": "Ürün X · 200 µm", "amount": 900, "unit": "kg",
                 "category_id": 7, "tax_rate": 20, "seller_company_product_id": 501, "erp_id": "110.20.00",
                 "product_name": "Ürün X · 200 µm", "product_unit": "KG", "red_no": "308950"},
            ],
        },
    ]
}


class StubSattaSellerApi:
    def __init__(self) -> None:
        self._data = copy.deepcopy(_SAMPLE_RESPONSE)
        self._products: Dict[str, Dict[str, Any]] = {}
        self._ids = itertools.count(900)
        self._lock = threading.Lock()

    def list_new_orders(self) -> List[Order]:
        with self._lock:
            return mappers.orders_from_response(copy.deepcopy(self._data))

    def find_or_create_product(self, request: ProductUpsert) -> int:
        with self._lock:
            existing = self._products.get(request.erp_id)
            if existing is None:
                existing = dict(mappers.product_upsert_body(request), id=next(self._ids))
                self._products[request.erp_id] = existing
            return mappers.product_id_from_response({"company_product": existing})

    def assign_product(self, order_id: int, line_id: int, company_product_id: int) -> None:
        with self._lock:
            product = next(p for p in self._products.values() if p["id"] == company_product_id)
            line = self._line(order_id, line_id)
            line.update(
                seller_company_product_id=company_product_id,
                erp_id=product["erp_id"],
                product_name=product["product_name"],
                product_unit=product["unit"],
            )

    def save_logo_order(self, order_id: int, logo_order_no: str, red_numbers: Dict[int, str]) -> None:
        with self._lock:
            order = self._order(order_id)
            order["seller_erp_order_no"] = logo_order_no
            for line_id, red_no in red_numbers.items():
                self._line(order_id, line_id)["red_no"] = red_no

    def _order(self, order_id: int) -> Dict[str, Any]:
        return next(order for order in self._data["orders"] if order["id"] == order_id)

    def _line(self, order_id: int, line_id: int) -> Dict[str, Any]:
        return next(
            line for line in self._order(order_id)["products_proposals"] if line["products_proposal_id"] == line_id
        )
