"""Logo'ya Gönder öncesi kontroller (agent-brief: Rules).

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
    if line.is_matched and units_differ(line.unit, line.product_unit):
        return "{}: Satta'daki birim '{}', Logo ürününün birimi '{}'. Göndermeden önce miktarı düzeltin.".format(
            _label(line), line.unit, line.product_unit
        )
    return ""


def check_order(order: Order) -> SendCheck:
    check = SendCheck()

    if order.is_sent:
        check.errors.append("Bu sipariş zaten Logo'ya gönderilmiş (Logo sipariş no: {}).".format(order.logo_order_no))
        return check

    unmatched = [line for line in order.lines if line.needs_match]
    if unmatched:
        check.errors.append(
            "Eşleşmemiş kalemler var:\n" + "\n".join("• " + _label(line) for line in unmatched)
        )

    if not order.logo_lines:
        check.errors.append("Bu siparişte Logo'ya gidecek kalem yok; tüm kalemler stok. Sipariş gönderilmez.")

    if order.client_erp_id is None:
        check.errors.append(
            "Müşterinin Logo cari bağlantısı (client_erp_id) yok. Müşteri Satta'da doğrulanmalı."
        )

    for line in order.logo_lines:
        if line.is_matched and not line.erp_id:
            check.errors.append("{}: Eşleşen ürünün Logo kodu (erp_id) boş.".format(_label(line)))
        elif line.is_matched and not line.product_unit:
            check.errors.append(
                "{}: '{}' kodlu ürün Logo kataloğunda bulunamadı (birim alınamadı).".format(_label(line), line.erp_id)
            )
        warning = unit_warning(line)
        if warning:
            check.warnings.append(warning)
        if not line.red_no.strip():
            check.warnings.append("{}: Kırmızı numara girilmedi.".format(_label(line)))

    return check
