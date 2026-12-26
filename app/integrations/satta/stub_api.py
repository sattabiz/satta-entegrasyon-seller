"""Satta API'leri test ortamına çıkana kadar kullanılan sahte uygulama.

Veriler, GET /api/v2/seller_order_list_by_state yanıt şekliyle JSON olarak
tutulur ve gerçek mapper'lardan geçirilir; böylece mapper'lar da stub ile
birlikte sınanır. "stock_item" v2 yanıtında yok; demo akışı çalışsın diye
burada duruyor. client_erp_id Logo demo carilerinin kodlarıdır.
Durum, uygulama açık kaldığı sürece bellekte saklanır.
"""
import copy
import itertools
import threading
from typing import Any, Dict, List, Optional

from app.core.errors import AppError
from app.domain.models import Order, SellProduct
from app.integrations.satta import mappers

_CATEGORIES = {7: "Ambalaj", 9: "Tarım Örtüleri"}


def _line(line_id: int, name: str, amount: float, unit: str, category_id: int,
          seller_product: Optional[Dict[str, Any]] = None, **extra: Any) -> Dict[str, Any]:
    """Gerçek v2 kalem şekli: product (müşteri ürünü) + seller_company_product (eşleşme ya da null)."""
    line = {
        "id": line_id,
        "status": "accepted",
        "price": 0.0,
        "amount": amount,
        "tax_rate": None,
        "description": "",
        "mrp_ref_no": None,
        "seller_company_product_id": seller_product["id"] if seller_product else None,
        "currency_code": "TRY",
        "product": {"id": 70000 + line_id, "name": name, "description": "", "unit": unit,
                    "category_id": category_id, "category_name": _CATEGORIES.get(category_id, ""), "tax_rate": 20},
        "seller_company_product": seller_product,
    }
    line.update(extra)
    return line


def _seller_product(product_id: int, erp_id: str, name: str, unit: str, stock_item: bool = False) -> Dict[str, Any]:
    # "stock_item" v2'de yok; demo akışı için.
    return {"id": product_id, "erp_id": erp_id, "erp_code": "", "product_name": name, "unit": unit,
            "stock_item": stock_item}


_SAMPLE_RESPONSE: Dict[str, Any] = {
    "orders": [
        {
            "id": 10482,
            "customer": {"id": 3001, "name": "Müşteri A", "tax_id": "1234567001"},
            "client_erp_id": "120.01.001",
            "state": "order_approved",
            "order_date": "2026-12-09T10:00:00.000+03:00",
            "seller_erp_order_no": None,
            "products_proposals": [
                _line(1, "Ürün X · 200 µm", 1200, "kg", 7, _seller_product(501, "110.20.00", "Ürün X · 200 µm", "kg")),
                _line(2, "Mavi poşet 40x60, baskılı", 5000, "adet", 7),
                _line(3, "Shrink film 25 µm", 800, "kg", 7),
                _line(4, "Stok ürünü Y", 300, "adet", 9, _seller_product(610, "ACC-0042", "Stok ürünü Y", "adet", True)),
            ],
        },
        {
            "id": 10479,
            "customer": {"id": 3002, "name": "Müşteri B", "tax_id": "1234567002"},
            "client_erp_id": "120.01.002",
            "state": "order_approved",
            "order_date": "2026-12-09T09:00:00.000+03:00",
            "seller_erp_order_no": None,
            "products_proposals": [
                _line(5, "Stretch film 50 cm", 20, "koli", 7, _seller_product(502, "120.50.17", "Stretch film 50 cm", "koli")),
                _line(6, "Rulo naylon 180 cm", 8, "rulo", 7, _seller_product(503, "130.18.200", "Rulo naylon 180 cm", "rulo")),
            ],
        },
        {
            "id": 10471,
            "customer": {"id": 3003, "name": "Müşteri C", "tax_id": "1234567003"},
            "client_erp_id": None,
            "state": "order_approved",
            "order_date": "2026-12-08T15:00:00.000+03:00",
            "seller_erp_order_no": None,
            "products_proposals": [
                _line(7, "Gölgeleme tülü %50", 10, "rulo", 9, _seller_product(611, "ACC-0100", "Gölgeleme tülü %50", "rulo", True)),
                _line(8, "Baskılı torba 30x40", 2000, "adet", 7),
            ],
        },
        {
            "id": 10455,
            "customer": {"id": 3001, "name": "Müşteri A", "tax_id": "1234567001"},
            "client_erp_id": "120.01.001",
            "state": "order_approved",
            "order_date": "2026-12-05T11:00:00.000+03:00",
            "seller_erp_order_no": "SS-0931",
            "products_proposals": [
                _line(9, "Ürün X · 200 µm", 900, "kg", 7, _seller_product(501, "110.20.00", "Ürün X · 200 µm", "kg"),
                      mrp_ref_no="308950"),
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

    def list_new_orders(self, include_sent: bool = False) -> List[Order]:
        """include_all gibi: False ise Logo sipariş no'su kaydedilmiş siparişler gelmez."""
        with self._lock:
            orders = [order for order in self._data["orders"] if include_sent or not order.get("seller_erp_order_no")]
            payload = {
                "pagination": {"page": 1, "per_page": 100, "total_pages": 1, "total_count": len(orders)},
                "orders": copy.deepcopy(orders),
            }
        return mappers.orders_from_response(payload)

    def create_sell_product(self, product: SellProduct) -> int:
        """Gerçek API gibi: erp_id varsa 409 ve mevcut ürün, yoksa 201 ve yeni ürün."""
        with self._lock:
            existing = self._products.get(product.erp_id)
            if existing is None:
                existing = dict(mappers.sell_product_body(product)["company_product"], id=next(self._ids), side="sell")
                self._products[product.erp_id] = existing
            payload = {"company_product": copy.deepcopy(existing)}
        return mappers.sell_product_id_from_response(payload, "stub")

    def link_line(self, line_id: int, product_id: int) -> None:
        """Gerçek API gibi: kalemi ürüne bağlar; başka ürüne bağlıysa değiştirmez (422)."""
        with self._lock:
            product = next(p for p in self._products.values() if p["id"] == product_id)
            line = next(
                line for order in self._data["orders"] for line in order["products_proposals"] if line["id"] == line_id
            )
            current = line.get("seller_company_product_id")
            if current not in (None, product_id):
                raise AppError("Kalem {} başka bir ürüne ({}) bağlı; değiştirilemez.".format(line_id, current))
            line["seller_company_product_id"] = product_id
            line["seller_company_product"] = _seller_product(
                product_id, product["erp_id"], product["product_name"], product["unit"]
            )
            payload = {"products_proposal": copy.deepcopy(line)}
        mappers.check_line_linked(payload, product_id, "stub")

    def save_red_no(self, line_id: int, red_no: str) -> None:
        with self._lock:
            line = self._find_line(line_id)
            line["mrp_ref_no"] = red_no
            payload = {"products_proposal": copy.deepcopy(line)}
        mappers.check_red_no_saved(payload, red_no, "stub")

    def save_logo_order_ref(self, order_id: int, logo_ref: str) -> None:
        with self._lock:
            order = self._order(order_id)
            order["seller_erp_order_no"] = logo_ref
            payload = {"order": copy.deepcopy(order)}
        mappers.check_order_ref_saved(payload, logo_ref, "stub")

    def _order(self, order_id: int) -> Dict[str, Any]:
        return next(order for order in self._data["orders"] if order["id"] == order_id)

    def _find_line(self, line_id: int) -> Dict[str, Any]:
        return next(
            line for order in self._data["orders"] for line in order["products_proposals"] if line["id"] == line_id
        )
