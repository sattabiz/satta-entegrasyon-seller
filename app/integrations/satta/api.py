"""Satta satıcı API sözleşmesi ve gerçek (HTTP) uygulaması.

Servisler yalnızca SattaSellerApi arayüzünü bilir. Stub (test verisi) ile
HTTP uygulaması arasında geçiş ayarlardaki "Satta test verisi" kutusuyla yapılır.
"""
from typing import Callable, Dict, List, Optional

from app.config.schema import SattaSettings
from app.domain.models import Order, SellProduct
from app.integrations.satta import endpoints, mappers
from app.integrations.satta.api_key import ApiKey
from app.integrations.satta.errors import SUPPORT
from app.integrations.satta.http_client import SattaHttpClient

ORDER_LIST_ACTION = "Satta'dan sipariş listesi alınamadı"
_ORDER_LIST_HINTS = {
    400: "Uygulama Satta'ya sipariş durumunu (state) göndermedi. Bu bir uygulama hatasıdır. " + SUPPORT,
    403: "Satta hesabınızın satıcı siparişlerini listeleme yetkisi yok. Hesabın Satta'da "
         "'sell_manager' veya 'hybrid_manager' rolünde olması gerekir; Satta yöneticinizle görüşün.",
    422: "Uygulamanın istediği sipariş durumu ({}) Satta'da tanımlı değil. Bu bir uygulama ayarı hatasıdır. {}"
         .format(endpoints.NEW_ORDERS_STATE, SUPPORT),
}

_PRODUCT_HINTS = {
    400: "Uygulama Satta'ya ürün bilgisini eksik gönderdi. Bu bir uygulama hatasıdır. " + SUPPORT,
    403: "Satta hesabınızın ürün oluşturma/güncelleme yetkisi yok ya da API anahtarı salt okunur. "
         "Hesabın Satta'da satıcı (ya da alıcı-satıcı) firmada 'sell_manager' veya 'hybrid_manager' gibi "
         "bir rolde olması gerekir; Satta yöneticinizle görüşün.",
    404: "Ürün Satta'da bulunamadı (silinmiş olabilir). Eşleştirmeyi tekrar deneyin.",
    422: "Satta ürün bilgilerini kabul etmedi. Logo'daki ürün adı, kodu ve birimini kontrol edin.",
}

_LINE_HINTS = {
    400: "Uygulama Satta'ya kalem bilgisini eksik gönderdi. Bu bir uygulama hatasıdır. " + SUPPORT,
    403: "Satta hesabınızın sipariş kalemlerini güncelleme yetkisi yok. Hesabın Satta'da "
         "'sell_manager' veya 'hybrid_manager' rolünde olması gerekir; Satta yöneticinizle görüşün.",
    404: "Kalem Satta'da bulunamadı ya da firmanıza ait değil. Siparişleri yenileyip tekrar deneyin.",
    422: "Satta kalemi bu ürüne bağlamadı. Kalem daha önce başka bir ürüne bağlanmışsa değiştirilemez "
         "(siparişleri yenileyip kalemin ürününe bakın); ya da ürün aktif bir satış ürünü değildir.",
}

_ORDER_HINTS = {
    400: "Uygulama Satta'ya sipariş bilgisini eksik gönderdi. Bu bir uygulama hatasıdır. " + SUPPORT,
    403: "Satta hesabınızın siparişleri güncelleme yetkisi yok. Hesabın Satta'da "
         "'sell_manager' veya 'hybrid_manager' rolünde olması gerekir; Satta yöneticinizle görüşün.",
    404: "Sipariş Satta'da bulunamadı ya da firmanıza ait değil. Siparişleri yenileyip tekrar deneyin.",
    422: "Satta Logo sipariş referansını kabul etmedi.",
}

try:  # Python 3.8: typing.Protocol mevcut
    from typing import Protocol
except ImportError:  # pragma: no cover
    Protocol = object  # type: ignore


class SattaSellerApi(Protocol):
    def list_new_orders(self, include_sent: bool = False) -> List[Order]:
        """include_sent: Logo'ya gönderilmiş (seller_erp_order_no dolu) siparişler de gelsin."""
        ...

    def create_sell_product(self, product: SellProduct) -> int:
        """Satış ürününü oluşturur; aynı erp_id ile varsa mevcut ürünün id'sini döner."""
        ...

    def link_line(self, line_id: int, product_id: int) -> None:
        """Sipariş kalemini satış ürününe bağlar (kalemin seller_company_product_id'si)."""
        ...

    def save_red_no(self, line_id: int, red_no: str) -> None:
        """Kalemin kırmızı numarasını yazar (products_proposal.mrp_ref_no)."""
        ...

    def save_logo_order_ref(self, order_id: int, logo_ref: str) -> None:
        """Logo siparişinin LOGICALREF'ini siparişe yazar (order.seller_erp_order_no)."""
        ...


class HttpSattaSellerApi:
    def __init__(self, client: SattaHttpClient):
        self._client = client

    def list_new_orders(self, include_sent: bool = False) -> List[Order]:
        """Tüm sayfaları okur. Okuma sırasında liste değişmediği için sayfa sayfa ilerlemek yeterli."""
        orders: List[Order] = []
        seen = set()
        for page in range(1, endpoints.NEW_ORDERS_MAX_PAGES + 1):
            payload = self._client.get(
                endpoints.NEW_ORDERS, _order_list_params(page, include_sent), action=ORDER_LIST_ACTION, hints=_ORDER_LIST_HINTS
            )
            batch = mappers.orders_from_response(payload)
            for order in batch:
                if order.id not in seen:  # sayfalar arası kayma olursa tekrarı ele
                    seen.add(order.id)
                    orders.append(order)
            total_pages = mappers.total_pages_from_response(payload)
            if not batch or (total_pages is not None and page >= total_pages):
                break
        return orders

    def create_sell_product(self, product: SellProduct) -> int:
        action = "'{}' ürünü Satta'da satış ürünü olarak oluşturulamadı".format(product.erp_id)
        _status, payload = self._client.post_allowing(
            endpoints.CREATE_SELL_PRODUCT,
            mappers.sell_product_body(product),
            allowed=(endpoints.CREATE_SELL_PRODUCT_EXISTS,),
            action=action,
            hints=_PRODUCT_HINTS,
        )
        where = "POST {} ({})".format(endpoints.CREATE_SELL_PRODUCT, product.erp_id)
        return mappers.sell_product_id_from_response(payload, where)

    def link_line(self, line_id: int, product_id: int) -> None:
        path = endpoints.UPDATE_PRODUCTS_PROPOSAL.format(id=line_id)
        payload = self._client.patch(
            path,
            mappers.link_line_body(product_id),
            action="Satta'daki {} numaralı kalem ürüne bağlanamadı".format(line_id),
            hints=_LINE_HINTS,
        )
        mappers.check_line_linked(payload, product_id, "PATCH {}".format(path))

    def save_red_no(self, line_id: int, red_no: str) -> None:
        path = endpoints.UPDATE_PRODUCTS_PROPOSAL.format(id=line_id)
        payload = self._client.patch(
            path,
            mappers.red_no_body(red_no),
            action="Kırmızı numara ({}) Satta'daki {} numaralı kaleme yazılamadı".format(red_no, line_id),
            hints=_LINE_HINTS,
        )
        mappers.check_red_no_saved(payload, red_no, "PATCH {}".format(path))

    def save_logo_order_ref(self, order_id: int, logo_ref: str) -> None:
        path = endpoints.UPDATE_ORDER.format(id=order_id)
        payload = self._client.patch(
            path,
            mappers.order_ref_body(logo_ref),
            action="Logo sipariş referansı ({}) Satta'daki {} numaralı siparişe yazılamadı".format(logo_ref, order_id),
            hints=_ORDER_HINTS,
        )
        mappers.check_order_ref_saved(payload, logo_ref, "PATCH {}".format(path))


def _order_list_params(page: int, include_sent: bool) -> Dict[str, str]:
    return {
        "state": endpoints.NEW_ORDERS_STATE,
        "include_all": "true" if include_sent else "false",
        "page": str(page),
        "per_page": str(endpoints.NEW_ORDERS_PER_PAGE),
    }


def create_satta_api(
    settings: SattaSettings, on_api_key_changed: Optional[Callable[[ApiKey], None]] = None
) -> SattaSellerApi:
    if settings.use_stub:
        from app.integrations.satta.stub_api import StubSattaSellerApi

        return StubSattaSellerApi()
    client = SattaHttpClient(
        settings.base_url,
        settings.email,
        settings.password,
        api_key_from_settings(settings),
        on_api_key_changed=on_api_key_changed,
    )
    return HttpSattaSellerApi(client)


def api_key_from_settings(settings: SattaSettings) -> ApiKey:
    return ApiKey(settings.api_key, settings.api_key_prefix, settings.api_key_expires_at)


def store_api_key(settings: SattaSettings, api_key: ApiKey) -> None:
    settings.api_key = api_key.key
    settings.api_key_prefix = api_key.prefix
    settings.api_key_expires_at = api_key.expires_at
