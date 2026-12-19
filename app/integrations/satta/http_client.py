"""Satta HTTP istemcisi: oturum (JWT), yeniden giriş ve hata mesajları.

Buyer entegrasyonundaki (get_invoice.py) giriş ve token mantığının aynısı:
POST <adres>/api/v1/login.json {"api_user": {"email", "password"}}, token
"Authorization" başlığında olduğu gibi gönderilir, 401/403'te bir kez yeniden
giriş yapılır.

Satta hata durumunu bazen HTTP 200 ile, gövdedeki "status" alanında döner
(ör. hatalı girişte {"status": 401, "response_message": "Giriş başarısız."}).
Bu yüzden durum kodu olarak önce gövdedeki değere bakılır.

Hata metinleri errors.py'de kurulur: Satta'nın response_message'ı, katibe öneri
ve destek için request_id birlikte gösterilir.
"""
import base64
import json
import logging
import re
import time
from typing import Any, Callable, Dict, Iterable, List, Optional
from urllib.parse import urlsplit

import requests

from app.core.errors import ConfigurationError
from app.integrations.satta import endpoints
from app.integrations.satta.errors import SattaApiError, connection_error, hint_for, text_field

log = logging.getLogger(__name__)

TIMEOUT_SECONDS = 30
_TOKEN_KEYS = ("jwt", "token", "access_token", "auth_token", "id_token")
_TOKEN_CONTAINERS = ("data", "result", "response", "session", "user")
_MESSAGE_KEYS = ("response_message", "message", "error", "error_message", "detail")
LOGIN_ACTION = "Satta'ya giriş yapılamadı"


_API_PATH = re.compile(r"/api(?:[/-].*)?$", re.IGNORECASE)
_AUTH_FAILED = (401, 403)


def normalize_base_url(text: str) -> str:
    """Kullanıcının girdiği adresi "https://alan.adi" biçimine getirir.

    "test.satta.biz", "https://test.satta.biz/" ve login linkinin tamamı
    ("https://test.satta.biz/api/v1/login.json") aynı sonucu verir.
    """
    value = (text or "").strip()
    if not value:
        return ""
    if "://" not in value:
        value = "https://" + value
    parts = urlsplit(value)
    path = _API_PATH.sub("", parts.path).rstrip("/")
    return "{}://{}{}".format(parts.scheme.lower(), parts.netloc.lower(), path)


def is_token_expired(token: str, leeway_seconds: int = 60) -> bool:
    try:
        payload_b64 = token.split(".")[1]
        payload_b64 += "=" * (-len(payload_b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(payload_b64).decode("utf-8"))
        return time.time() >= float(payload["exp"]) - leeway_seconds
    except Exception:  # noqa: BLE001 - çözülemeyen token süresi dolmuş sayılır
        return True


class SattaHttpClient:
    def __init__(
        self,
        base_url: str,
        email: str,
        password: str,
        token: str = "",
        on_token_changed: Optional[Callable[[str], None]] = None,
    ):
        self._base_url = normalize_base_url(base_url) or endpoints.DEFAULT_BASE_URL
        self._email = email.strip()
        self._password = password
        self._token = token.strip()
        self._on_token_changed = on_token_changed
        self._session = requests.Session()

    # --- Oturum ---------------------------------------------------------------
    def login(self) -> str:
        if not self._email or not self._password:
            raise ConfigurationError(
                "Satta e-posta adresi veya şifresi girilmemiş.\n\n"
                "Ne yapmalı: Ayarlar > Satta bölümünde e-posta ve şifrenizi girip 'Giriş Yap' ile deneyin."
            )
        response = self._send(
            "POST",
            endpoints.LOGIN,
            json_body={"api_user": {"email": self._email, "password": self._password}},
            authenticated=False,
            action=LOGIN_ACTION,
        )
        if _status(response) >= 400:
            # Girişte 403 de "hesap bilgisi kabul edilmedi" anlamına gelir.
            raise _api_error(LOGIN_ACTION, "POST " + endpoints.LOGIN, response, {403: hint_for(401)})
        token = _extract_token(_safe_json(response))
        if not token:
            raise SattaApiError(
                LOGIN_ACTION,
                _status(response),
                "Giriş yanıtında oturum anahtarı (token) yok.",
                text_field(_safe_json(response), "request_id"),
                "POST " + endpoints.LOGIN,
                "Satta adresinin doğru olduğunu kontrol edin. " + hint_for(0),
            )
        self._set_token(token)
        return token

    @property
    def base_url(self) -> str:
        return self._base_url

    def ensure_token(self) -> str:
        if not self._token or is_token_expired(self._token):
            return self.login()
        return self._token

    # --- İstekler -------------------------------------------------------------
    # action: hata olursa katibe gösterilecek "ne yapılamadı" cümlesi.
    # hints: bu işleme özel öneriler (durum kodu -> metin).
    def get(self, path: str, params: Optional[Dict[str, Any]] = None, action: str = "", hints=None) -> Any:
        return self._request("GET", path, action, hints, params=params)

    def post(self, path: str, body: Dict[str, Any], action: str = "", hints=None) -> Any:
        return self._request("POST", path, action, hints, json_body=body)

    def put(self, path: str, body: Dict[str, Any], action: str = "", hints=None) -> Any:
        return self._request("PUT", path, action, hints, json_body=body)

    def _request(self, method: str, path: str, action: str, hints: Optional[Dict[int, str]], **kwargs) -> Any:
        action = action or "Satta isteği tamamlanamadı"
        self.ensure_token()
        response = self._send(method, path, action=action, **kwargs)
        if _status(response) in _AUTH_FAILED:
            self.login()
            response = self._send(method, path, action=action, **kwargs)
        if _status(response) >= 400:
            raise _api_error(action, "{} {}".format(method, path), response, hints)
        return _safe_json(response)

    def _send(
        self, method, path, params=None, json_body=None, authenticated=True, action: str = ""
    ) -> requests.Response:
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        if authenticated:
            headers["Authorization"] = self._token
        try:
            return self._session.request(
                method, self._base_url + path, params=params, json=json_body, headers=headers, timeout=TIMEOUT_SECONDS
            )
        except requests.RequestException as exc:
            raise connection_error(action or "Satta isteği tamamlanamadı", self._base_url, exc) from exc

    def _set_token(self, token: str) -> None:
        self._token = token
        if self._on_token_changed:
            self._on_token_changed(token)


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


def _extract_token(payload: Any) -> str:
    if not isinstance(payload, dict):
        return ""
    containers: List[Dict[str, Any]] = [payload]
    containers += [payload[key] for key in _TOKEN_CONTAINERS if isinstance(payload.get(key), dict)]
    for container in containers:
        for key in _TOKEN_KEYS:
            value = str(container.get(key) or "").strip()
            if value:
                return value
    return ""


def _api_error(
    action: str, where: str, response: requests.Response, hints: Optional[Dict[int, str]] = None
) -> SattaApiError:
    status = _status(response)
    payload = _safe_json(response)
    return SattaApiError(
        action,
        status,
        _satta_message(response, payload),
        text_field(payload, "request_id"),
        where,
        hint_for(status, hints),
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
