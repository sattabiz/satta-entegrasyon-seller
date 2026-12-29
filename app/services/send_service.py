"""Logo'ya Gönder.

Sıra:
1. Satta'dan sipariş taze okunur; başka katip göndermişse durulur.
2. Logo kontrolleri: müşterinin carisi (Satta client_erp_id = CLCARD.CODE) Logo'da
   aranır; kırmızı numaralar Doküman İzleme No alanına sığıyor mu bakılır. Sevkiyat
   adresini katip her gönderimden önce seçer (ship_addresses -> ekran -> send);
   Logo siparişine yazılmadıysa SendOutcome.notice ile katibe bildirilir.
3. LogoBridge ile satış siparişi oluşturulur, yalnızca stok olmayan kalemlerle:
   tarih = Satta sipariş tarihi, Özel Kod = "P", cari kodu, her kalemde
   seller_company_product.erp_id, Satta miktarı ve seller_company_product.unit;
   Doküman İzleme No = kırmızı numaralar girildiği gibi.
4. Logo başarılı dönerse kırmızı numaralar Satta'ya kalem kalem yazılır
   (products_proposal.mrp_ref_no).
5. Ardından Logo siparişinin LOGICALREF'i Satta siparişine yazılır
   (order.seller_erp_order_no). Bu en son yazılır: dolunca sipariş listeden düşer.

3'ten sonra bir Satta yazması başarısız olursa kalanlar PendingWritebacks'e alınır;
sipariş Logo'ya tekrar gönderilmez, kalan yazmalar retry_pending ile tamamlanır.
"""
import logging
from contextlib import contextmanager
from datetime import date
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

from app.core.errors import AppError
from app.domain.logo_order import SPECIAL_CODE, join_red_numbers
from app.domain.models import Customer, LogoOrderResult, Order, SendOutcome, ShipAddress
from app.domain.send_rules import SendCheck, check_order
from app.integrations.satta.api import SattaSellerApi
from app.services.catalog_service import CatalogService
from app.services.pending_writebacks import PendingWritebacks

try:  # Python 3.8: typing.Protocol mevcut
    from typing import Protocol
except ImportError:  # pragma: no cover
    Protocol = object  # type: ignore

log = logging.getLogger(__name__)

# İlerleme bildirimleri: (adım anahtarı, durum, ayrıntı). Durumlar StepsDialog'unkilerle aynı.
STEP_CHECK_SATTA = "check_satta"
STEP_CHECK_LOGO = "check_logo"
STEP_LOGO_ORDER = "logo_order"
STEP_RED_NOS = "red_nos"
STEP_ORDER_REF = "order_ref"
RUNNING, DONE, FAILED = "running", "done", "failed"
Report = Callable[[Tuple[Any, str, str]], None]


def red_no_step(line_id: int) -> Tuple[str, int]:
    """Bir kalemin kırmızı numarası adımının anahtarı."""
    return ("red_no", line_id)


class LogoOrderWriter(Protocol):
    def test_connection(self) -> str: ...

    def create_sales_order(self, payload: Dict[str, Any]) -> LogoOrderResult: ...


class _Step:
    detail = ""


class SendService:
    def __init__(
        self,
        api: SattaSellerApi,
        catalog: CatalogService,
        writer: LogoOrderWriter,
        pending: PendingWritebacks,
    ):
        self._api = api
        self._catalog = catalog
        self._writer = writer
        self._pending = pending

    @staticmethod
    def check(order: Order) -> SendCheck:
        return check_order(order)

    def ship_addresses(self, order: Order) -> List[ShipAddress]:
        """Arka planda: katibin seçeceği adresler (siparişin carisi), en son kullanılan önce."""
        return self._catalog.ship_addresses(self._customer(order).ref)

    def send(
        self, order: Order, report: Optional[Report] = None, ship_address: Optional[ShipAddress] = None
    ) -> SendOutcome:
        """Arka planda çalışır. Logo siparişi oluşmadan önceki hatalar istisna olarak çıkar.

        ship_address: katibin seçtiği adres; None ise sipariş adressiz oluşur (carinin adresi yok).
        """
        report = report or _ignore

        with _step(report, STEP_CHECK_SATTA):
            self._ensure_not_sent_elsewhere(order)
            check = check_order(order)
            if not check.can_send:
                raise AppError("\n\n".join(check.errors))

        with _step(report, STEP_CHECK_LOGO) as step:
            customer = self._customer(order)
            payload = self.build_payload(order, customer.code, ship_address.code if ship_address else "")
            self._check_red_no_length(payload["doc_tracking_no"])
            step.detail = "{} · {}\nSevkiyat adresi: {}".format(
                customer.code, customer.name, ship_address.label if ship_address else "yok"
            )

        with _step(report, STEP_LOGO_ORDER) as step:
            result = self._writer.create_sales_order(payload)
            logical_ref, fiche_no = self._resolve_refs(result)
            red_numbers = {line.id: line.red_no.strip() for line in order.logo_lines if line.red_no.strip()}
            self._pending.add(order.id, logical_ref, fiche_no, red_numbers)  # artık tekrar gönderilmez
            log.info("Logo siparişi oluştu: Satta %s -> Logo ref %s, fiş %s", order.order_no, logical_ref, fiche_no)
            if not logical_ref:
                raise AppError(
                    "Logo siparişi oluştu (fiş no: {}) ancak Logo referansı (LOGICALREF) okunamadı.\n\n"
                    "Siparişi tekrar göndermeyin; Logo'da siparişi kontrol edip destek ekibine bildirin.".format(
                        fiche_no or "okunamadı"
                    )
                )
            step.detail = "Logo ref: {} · Fiş no: {}".format(logical_ref, fiche_no or "-")
            notice = self._verify_ship_address(logical_ref, ship_address) if ship_address else ""

        ok, message = self._write_back(order.id, logical_ref, red_numbers, report)
        return SendOutcome(order.id, logical_ref, fiche_no, satta_saved=ok, message=message, notice=notice)

    def retry_pending(self) -> List[int]:
        """Arka planda: Satta'ya yazılması yarım kalan siparişleri tamamlar."""
        saved = []
        for item in self._pending.all():
            if not item["logical_ref"]:
                continue  # referans bilinmiyor; yalnızca yeniden gönderimi engeller
            ok, _message = self._write_back(item["order_id"], item["logical_ref"], item["red_numbers"], _ignore)
            if ok:
                saved.append(item["order_id"])
            else:
                log.warning("Bekleyen Satta yazması yine başarısız: sipariş %s", item["order_id"])
        return saved

    def build_payload(self, order: Order, customer_code: str, ship_address_code: str = "") -> Dict[str, Any]:
        return {
            "satta_order_no": order.order_no,
            "customer_code": customer_code,
            "ship_address_code": ship_address_code,
            "date": (order.order_date or date.today()).isoformat(),
            "special_code": SPECIAL_CODE,
            "doc_tracking_no": join_red_numbers(line.red_no for line in order.logo_lines),
            "lines": [
                {"code": line.erp_id, "quantity": line.amount, "unit_code": line.seller_unit}
                for line in order.logo_lines
            ],
        }

    # --- Satta'ya geri yazma -------------------------------------------------------
    def _write_back(
        self, order_id: int, logical_ref: int, red_numbers: Dict[int, str], report: Report
    ) -> Tuple[bool, str]:
        """Önce kırmızı numaralar (kalem kalem), hepsi yazılınca Logo referansı."""
        report((STEP_RED_NOS, RUNNING, ""))
        errors = []
        for line_id, red_no in red_numbers.items():
            key = red_no_step(line_id)
            report((key, RUNNING, ""))
            try:
                self._api.save_red_no(line_id, red_no)
            except Exception as exc:  # noqa: BLE001 - diğer kalemler denenmeye devam eder
                log.warning("Kırmızı numara Satta'ya yazılamadı (kalem %s): %s", line_id, exc)
                errors.append(str(exc))
                report((key, FAILED, str(exc)))
                continue
            self._pending.red_no_saved(order_id, line_id)
            report((key, DONE, ""))
        if errors:
            report((STEP_RED_NOS, FAILED, "{} kırmızı numara yazılamadı.".format(len(errors))))
            return False, errors[0]
        report((STEP_RED_NOS, DONE, "" if red_numbers else "Kırmızı numara girilmemiş."))

        report((STEP_ORDER_REF, RUNNING, ""))
        try:
            self._api.save_logo_order_ref(order_id, str(logical_ref))
        except Exception as exc:  # noqa: BLE001
            log.warning("Logo referansı Satta'ya yazılamadı (sipariş %s): %s", order_id, exc)
            report((STEP_ORDER_REF, FAILED, str(exc)))
            return False, str(exc)
        report((STEP_ORDER_REF, DONE, "seller_erp_order_no = {}".format(logical_ref)))
        self._pending.remove(order_id)
        return True, ""

    # --- Yardımcılar -----------------------------------------------------------------
    def _ensure_not_sent_elsewhere(self, order: Order) -> None:
        pending_no = self._pending.logo_order_no(order.id)
        if pending_no:
            raise AppError("Bu sipariş zaten Logo'ya gönderilmiş (Logo: {}).".format(pending_no))
        fresh = next((item for item in self._api.list_new_orders() if item.id == order.id), None)
        if fresh is None:
            raise AppError(
                "Sipariş artık listede değil: başka bir kullanıcı Logo'ya göndermiş ya da sipariş "
                "onaylanmış/reddedilmiş olabilir. Siparişleri yenileyin."
            )
        if fresh.is_sent:
            raise AppError(
                "Bu sipariş başka bir kullanıcı tarafından Logo'ya gönderilmiş (Logo: {}).".format(fresh.logo_order_no)
            )

    def _customer(self, order: Order) -> Customer:
        customer = self._catalog.customer_by_code(order.customer_code)
        if customer is None:
            raise AppError(
                "Müşterinin Logo carisi bulunamadı: Satta'daki cari kodu '{}' Logo'da yok. "
                "Kodu Satta'da ya da Logo'da düzeltin.".format(order.customer_code)
            )
        return customer

    def _verify_ship_address(self, logical_ref: int, address: ShipAddress) -> str:
        """Adres Logo siparişine gerçekten yazıldı mı; yazılmadıysa uyarı metni."""
        try:
            saved = self._catalog.order_ship_ref(logical_ref) == address.ref
        except AppError as exc:  # sipariş oluştu; yalnızca doğrulama yapılamadı
            log.warning("Siparişin sevkiyat adresi doğrulanamadı (Logo ref %s): %s", logical_ref, exc)
            return "Sevkiyat adresinin ({}) siparişe yazıldığı doğrulanamadı; Logo'da kontrol edin.".format(address.label)
        if saved:
            return ""
        log.warning("Sevkiyat adresi %s Logo siparişinde yok (Logo ref %s)", address.code, logical_ref)
        return "Sevkiyat adresi ({}) Logo siparişine yazılmadı; siparişte Logo'da elle seçin.".format(address.label)

    def _check_red_no_length(self, doc_tracking_no: str) -> None:
        try:
            limit = self._catalog.red_no_max_length()
        except AppError as exc:  # sınır okunamazsa Logo kendi kontrolünü yapar
            log.warning("Doküman İzleme No uzunluk sınırı okunamadı: %s", exc)
            return
        if limit and len(doc_tracking_no) > limit:
            raise AppError(
                "Kırmızı numaralar Logo'nun Doküman İzleme No alanına sığmıyor: en fazla {} karakter, "
                "girilen {} karakter.\n\n{}".format(limit, len(doc_tracking_no), doc_tracking_no)
            )

    def _resolve_refs(self, result: LogoOrderResult) -> Tuple[int, str]:
        """(LOGICALREF, fiş no). Bridge okuyamadıysa SQL'den tamamlanır."""
        logical_ref = result.logical_ref
        fiche_no = result.fiche_no if result.fiche_no and result.fiche_no != "~" else ""
        try:
            if not logical_ref and fiche_no:
                logical_ref = self._catalog.order_logical_ref(fiche_no)
            if logical_ref and not fiche_no:
                fiche_no = self._catalog.order_fiche_no(logical_ref)
        except AppError as exc:
            log.warning("Logo sipariş referansı/fiş no SQL'den okunamadı: %s", exc)
        return logical_ref, fiche_no


@contextmanager
def _step(report: Report, key: str) -> Iterator[_Step]:
    step = _Step()
    report((key, RUNNING, ""))
    try:
        yield step
    except Exception as exc:
        report((key, FAILED, str(exc)))
        raise
    report((key, DONE, step.detail))


def _ignore(_event: Tuple[Any, str, str]) -> None:
    return None
