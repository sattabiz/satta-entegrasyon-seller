"""Satta hatalarının kullanıcıya gösterilecek metinleri: TEK MERKEZ.

Her mesaj aynı düzende yazılır; katip neyin, nerede, neden olmadığını ve ne
yapması gerektiğini görür:

    <ne yapılamadı>.

    Satta'nın yanıtı: <response_message>
    Ne yapmalı: <öneri>

    Ayrıntı: HTTP 422 · GET /api/v2/... · İstek no: <request_id>
"""
from typing import Any, Dict, Optional

from app.core.errors import IntegrationError

SUPPORT = "Sorun sürerse bu mesajı istek numarasıyla birlikte Satta destek ekibine iletin."
SUPPORT_NO_ID = "Bu mesajı Satta destek ekibine iletin."

# Durum koduna göre öneriler; bir işlem kendi önerisini verebilir (hints=...).
_HINTS: Dict[int, str] = {
    400: "Satta isteği eksik bilgiyle aldı. Bu bir uygulama hatasıdır. " + SUPPORT,
    401: "Satta API anahtarınızı kabul etmedi (iptal edilmiş ya da süresi dolmuş olabilir). "
         "Ayarlar > Satta bölümünde 'Satta'ya Giriş Yap' ile yeni anahtar alın.",
    403: "Satta hesabınızın bu işlem için yetkisi yok. Satta'daki yöneticinizle görüşün.",
    404: "Satta adresi ya da API yolu bulunamadı. Ayarlar > Satta bölümündeki adresi kontrol edin "
         "(ör. https://test.satta.biz).",
    422: "Satta gönderilen bilgiyi geçersiz buldu; ayrıntı yukarıdaki yanıtta. " + SUPPORT,
    429: "Satta'ya kısa sürede çok fazla istek gitti. Birkaç dakika bekleyip tekrar deneyin.",
}
_SERVER_HINT = "Satta sunucusunda bir sorun var. Birkaç dakika sonra tekrar deneyin. " + SUPPORT
_OTHER_HINT = SUPPORT


class SattaApiError(IntegrationError):
    """Satta'nın hata döndürdüğü istek."""

    def __init__(
        self,
        action: str,
        status: int,
        satta_message: str = "",
        request_id: str = "",
        where: str = "",
        hint: str = "",
    ):
        self.action = action
        self.status = status
        self.satta_message = satta_message
        self.request_id = request_id
        self.where = where
        self.hint = hint or hint_for(status)
        super().__init__(self._text())

    def _text(self) -> str:
        lines = [self.action.rstrip(".") + "."]
        lines.append("")
        if self.satta_message:
            lines.append("Satta'nın yanıtı: " + self.satta_message)
        lines.append("Ne yapmalı: " + self.hint)
        details = ["HTTP {}".format(self.status)] if self.status else []
        if self.where:
            details.append(self.where)
        if self.request_id:
            details.append("İstek no: " + self.request_id)
        if details:
            lines += ["", "Ayrıntı: " + " · ".join(details)]
        return "\n".join(lines)


def hint_for(status: int, overrides: Optional[Dict[int, str]] = None) -> str:
    if overrides and status in overrides:
        return overrides[status]
    if status in _HINTS:
        return _HINTS[status]
    return _SERVER_HINT if status >= 500 else _OTHER_HINT


class SattaDataError(IntegrationError):
    """Satta'nın yanıtı başarılı ama beklenen biçimde değil."""

    def __init__(self, where: str, problem: str, subject: str = "sipariş verisi"):
        self.where = where
        self.problem = problem
        super().__init__(
            "Satta'dan gelen {} okunamadı.\n\n"
            "Yer: {}\nSorun: {}\n"
            "Ne yapmalı: Satta'nın yanıtı beklenen biçimde değil. {}".format(subject, where, problem, SUPPORT_NO_ID)
        )


def connection_error(action: str, base_url: str, exc: Exception) -> IntegrationError:
    import requests  # yalnızca burada gerekli

    if isinstance(exc, requests.Timeout):
        reason = "Satta zamanında yanıt vermedi."
        hint = "İnternet/VPN bağlantınızı kontrol edip tekrar deneyin. Satta yavaşsa birkaç dakika sonra deneyin."
    else:
        reason = "Satta'ya ulaşılamadı."
        hint = ("İnternet/VPN bağlantınızı ve Ayarlar > Satta bölümündeki adresi ({}) kontrol edin."
                .format(base_url))
    return IntegrationError(
        "{}.\n\nSorun: {}\nNe yapmalı: {}\n\nAyrıntı: {}".format(action.rstrip("."), reason, hint, exc)
    )


def text_field(payload: Any, key: str) -> str:
    value = payload.get(key) if isinstance(payload, dict) else None
    return "" if value is None else str(value).strip()
