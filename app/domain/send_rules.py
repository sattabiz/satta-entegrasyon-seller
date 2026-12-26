"""Logo'ya Gönder öncesi kontroller.

errors   -> gönderim yapılmaz
warnings -> katip onaylarsa gönderilir
"""
from dataclasses import dataclass, field
from typing import List

from app.domain.models import Order, OrderLine
from app.domain.units import units_differ


@dataclass
class SendCheck:
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    @property
    def can_send(self) -> bool:
        return not self.errors


def _label(line: OrderLine) -> str:
    return "{}. kalem ({})".format(line.position, line.name)


def unit_warning(line: OrderLine) -> str:
    """Logo'ya giden birim (seller_unit; yoksa katalog birimi) Satta'da girilen birimden farklıysa."""
    return unit_warning_for(line, line.seller_unit or line.product_unit) if line.is_matched else ""


def unit_warning_for(line: OrderLine, logo_unit: str) -> str:
    if units_differ(line.unit, logo_unit):
        return "{}: Satta'daki birim '{}', Logo ürününün birimi '{}'. Göndermeden önce miktarı düzeltin.".format(
            _label(line), line.unit, logo_unit
        )
    return ""


def check_order(order: Order) -> SendCheck:
    check = SendCheck()

    if order.is_sent:
        check.errors.append("Bu sipariş zaten Logo'ya gönderilmiş (Logo sipariş no: {}).".format(order.logo_order_no))
        return check

    planned = order.planned_lines
    if planned:
        check.errors.append(
            "Satta'ya gönderilmemiş eşleşmeler var; önce 'Seçili Kalemleri Eşleştir' ile gönderin:\n"
            + "\n".join("• " + _label(line) for line in planned)
        )

    unmatched = [line for line in order.lines if line.needs_match and not line.is_planned]
    if unmatched:
        check.errors.append(
            "Eşleşmemiş kalemler var:\n" + "\n".join("• " + _label(line) for line in unmatched)
        )

    if not order.logo_lines:
        check.errors.append("Bu siparişte Logo'ya gidecek kalem yok; tüm kalemler stok. Sipariş gönderilmez.")

    if not order.customer_code:
        check.errors.append(
            "Müşterinin Logo cari kodu yok. Satta'da müşterinin cari kodu (client_erp_id, örn. 120.01.023) girilmeli."
        )

    if order.logo_lines and order.order_date is None:
        check.warnings.append("Siparişin tarihi Satta'da yok; Logo siparişine bugünün tarihi yazılacak.")

    for line in order.logo_lines:
        if line.is_matched and not line.erp_id:
            check.errors.append("{}: Eşleşen ürünün Logo kodu (erp_id) boş.".format(_label(line)))
        elif line.is_matched and not line.seller_unit:
            check.errors.append(
                "{}: Satta'daki '{}' kodlu ürünün birimi boş; Logo siparişine birim yazılamaz.".format(
                    _label(line), line.erp_id
                )
            )
        warning = unit_warning(line)
        if warning:
            check.warnings.append(warning)
        if not line.red_no.strip():
            check.warnings.append("{}: Kırmızı numara girilmedi.".format(_label(line)))

    return check
