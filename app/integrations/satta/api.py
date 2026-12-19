"""Satta satıcı API sözleşmesi ve gerçek (HTTP) uygulaması.

Servisler yalnızca SattaSellerApi arayüzünü bilir. Stub (test verisi) ile
HTTP uygulaması arasında geçiş ayarlardaki "Satta test verisi" kutusuyla yapılır.
"""
from typing import Callable, Dict, List, Optional

from app.config.schema import SattaSettings
from app.core.errors import ConfigurationError
from app.domain.models import Order, ProductUpsert
from app.integrations.satta import endpoints, mappers
from app.integrations.satta.http_client import SattaHttpClient

try:  # Python 3.8: typing.Protocol mevcut
    from typing import Protocol
except ImportError:  # pragma: no cover
    Protocol = object  # type: ignore


class SattaSellerApi(Protocol):
    def list_new_orders(self) -> List[Order]: ...

    def find_or_create_product(self, request: ProductUpsert) -> int: ...

    def assign_product(self, order_id: int, line_id: int, company_product_id: int) -> None: ...

    def save_logo_order(self, order_id: int, logo_order_no: str, red_numbers: Dict[int, str]) -> None: ...


class HttpSattaSellerApi:
    def __init__(self, client: SattaHttpClient):
        self._client = client

    def list_new_orders(self) -> List[Order]:
        """Tüm sayfaları okur. Okuma sırasında liste değişmediği için sayfa sayfa ilerlemek yeterli."""
        orders: List[Order] = []
        seen = set()
        for page in range(1, endpoints.NEW_ORDERS_MAX_PAGES + 1):
            payload = self._client.get(endpoints.NEW_ORDERS, params=_order_list_params(page))
            batch = mappers.orders_from_response(payload)
            for order in batch:
                if order.id not in seen:  # sayfalar arası kayma olursa tekrarı ele
                    seen.add(order.id)
                    orders.append(order)
            total_pages = mappers.total_pages_from_response(payload)
            if not batch or (total_pages is not None and page >= total_pages):
                break
        return orders

    def find_or_create_product(self, request: ProductUpsert) -> int:
        payload = self._client.post(_require(endpoints.FIND_OR_CREATE_PRODUCT, "#148"), mappers.product_upsert_body(request))
        return mappers.product_id_from_response(payload)

    def assign_product(self, order_id: int, line_id: int, company_product_id: int) -> None:
        path = _require(endpoints.ASSIGN_LINE_PRODUCT, "#149").format(order_id=order_id, line_id=line_id)
        self._client.post(path, mappers.assign_product_body(line_id, company_product_id))

    def save_logo_order(self, order_id: int, logo_order_no: str, red_numbers: Dict[int, str]) -> None:
        path = _require(endpoints.SAVE_LOGO_ORDER, "#150").format(order_id=order_id)
        self._client.post(path, mappers.save_logo_order_body(order_id, logo_order_no, red_numbers))


def _order_list_params(page: int) -> Dict[str, str]:
    return {
        "state": endpoints.NEW_ORDERS_STATE,
        "include_all": "true" if endpoints.NEW_ORDERS_INCLUDE_ALL else "false",
        "page": str(page),
        "per_page": str(endpoints.NEW_ORDERS_PER_PAGE),
    }


def _require(path: Optional[str], issue: str) -> str:
    if not path:
        raise ConfigurationError(
            "Bu Satta API'si henüz tanımlı değil (satta-ruby{}). "
            "Ayarlardan 'Satta test verisi' açıkken çalışabilirsiniz.".format(issue)
        )
    return path


def create_satta_api(settings: SattaSettings, on_token_changed: Optional[Callable[[str], None]] = None) -> SattaSellerApi:
    if settings.use_stub:
        from app.integrations.satta.stub_api import StubSattaSellerApi

        return StubSattaSellerApi()
    client = SattaHttpClient(
        settings.base_url, settings.email, settings.password, settings.token, on_token_changed=on_token_changed
    )
    return HttpSattaSellerApi(client)
