"""Ayar şeması: tek doğruluk kaynağı.

Her alanın metadata'sı nerede ve nasıl saklanacağını söyler:
- scope="shared": %PROGRAMDATA% (bilgisayardaki tüm kullanıcılar için ortak)
- scope="user":   %LOCALAPPDATA% (o Windows kullanıcısına özel; herkes kendi Logo hesabıyla girer)
- scope="env":    dosyaya yazılmaz, dosyadan okunmaz; yalnızca ortam değişkeniyle açılır (geliştirme)
- secret=True:    DPAPI ile şifrelenir (ortak alan makine, kişisel alan kullanıcı kapsamında)
- env:            Bu ortam değişkeni tanımlıysa dosyadaki değerin yerine geçer
"""
from dataclasses import dataclass, field

SHARED = "shared"
USER = "user"
ENV_ONLY = "env"


def _f(default, scope: str, secret: bool = False, env: str = ""):
    return field(default=default, metadata={"scope": scope, "secret": secret, "env": env})


@dataclass
class SattaSettings:
    base_url: str = _f("", SHARED, env="SATTA_BASE_URL")
    # Test verisi: ekranda ayarı yok. Eski sürümlerin dosyaya yazdığı değer de dikkate alınmaz.
    use_stub: bool = _f(False, ENV_ONLY, env="SATTA_USE_STUB")
    email: str = _f("", USER, env="SATTA_EMAIL")
    password: str = _f("", USER, secret=True, env="SATTA_PASSWORD")
    # Satta API anahtarı (POST /api/v2/login). Anahtarın kendisi şifreli saklanır;
    # ön eki ve bitiş tarihi ekranda gösterilir.
    api_key: str = _f("", USER, secret=True)
    api_key_prefix: str = _f("", USER)
    api_key_expires_at: str = _f("", USER)


@dataclass
class LogoSqlSettings:
    server: str = _f("", SHARED, env="LOGO_SQL_SERVER")
    database: str = _f("", SHARED, env="LOGO_SQL_DATABASE")
    db_username: str = _f("", SHARED, env="LOGO_SQL_USER")
    db_password: str = _f("", SHARED, secret=True, env="LOGO_SQL_PASSWORD")
    odbc_driver: str = _f("SQL Server", SHARED, env="LOGO_ODBC_DRIVER")
    firm_no: int = _f(1, SHARED, env="LOGO_FIRM_NO")
    period_no: int = _f(1, SHARED, env="LOGO_PERIOD_NO")
    use_demo: bool = _f(False, ENV_ONLY, env="LOGO_USE_DEMO")

    @property
    def is_configured(self) -> bool:
        return bool(self.server.strip() and self.database.strip())


@dataclass
class LogoUserSettings:
    logo_user: str = _f("", USER, env="LOGO_USER")
    logo_password: str = _f("", USER, secret=True, env="LOGO_PASSWORD")


@dataclass
class AppSettings:
    satta: SattaSettings = field(default_factory=SattaSettings)
    logo_sql: LogoSqlSettings = field(default_factory=LogoSqlSettings)
    logo_user: LogoUserSettings = field(default_factory=LogoUserSettings)
