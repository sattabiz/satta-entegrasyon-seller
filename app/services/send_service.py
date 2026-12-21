"""Logo'ya Gönder.

Sıra (mükerrer siparişi önlemek için):
1. Satta'dan sipariş taze okunur; başka katip göndermişse durulur.
2. Müşterinin Logo carisi, Satta'daki cari koduyla (customer.erp_id) Logo'da doğrulanır.
3. LogoBridge ile satış siparişi oluşturulur (yalnızca tip 1 kalemler).
4. Sonuç önce bellekteki "bekleyen yazmalar" listesine, sonra Satta'ya yazılır;
   Satta'ya yazılınca bekleyen kayıt silinir.
"""
import logging
from datetime import date
from typing import Any, Dict, List

from app.config.schema import PpmRules
from app.core.errors import AppError
from app.domain.models import LogoOrderResult, Order, SendOutcome
from app.domain.reference_no import build_reference_no
from app.domain.send_rules import SendCheck, check_order
from app.integrations.satta.api import SattaSellerApi
from app.services.catalog_service import CatalogService
from app.services.pending_writebacks import PendingWritebacks

try:  # Python 3.8: typing.Protocol mevcut
    from typing import Protocol
except ImportError:  # pragma: no cover
    Protocol = object  # type: ignore

log = logging.getLogger(__name__)


class LogoOrderWriter(Protocol):
    def test_connection(self) -> str: ...

    def create_sales_order(self, payload: Dict[str, Any]) -> LogoOrderResult: ...


class SendService:
    def __init__(
        self,
        api: SattaSellerApi,
        catalog: CatalogService,
        writer: LogoOrderWriter,
        rules: PpmRules,
        pending: PendingWritebacks,
    ):
        self._api = api
        self._catalog = catalog
        self._writer = writer
        self._rules = rules
        self._pending = pending

    @staticmethod
    def check(order: Order) -> SendCheck:
        return check_order(order)

    def send(self, order: Order) -> SendOutcome:
        """Arka planda çalışır."""
        self._ensure_not_sent_elsewhere(order)
        check = check_order(order)
        if not check.can_send:
            raise AppError("\n\n".join(check.errors))

        customer = self._catalog.customer_by_code(order.customer_code)
        if customer is None:
            raise AppError(
                "Müşterinin Logo carisi bulunamadı: Satta'daki cari kodu '{}' Logo'da yok. "
                "Kodu Satta'da ya da Logo'da düzeltin.".format(order.customer_code)
            )

        red_numbers = {line.id: line.red_no for line in order.logo_lines if line.red_no}
        payload = self.build_payload(order, customer.code, red_numbers)
        result = self._writer.create_sales_order(payload)
        logo_order_no = self._resolve_fiche_no(result)
        log.info("Logo siparişi oluştu: Satta %s -> Logo %s", order.order_no, logo_order_no)

        self._pending.add(order.id, logo_order_no, red_numbers)
        try:
            self._api.save_logo_order(order.id, logo_order_no, red_numbers)
        except Exception as exc:  # noqa: BLE001 - Logo siparişi var; Satta yazması sonra tekrar denenir
            log.exception("Logo sipariş no Satta'ya yazılamadı; bekleyenlere alındı.")
            return SendOutcome(order.id, logo_order_no, satta_saved=False, red_numbers=red_numbers, message=str(exc))
        self._pending.remove(order.id)
        return SendOutcome(order.id, logo_order_no, satta_saved=True, red_numbers=red_numbers)

    def retry_pending(self) -> List[int]:
        """Arka planda: Satta'ya yazılamamış Logo siparişlerini tekrar yazar."""
        saved = []
        for item in self._pending.all():
            try:
                self._api.save_logo_order(item["order_id"], item["logo_order_no"], item["red_numbers"])
            except Exception:  # noqa: BLE001
                log.warning("Bekleyen Satta yazması yine başarısız: sipariş %s", item["order_id"])
                continue
            self._pending.remove(item["order_id"])
            saved.append(item["order_id"])
        return saved

    def build_payload(self, order: Order, customer_code: str, red_numbers: Dict[int, str]) -> Dict[str, Any]:
        return {
            "satta_order_no": order.order_no,
            "customer_code": customer_code,
            "date": date.today().isoformat(),
            "reference_field": self._rules.reference_field,
            "reference_no": build_reference_no(red_numbers.values()),
            "lines": [
                {"code": line.erp_id, "quantity": line.amount, "unit_code": line.product_unit}
                for line in order.logo_lines
            ],
        }

    def _ensure_not_sent_elsewhere(self, order: Order) -> None:
        pending_no = self._pending.logo_order_no(order.id)
        if pending_no:
            raise AppError("Bu sipariş zaten Logo'ya gönderilmiş (Logo sipariş no: {}).".format(pending_no))
        fresh = next((item for item in self._api.list_new_orders() if item.id == order.id), None)
        if fresh is None:
            raise AppError("Sipariş artık 'Sipariş Edildi' durumunda değil (onaylanmış veya reddedilmiş olabilir).")
        if fresh.is_sent:
            raise AppError(
                "Bu sipariş başka bir kullanıcı tarafından Logo'ya gönderilmiş (Logo sipariş no: {}).".format(
                    fresh.logo_order_no
                )
            )

    def _resolve_fiche_no(self, result: LogoOrderResult) -> str:
        if result.fiche_no and result.fiche_no != "~":
            return result.fiche_no
        if result.logical_ref:
            fiche_no = self._catalog.order_fiche_no(result.logical_ref)
            if fiche_no:
                return fiche_no
            return str(result.logical_ref)
        raise AppError("Logo siparişi oluştu ancak sipariş numarası okunamadı. Logo'yu kontrol edin.")
