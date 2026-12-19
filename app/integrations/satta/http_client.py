"""Satta HTTP istemcisi: oturum (JWT), yeniden giriş ve hata mesajları.

Buyer entegrasyonundaki (get_invoice.py) giriş ve token mantığının aynısı:
POST login.json {"api_user": {"email", "password"}}, token "Authorization"
başlığında olduğu gibi gönderilir, 401/403'te bir kez yeniden giriş yapılır.
"""
import base64
import json
import logging
import time
from typing import Any, Callable, Dict, Iterable, List, Optional

import requests

from app.core.errors import ConfigurationError, IntegrationError
from app.integrations.satta import endpoints

log = logging.getLogger(__name__)

TIMEOUT_SECONDS = 30
_TOKEN_KEYS = ("jwt", "token", "access_token", "auth_token", "id_token")
_TOKEN_CONTAINERS = ("data", "result", "response", "session", "user")
_MESSAGE_KEYS = ("response_message", "message", "error", "error_message", "detail")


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
        self._base_url = base_url.strip().rstrip("/")
        self._email = email.strip()
        self._password = password
        self._token = token.strip()
        self._on_token_changed = on_token_changed
        self._session = requests.Session()

    # --- Oturum ---------------------------------------------------------------
    def login(self) -> str:
        if not self._email or not self._password:
            raise ConfigurationError("Satta e-posta ve şifre ayarlarda boş.")
        response = self._send(
            "POST",
            endpoints.LOGIN,
            json_body={"api_user": {"email": self._email, "password": self._password}},
            authenticated=False,
        )
        token = _extract_token(_safe_json(response))
        if not response.ok or not token:
            raise IntegrationError(_error_text("Satta girişi başarısız oldu", response))
        self._set_token(token)
        return token

    def ensure_token(self) -> str:
        if not self._token or is_token_expired(self._token):
            return self.login()
        return self._token

    # --- İstekler -------------------------------------------------------------
    def get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Any:
        return self._request("GET", path, params=params)

    def post(self, path: str, body: Dict[str, Any]) -> Any:
        return self._request("POST", path, json_body=body)

    def put(self, path: str, body: Dict[str, Any]) -> Any:
        return self._request("PUT", path, json_body=body)

    def _request(self, method: str, path: str, **kwargs) -> Any:
        self.ensure_token()
        response = self._send(method, path, **kwargs)
        if response.status_code in (401, 403):
            self.login()
            response = self._send(method, path, **kwargs)
        if not response.ok:
            raise IntegrationError(_error_text("Satta isteği başarısız oldu ({} {})".format(method, path), response))
        return _safe_json(response)

    def _send(self, method, path, params=None, json_body=None, authenticated=True) -> requests.Response:
        if not self._base_url:
            raise ConfigurationError("Satta URL adresi ayarlarda boş.")
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        if authenticated:
            headers["Authorization"] = self._token
        try:
            return self._session.request(
                method, self._base_url + path, params=params, json=json_body, headers=headers, timeout=TIMEOUT_SECONDS
            )
        except requests.RequestException as exc:
            raise IntegrationError("Satta'ya bağlanılamadı: {}".format(exc)) from exc

    def _set_token(self, token: str) -> None:
        self._token = token
        if self._on_token_changed:
            self._on_token_changed(token)


def _safe_json(response: requests.Response) -> Any:
    try:
        return response.json()
    except ValueError:
        return {}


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


def _error_text(prefix: str, response: requests.Response) -> str:
    payload = _safe_json(response)
    message = ""
    if isinstance(payload, dict):
        message = next((str(payload[k]).strip() for k in _MESSAGE_KEYS if payload.get(k)), "")
        if not message:
            message = _join_errors(payload.get("errors"))
    if not message:
        message = (response.text or "").strip()[:300]
    return "{}. HTTP {}. {}".format(prefix, response.status_code, message).strip()


def _join_errors(errors: Any) -> str:
    if isinstance(errors, list):
        return ", ".join(str(item) for item in errors if item)
    if isinstance(errors, dict):
        values: Iterable[Any] = errors.values()
        flat = [str(v) for value in values for v in (value if isinstance(value, list) else [value]) if v]
        return ", ".join(flat)
    return ""
