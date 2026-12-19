"""LogoBridge.exe (x86, LObjects) istemcisi.

Legacy kalıbı korunur: her iş ayrı bir süreçte çalışır, Logo'ya kullanıcının
kendi hesabıyla giriş yapar, işi bitirip çıkar. Farkı: girdi (şifre dahil)
geçici dosyayla değil stdin ile verilir, diske hiç yazılmaz.

Sözleşme (stdin JSON):
    {"command": "test_connection" | "create_sales_order",
     "credentials": {"logo_user", "logo_password", "firm_no", "period_no"},
     "order": {...}}            # sadece create_sales_order
Çıktı (stdout JSON):
    {"is_success", "message", "error_code", "logical_ref", "fiche_no", "details"}
"""
import json
import logging
import subprocess
from pathlib import Path
from typing import Any, Dict

from app.config.schema import LogoSqlSettings, LogoUserSettings
from app.core.errors import ConfigurationError, IntegrationError
from app.domain.models import LogoOrderResult

log = logging.getLogger(__name__)

BRIDGE_TIMEOUT_SECONDS = 180
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class LogoBridgeClient:
    def __init__(self, executable: Path, sql: LogoSqlSettings, user: LogoUserSettings):
        self._executable = executable
        self._credentials = {
            "logo_user": user.logo_user.strip(),
            "logo_password": user.logo_password,
            "firm_no": int(sql.firm_no),
            "period_no": int(sql.period_no),
        }

    def test_connection(self) -> str:
        return self._run({"command": "test_connection"})["message"]

    def create_sales_order(self, order_payload: Dict[str, Any]) -> LogoOrderResult:
        result = self._run({"command": "create_sales_order", "order": order_payload})
        return LogoOrderResult(fiche_no=str(result.get("fiche_no") or "").strip(), logical_ref=int(result.get("logical_ref") or 0))

    def _run(self, request: Dict[str, Any]) -> Dict[str, Any]:
        if not self._credentials["logo_user"]:
            raise ConfigurationError("Logo kullanıcı adı ayarlarda boş. Ayarlar sayfasından kendi Logo hesabınızı girin.")
        if not self._executable.exists():
            raise ConfigurationError("LogoBridge bulunamadı: {}".format(self._executable))

        stdin_text = json.dumps(dict(request, credentials=self._credentials), ensure_ascii=False)
        try:
            completed = subprocess.run(
                [str(self._executable)],
                input=stdin_text,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=BRIDGE_TIMEOUT_SECONDS,
                creationflags=_NO_WINDOW,
            )
        except subprocess.TimeoutExpired as exc:
            raise IntegrationError("Logo işlemi {} saniyede tamamlanmadı.".format(BRIDGE_TIMEOUT_SECONDS)) from exc
        except OSError as exc:
            raise IntegrationError("LogoBridge başlatılamadı: {}".format(exc)) from exc

        result = _parse(completed.stdout)
        if not result:
            log.error("LogoBridge geçersiz çıktı. stdout=%r stderr=%r", completed.stdout, completed.stderr)
            raise IntegrationError("LogoBridge geçerli bir sonuç döndürmedi.\n{}".format((completed.stderr or "").strip()[:500]))
        if not result.get("is_success"):
            log.error("LogoBridge hata: %s", result)
            raise IntegrationError(_failure_text(result))
        return result


def _parse(stdout: str) -> Dict[str, Any]:
    try:
        parsed = json.loads((stdout or "").strip())
    except ValueError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _failure_text(result: Dict[str, Any]) -> str:
    message = str(result.get("message") or "Logo işlemi başarısız.")
    detail = (result.get("details") or {}).get("logo_error")
    return "{}\n\nLogo: {}".format(message, detail) if detail else message
