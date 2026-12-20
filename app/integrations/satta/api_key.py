"""Satta API anahtarı (POST /api/v2/login yanıtı)."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

# Süresi dolmadan bu kadar önce yeni anahtar alınır (gece yarısı dolan anahtarla
# gün içinde hata almamak için).
RENEW_BEFORE = timedelta(days=1)


@dataclass
class ApiKey:
    key: str = ""
    prefix: str = ""          # token_prefix: Satta'daki "API Anahtarları" sayfasında görünen kısım
    expires_at: str = ""      # ISO 8601, ör. 2027-01-18T14:05:12.345+03:00

    @classmethod
    def from_login_response(cls, payload: Any) -> "ApiKey":
        data = payload if isinstance(payload, dict) else {}
        return cls(
            key=_text(data.get("api_key")),
            prefix=_text(data.get("token_prefix")),
            expires_at=_text(data.get("expires_at")),
        )

    @property
    def expires(self) -> Optional[datetime]:
        return parse_time(self.expires_at)

    def is_usable(self, now: Optional[datetime] = None) -> bool:
        """Anahtar var ve süresinin dolmasına RENEW_BEFORE'dan fazla var mı?

        Bitiş tarihi bilinmiyorsa anahtar geçerli sayılır; Satta 401 dönerse yenilenir.
        """
        if not self.key:
            return False
        expires = self.expires
        if expires is None:
            return True
        return (now or datetime.now(timezone.utc)) < expires - RENEW_BEFORE


def parse_time(text: str) -> Optional[datetime]:
    value = (text or "").strip()
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _text(value: Any) -> str:
    return "" if value is None else str(value).strip()
