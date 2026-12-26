"""Satta JSON <-> uygulama modelleri: TEK MERKEZ.

Satta'daki alan adları sadece bu dosyada geçer. API dokümanı geldiğinde alan
adları ve gövde şekilleri burada güncellenir; ekranlar ve servisler etkilenmez.
Sipariş listesi: GET /api/v2/seller_order_list_by_state dokümanına göre.
Müşterinin Logo cari kodu: client_erp_id.
Kalem ve sipariş güncelleme: PATCH /api/v2/products_proposals/{id}, PATCH /api/v2/orders/{id}.

Kalem şekli (gerçek v2 yanıtı):
  products_proposals[].id                         -> kalem kimliği
  products_proposals[].product{name,unit,...}     -> müşterinin istediği ürün (KPT metni)
  products_proposals[].seller_company_product     -> eşleşen satıcı ürünü; eşleşmemişse null
      {id, erp_id, erp_code, product_name, unit}
Logo siparişine giden birim eşleşen satış ürününün birimidir
(seller_company_product.unit); katalogdaki Logo birimi yalnızca uyarı ve
gösterim için OrderService.fetch_orders'ta tamamlanır.
"""
from datetime import date, datetime
from typing import Any, Dict, Iterable, List, Optional

from app.domain.models import Order, OrderLine, SellProduct
from app.core.errors import IntegrationError
from app.integrations.satta.errors import SattaDataError

# --- Yanıt kapları -----------------------------------------------------------
ORDER_LIST_KEYS = ("orders", "data", "result")
# Gerçek yanıtta "products_proposals", dokümanda "products": ikisi de okunur.
LINE_LIST_KEYS = ("products_proposals", "products", "lines")
ORDER_ID_KEYS = ("id",)
LINE_ID_KEYS = ("products_proposal_id", "id")
PRODUCT_KEY = "company_product"
LINE_KEY = "products_proposal"
ORDER_KEY = "order"
PRODUCT_SIDE_SELL = "sell"
# Müşterinin Logo cari kodu (CLCARD.CODE, örn. 120.01.023): client_erp_id.
# Sipariş düzeyinde okunur; yoksa customer{} içinde aranır.
CUSTOMER_CODE_KEY = "client_erp_id"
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
        customer_code=_text(data.get(CUSTOMER_CODE_KEY) or customer.get(CUSTOMER_CODE_KEY)),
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
        category_name=_text(product.get("category_name") or data.get("category_name")),
        tax_rate=_first_float(data.get("tax_rate"), product.get("tax_rate")),
        seller_company_product_id=_int(data.get("seller_company_product_id") or seller_product.get("id")),
        erp_id=_text(
            seller_product.get("erp_id") or seller_product.get("erp_code")
            or data.get("seller_company_product_erp_id") or data.get("erp_id")
        ),
        product_name=_text(seller_product.get("product_name") or data.get("product_name")),
        # Katalogdaki Logo birimi (uyarı ve gösterim için); Logo siparişine seller_unit gider.
        product_unit=_text(data.get("product_unit")),
        seller_unit=_text(seller_product.get("unit")),
        product_is_stock=bool(seller_product.get("stock_item") or data.get("stock_item")),
        red_no=_text(data.get("mrp_ref_no")),  # kırmızı numara
    )


def sell_product_body(product: SellProduct) -> Dict[str, Any]:
    """POST /api/v2/sell_company_products gövdesi. Fiyat/para birimi gönderilmez (fiyat siparişte)."""
    body: Dict[str, Any] = {
        "product_name": product.product_name,
        "erp_id": product.erp_id,
        "unit": product.unit,
        "active": True,
        "is_stock_item": False,           # yalnızca tip 1 (stok olmayan) kalemler eşleştirilir
    }
    if product.category_text:
        body["category_text"] = product.category_text
    if product.tax_rate is not None:
        body["tax_rate"] = product.tax_rate
    return {PRODUCT_KEY: body}


def sell_product_id_from_response(payload: Any, where: str) -> int:
    """201 (yeni) ve 409 (zaten var) yanıtlarındaki company_product.id.

    409'da dönen ürün satın alma ürünüyse (side "buy") satış eşleşmesinde kullanılamaz.
    """
    product = _dict(payload.get(PRODUCT_KEY)) if isinstance(payload, dict) else {}
    side = _text(product.get("side"))
    if side and side != PRODUCT_SIDE_SELL:
        raise IntegrationError(
            "'{code}' ürünü Satta'da satış ürünü olarak oluşturulamadı.\n\n"
            "Satta'nın yanıtı: Bu kod (erp_id) firmanızda bir satın alma ürününde kullanılıyor.\n"
            "Ne yapmalı: Satta'da '{code}' kodlu satın alma ürününün kodunu düzeltin ya da başka bir "
            "Logo ürünü seçin.\n\nAyrıntı: {where}".format(code=_text(product.get("erp_id")), where=where)
        )
    try:
        return _required_int(product, ("id",), where, "ürün kimliği (company_product.id)")
    except SattaDataError as exc:
        raise SattaDataError(exc.where, exc.problem, subject="ürün verisi") from None


def link_line_body(product_id: int) -> Dict[str, Any]:
    """PATCH /api/v2/products_proposals/{kalem id}: kalemi satış ürününe bağlar."""
    return {LINE_KEY: {"seller_company_product_id": product_id}}


def check_line_linked(payload: Any, product_id: int, where: str) -> None:
    """Yanıttaki kalemin gerçekten bu ürüne bağlandığını doğrular."""
    line = _dict(payload.get(LINE_KEY)) if isinstance(payload, dict) else {}
    linked = _int(line.get("seller_company_product_id") or _dict(line.get(LINE_SELLER_PRODUCT_KEY)).get("id"))
    if linked != product_id:
        raise SattaDataError(
            where,
            "Kalem {} numaralı ürüne bağlanmış görünmüyor (yanıttaki ürün: {}).".format(
                product_id, linked if linked is not None else "yok"
            ),
            subject="kalem verisi",
        )


def red_no_body(red_no: str) -> Dict[str, Any]:
    """PATCH /api/v2/products_proposals/{kalem id}: kırmızı numara satıcının MRP referansına yazılır."""
    return {LINE_KEY: {"mrp_ref_no": red_no}}


def check_red_no_saved(payload: Any, red_no: str, where: str) -> None:
    line = _dict(payload.get(LINE_KEY)) if isinstance(payload, dict) else {}
    saved = _text(line.get("mrp_ref_no"))
    if saved != red_no.strip():
        raise SattaDataError(
            where,
            "Kalemin kırmızı numarası '{}' olarak kaydedilmiş görünmüyor (yanıttaki: '{}').".format(red_no, saved),
            subject="kalem verisi",
        )


def order_ref_body(logo_ref: str) -> Dict[str, Any]:
    """PATCH /api/v2/orders/{sipariş id}: Logo siparişinin LOGICALREF'i."""
    return {ORDER_KEY: {"seller_erp_order_no": logo_ref}}


def check_order_ref_saved(payload: Any, logo_ref: str, where: str) -> None:
    order = _dict(payload.get(ORDER_KEY)) if isinstance(payload, dict) else {}
    saved = _text(order.get("seller_erp_order_no"))
    if saved != logo_ref.strip():
        raise SattaDataError(
            where,
            "Siparişin Logo referansı '{}' olarak kaydedilmiş görünmüyor (yanıttaki: '{}').".format(logo_ref, saved),
            subject="sipariş verisi",
        )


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


def _first_text(data: Dict[str, Any], keys: Iterable[str]) -> str:
    return next((text for text in (_text(data.get(key)) for key in keys) if text), "")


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
