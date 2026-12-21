"""Satta JSON <-> uygulama modelleri: TEK MERKEZ.

Satta'daki alan adları sadece bu dosyada geçer. API dokümanı geldiğinde alan
adları ve gövde şekilleri burada güncellenir; ekranlar ve servisler etkilenmez.
Sipariş listesi: GET /api/v2/seller_order_list_by_state dokümanına göre.
Diğer şekiller agent-brief'teki "Satta API" tablosuna göre (satta-ruby#148-#150).

Kalem şekli (gerçek v2 yanıtı):
  products_proposals[].id                         -> kalem kimliği
  products_proposals[].product{name,unit,...}     -> müşterinin istediği ürün (KPT metni)
  products_proposals[].seller_company_product     -> eşleşen satıcı ürünü; eşleşmemişse null
      {id, erp_id, erp_code, product_name, unit}
Eşleşen ürünün Logo birimi ve stok bilgisi gelmez; birim Logo kataloğundan
tamamlanır (OrderService.fetch_orders).
"""
from datetime import date, datetime
from typing import Any, Dict, Iterable, List, Optional

from app.domain.models import Order, OrderLine, ProductUpsert
from app.integrations.satta.errors import SattaDataError

# --- Yanıt kapları -----------------------------------------------------------
ORDER_LIST_KEYS = ("orders", "data", "result")
# Gerçek yanıtta "products_proposals", dokümanda "products": ikisi de okunur.
LINE_LIST_KEYS = ("products_proposals", "products", "lines")
ORDER_ID_KEYS = ("id",)
LINE_ID_KEYS = ("products_proposal_id", "id")
PRODUCT_ID_KEYS = ("company_product_id", "id")
LINE_PRODUCT_KEY = "product"                     # müşterinin istediği ürün
LINE_SELLER_PRODUCT_KEY = "seller_company_product"  # eşleşen satıcı ürünü (yoksa null)


def orders_from_response(payload: Any) -> List[Order]:
    if isinstance(payload, dict) and not any(isinstance(payload.get(key), list) for key in ORDER_LIST_KEYS):
        raise SattaDataError("Sipariş listesi", "Yanıtta sipariş listesi ('orders') yok.")
    return [
        order_from_json(item, position)
        for position, item in enumerate(_first_list(payload, ORDER_LIST_KEYS), start=1)
        if isinstance(item, dict)
    ]


def total_pages_from_response(payload: Any) -> Optional[int]:
    pagination = payload.get("pagination") if isinstance(payload, dict) else None
    return _int(pagination.get("total_pages")) if isinstance(pagination, dict) else None


def order_from_json(data: Dict[str, Any], position: int = 1) -> Order:
    order_id = _required_int(data, ORDER_ID_KEYS, "Listedeki {}. sipariş".format(position), "sipariş kimliği")
    where = "Sipariş {}".format(order_id)
    lines = [
        line_from_json(item, line_position, where)
        for line_position, item in enumerate(_first_list(data, LINE_LIST_KEYS), start=1)
        if isinstance(item, dict)
    ]
    customer = data.get("customer") if isinstance(data.get("customer"), dict) else {}
    return Order(
        id=order_id,
        order_no=_text(data.get("order_no") or data.get("id")),
        customer_name=_text(customer.get("name") or data.get("customer_company_name")),
        order_date=_date(data.get("order_date")),
        # v2 dokümanında yok; Satta eklerse sipariş ya da customer içinden okunur.
        client_erp_id=_int(data.get("client_erp_id") or customer.get("client_erp_id")),
        logo_order_no=_text(data.get("seller_erp_order_no")),
        lines=lines,
    )


def line_from_json(data: Dict[str, Any], position: int, where: str = "Sipariş") -> OrderLine:
    product = _dict(data.get(LINE_PRODUCT_KEY))
    seller_product = _dict(data.get(LINE_SELLER_PRODUCT_KEY))
    name = _text(product.get("name") or data.get("name"))
    line_where = "{}, {}. kalem{}".format(where, position, " ({})".format(name) if name else "")
    return OrderLine(
        id=_required_int(data, LINE_ID_KEYS, line_where, "kalem kimliği"),
        position=position,
        name=name,
        description=_text(data.get("description") or product.get("description")),
        amount=_float(data.get("amount")) or 0.0,
        unit=_text(product.get("unit") or data.get("unit")),
        category_id=_int(product.get("category_id") or data.get("category_id")),
        tax_rate=_first_float(data.get("tax_rate"), product.get("tax_rate")),
        seller_company_product_id=_int(data.get("seller_company_product_id") or seller_product.get("id")),
        erp_id=_text(
            seller_product.get("erp_id") or seller_product.get("erp_code")
            or data.get("seller_company_product_erp_id") or data.get("erp_id")
        ),
        product_name=_text(seller_product.get("product_name") or data.get("product_name")),
        # Logo'ya giden birim Logo kataloğundan alınır; Satta'daki birim (seller_product.unit) değil.
        product_unit=_text(data.get("product_unit")),
        product_is_stock=bool(seller_product.get("stock_item") or data.get("stock_item")),
        red_no=_text(data.get("mrp_ref_no")),  # kırmızı numara
    )


def product_upsert_body(request: ProductUpsert) -> Dict[str, Any]:
    body = {
        "erp_id": request.erp_id,
        "product_name": request.product_name,
        "unit": request.unit,
        "category_id": request.category_id,
        "sell": request.sell,
    }
    if request.tax_rate is not None:
        body["tax_rate"] = request.tax_rate
    return body


def product_id_from_response(payload: Any) -> int:
    container = payload.get("company_product", payload) if isinstance(payload, dict) else {}
    for key in PRODUCT_ID_KEYS:
        value = _int(container.get(key)) if isinstance(container, dict) else None
        if value is not None:
            return value
    raise ValueError("find-or-create yanıtında company_product id bulunamadı.")


def assign_product_body(line_id: int, company_product_id: int) -> Dict[str, Any]:
    return {"products_proposal_id": line_id, "seller_company_product_id": company_product_id}


def save_logo_order_body(order_id: int, logo_order_no: str, red_numbers: Dict[int, str]) -> Dict[str, Any]:
    return {
        "order_id": order_id,
        "seller_erp_order_no": logo_order_no,
        "products_proposals": [
            {"products_proposal_id": line_id, "mrp_ref_no": red_no} for line_id, red_no in red_numbers.items()
        ],
    }


# --- Yardımcılar ---------------------------------------------------------------
def _required_int(data: Dict[str, Any], keys: Iterable[str], where: str, what: str) -> int:
    for key in keys:
        value = _int(data.get(key))
        if value is not None:
            return value
    names = " / ".join("'{}'".format(key) for key in keys)
    raise SattaDataError(where, "{} ({}) yanıtta yok ya da sayı değil.".format(what[0].upper() + what[1:], names))


def _first_list(payload: Any, keys: Iterable[str]) -> List[Any]:
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in keys:
            value = payload.get(key)
            if isinstance(value, list):
                return value
    return []


def _dict(value: Any) -> Dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _first_float(*values: Any) -> Optional[float]:
    return next((number for number in map(_float, values) if number is not None), None)


def _text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _int(value: Any) -> Optional[int]:
    try:
        return None if value is None or str(value).strip() == "" else int(str(value).strip())
    except ValueError:
        return None


def _float(value: Any) -> Optional[float]:
    try:
        return None if value is None or str(value).strip() == "" else float(value)
    except (TypeError, ValueError):
        return None


def _date(value: Any) -> Optional[date]:
    text = _text(value)
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
    except ValueError:
        try:
            return datetime.strptime(text[:10], "%Y-%m-%d").date()
        except ValueError:
            return None
