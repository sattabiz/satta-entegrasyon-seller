"""Satta HTTP istemcisi: API anahtarı, yeniden giriş ve hata mesajları.

Giriş: POST <adres>/api/v2/login {"email", "password", "name"} -> 201, "api_key".
Anahtar 30 gün geçerlidir ve her giriş yeni bir anahtar oluşturur (hesap başına
en fazla 10 aktif anahtar). Bu yüzden:
- anahtar ayarlarda saklanır, her istekte giriş yapılmaz;
- anahtar yoksa ya da süresi dolmak üzereyse (api_key.RENEW_BEFORE) yeni alınır;
- Satta 401 dönerse (anahtar iptal edilmiş vb.) bu istemcinin ömründe yalnızca
  bir kez yeniden giriş yapılır; anahtar üretimi döngüye girmez.

Satta hata durumunu bazen HTTP 200 ile, gövdedeki "status" alanında döner. Bu
yüzden durum kodu olarak önce gövdedeki değere bakılır.

Hata metinleri errors.py'de kurulur: Satta'nın response_message'ı, katibe öneri
ve destek için request_id birlikte gösterilir.
"""
import logging
import re
from typing import Any, Callable, Dict, Iterable, Optional, Tuple
from urllib.parse import urlsplit

import requests

from app.core.errors import ConfigurationError
from app.integrations.satta import endpoints
from app.integrations.satta.api_key import ApiKey
from app.integrations.satta.errors import SUPPORT, SattaApiError, connection_error, hint_for, text_field

log = logging.getLogger(__name__)

TIMEOUT_SECONDS = 30
_MESSAGE_KEYS = ("response_message", "message", "error", "error_message", "detail")
_API_PATH = re.compile(r"/api(?:[/-].*)?$", re.IGNORECASE)
_KEY_REJECTED = 401

LOGIN_ACTION = "Satta'ya giriş yapılamadı"
_LOGIN_HINTS = {
    401: "E-posta veya şifre hatalı ya da hesabınız giriş yapamıyor (onaylanmamış, kilitli veya engelli). "
         "Ayarlar > Satta bölümünde bilgilerinizi kontrol edin. Hatalı denemeler hesabı kilitleyebilir. "
         "Satta'ya Google ile giriş yapıyorsanız şifreniz yoktur; anahtarı Satta'daki "
         "'API Anahtarları' sayfasından oluşturmanız gerekir.",
    422: "Hesabınızda 10 aktif API anahtarı var. Satta'daki 'API Anahtarları' sayfasından "
         "kullanmadığınız bir anahtarı iptal edip tekrar deneyin.",
}


def normalize_base_url(text: str) -> str:
    """Kullanıcının girdiği adresi "https://alan.adi" biçimine getirir.

    "test.satta.biz", "https://test.satta.biz/" ve login linkinin tamamı
    ("https://test.satta.biz/api/v2/login") aynı sonucu verir.
    """
    value = (text or "").strip()
    if not value:
        return ""
    if "://" not in value:
        value = "https://" + value
    parts = urlsplit(value)
    path = _API_PATH.sub("", parts.path).rstrip("/")
    return "{}://{}{}".format(parts.scheme.lower(), parts.netloc.lower(), path)


class SattaHttpClient:
    def __init__(
        self,
        base_url: str,
        email: str,
        password: str,
        api_key: Optional[ApiKey] = None,
        on_api_key_changed: Optional[Callable[[ApiKey], None]] = None,
    ):
        self._base_url = normalize_base_url(base_url) or endpoints.DEFAULT_BASE_URL
        self._email = email.strip()
        self._password = password
        self._api_key = api_key or ApiKey()
        self._on_api_key_changed = on_api_key_changed
        self._relogged_after_reject = False
        self._session = requests.Session()

    # --- Oturum ---------------------------------------------------------------
    def login(self) -> ApiKey:
        """Yeni bir API anahtarı alır ve saklar (on_api_key_changed)."""
        if not self._email or not self._password:
            raise ConfigurationError(
                "Satta e-posta adresi veya şifresi girilmemiş.\n\n"
                "Ne yapmalı: Ayarlar > Satta bölümünde e-posta ve şifrenizi girip 'Giriş Yap' ile deneyin."
            )
        where = "POST " + endpoints.LOGIN
        response = self._send(
            "POST",
            endpoints.LOGIN,
            json_body={"email": self._email, "password": self._password, "name": endpoints.API_KEY_NAME},
            authenticated=False,
            action=LOGIN_ACTION,
        )
        if _status(response) >= 400:
            raise _api_error(LOGIN_ACTION, where, response, _LOGIN_HINTS)
        payload = _safe_json(response)
        api_key = ApiKey.from_login_response(payload)
        if not api_key.key:
            raise SattaApiError(
                LOGIN_ACTION,
                _status(response),
                "Giriş yanıtında API anahtarı (api_key) yok.",
                text_field(payload, "request_id"),
                where,
                "Ayarlar'daki Satta adresinin doğru olduğunu kontrol edin. " + SUPPORT,
            )
        self._set_api_key(api_key)
        log.info("Satta API anahtarı alındı: %s… (bitiş: %s)", api_key.prefix, api_key.expires_at or "?")
        return api_key

    @property
    def base_url(self) -> str:
        return self._base_url

    @property
    def api_key(self) -> ApiKey:
        return self._api_key

    def ensure_api_key(self) -> ApiKey:
        if not self._api_key.is_usable():
            return self.login()
        return self._api_key

    # --- İstekler -------------------------------------------------------------
    # action: hata olursa katibe gösterilecek "ne yapılamadı" cümlesi.
    # hints: bu işleme özel öneriler (durum kodu -> metin).
    def get(self, path: str, params: Optional[Dict[str, Any]] = None, action: str = "", hints=None) -> Any:
        return self._request("GET", path, action, hints, params=params)

    def post(self, path: str, body: Dict[str, Any], action: str = "", hints=None) -> Any:
        return self._request("POST", path, action, hints, json_body=body)

    def put(self, path: str, body: Dict[str, Any], action: str = "", hints=None) -> Any:
        return self._request("PUT", path, action, hints, json_body=body)

    def patch(self, path: str, body: Dict[str, Any], action: str = "", hints=None) -> Any:
        return self._request("PATCH", path, action, hints, json_body=body)

    def post_allowing(
        self, path: str, body: Dict[str, Any], allowed: Iterable[int], action: str = "", hints=None
    ) -> Tuple[int, Any]:
        """POST; allowed içindeki hata durumları (ör. 409) hata sayılmaz. (durum, gövde) döner."""
        return self._request("POST", path, action, hints, allowed=tuple(allowed), with_status=True, json_body=body)

    def _request(
        self,
        method: str,
        path: str,
        action: str,
        hints: Optional[Dict[int, str]],
        allowed: Tuple[int, ...] = (),
        with_status: bool = False,
        **kwargs
    ) -> Any:
        action = action or "Satta isteği tamamlanamadı"
        self.ensure_api_key()
        response = self._send(method, path, action=action, **kwargs)
        if _status(response) == _KEY_REJECTED and not self._relogged_after_reject:
            # Anahtar iptal edilmiş ya da süresi Satta'da dolmuş olabilir: bir kez yenile.
            self._relogged_after_reject = True
            self.login()
            response = self._send(method, path, action=action, **kwargs)
        status = _status(response)
        if status >= 400 and status not in allowed:
            raise _api_error(action, "{} {}".format(method, path), response, hints)
        return (status, _safe_json(response)) if with_status else _safe_json(response)

    def _send(
        self, method, path, params=None, json_body=None, authenticated=True, action: str = ""
    ) -> requests.Response:
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        if authenticated:
            headers[endpoints.AUTH_HEADER] = endpoints.AUTH_VALUE.format(key=self._api_key.key)
        try:
            return self._session.request(
                method, self._base_url + path, params=params, json=json_body, headers=headers, timeout=TIMEOUT_SECONDS
            )
        except requests.RequestException as exc:
            raise connection_error(action or "Satta isteği tamamlanamadı", self._base_url, exc) from exc

    def _set_api_key(self, api_key: ApiKey) -> None:
        self._api_key = api_key
        if self._on_api_key_changed:
            self._on_api_key_changed(api_key)


def _safe_json(response: requests.Response) -> Any:
    try:
        return response.json()
    except ValueError:
        return {}


def _status(response: requests.Response) -> int:
    """Gövdede hata durumu (>= 400) varsa onu, yoksa HTTP durum kodunu döner."""
    payload = _safe_json(response)
    if isinstance(payload, dict):
        try:
            body_status = int(payload.get("status"))
        except (TypeError, ValueError):
            body_status = 0
        if body_status >= 400:
            return body_status
    return response.status_code


def _api_error(
    action: str, where: str, response: requests.Response, hints: Optional[Dict[int, str]] = None
) -> SattaApiError:
    status = _status(response)
    payload = _safe_json(response)
    hint = hint_for(status, hints)
    retry_after = (response.headers.get("Retry-After") or "").strip()
    if status == 429 and retry_after.isdigit():
        hint = "Satta'ya kısa sürede çok fazla istek gitti. {} saniye bekleyip tekrar deneyin.".format(retry_after)
    return SattaApiError(
        action,
        status,
        _satta_message(response, payload),
        text_field(payload, "request_id"),
        where,
        hint,
    )


def _satta_message(response: requests.Response, payload: Any) -> str:
    if isinstance(payload, dict):
        message = next((str(payload[k]).strip() for k in _MESSAGE_KEYS if payload.get(k)), "")
        message = message or _join_errors(payload.get("errors"))
        if message:
            return message
    text = (response.text or "").strip()
    if text.startswith("<"):  # Rails hata sayfası vb.: HTML'i katibe göstermeyiz
        return "Satta beklenen veri yerine bir web sayfası döndürdü (adres veya API yolu hatalı olabilir)."
    return text[:300]


def _join_errors(errors: Any) -> str:
    if isinstance(errors, list):
        return ", ".join(str(item) for item in errors if item)
    if isinstance(errors, dict):
        values: Iterable[Any] = errors.values()
        flat = [str(v) for value in values for v in (value if isinstance(value, list) else [value]) if v]
        return ", ".join(flat)
    return ""
