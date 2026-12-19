"""Logo SQL Server bağlantısı (pyodbc, sadece okuma)."""
import contextlib
from typing import Iterator

from app.config.schema import LogoSqlSettings
from app.core.errors import ConfigurationError, IntegrationError

CONNECT_TIMEOUT_SECONDS = 5


def connection_string(settings: LogoSqlSettings) -> str:
    if not settings.is_configured:
        raise ConfigurationError("Logo SQL Server ve Database alanları ayarlarda boş.")
    parts = [
        "DRIVER={{{}}}".format(settings.odbc_driver or "SQL Server"),
        "SERVER={}".format(settings.server.strip()),
        "DATABASE={}".format(settings.database.strip()),
    ]
    if settings.db_username.strip():
        parts += ["UID={}".format(settings.db_username.strip()), "PWD={}".format(settings.db_password)]
    else:
        parts.append("Trusted_Connection=yes")
    return ";".join(parts) + ";"


@contextlib.contextmanager
def open_connection(settings: LogoSqlSettings) -> Iterator["object"]:
    try:
        import pyodbc
    except ImportError as exc:
        raise IntegrationError("pyodbc modülü yüklü değil; Logo veritabanına bağlanılamaz.") from exc

    try:
        connection = pyodbc.connect(connection_string(settings), timeout=CONNECT_TIMEOUT_SECONDS)
    except pyodbc.Error as exc:
        raise IntegrationError(describe_sql_error(exc, settings)) from exc
    try:
        yield connection
    finally:
        connection.close()


def describe_sql_error(exc: Exception, settings: LogoSqlSettings) -> str:
    """Buyer entegrasyonundaki bağlantı hatası ipuçları."""
    text = str(exc)
    lowered = text.lower()
    if "18456" in text or "login failed" in lowered or "giriş başarısız" in lowered:
        hint = "SQL kullanıcı adı veya şifresi hatalı."
    elif "4060" in text or "cannot open database" in lowered:
        hint = "'{}' veritabanı bulunamadı ya da kullanıcının erişim yetkisi yok.".format(settings.database)
    elif "08001" in text or "server does not exist" in lowered or "timeout" in lowered or "tcp provider" in lowered:
        hint = "'{}' sunucusuna ulaşılamadı. Sunucu adını, SQL servisini ve güvenlik duvarını kontrol edin.".format(
            settings.server
        )
    elif "driver" in lowered or "data source name not found" in lowered:
        hint = "'{}' ODBC sürücüsü bulunamadı.".format(settings.odbc_driver)
    elif "208" in text or "invalid object name" in lowered or "geçersiz nesne adı" in lowered:
        hint = "Logo tablosu bulunamadı. Firma ve dönem numaralarını kontrol edin."
    elif "207" in text or "invalid column name" in lowered:
        hint = "Logo tablosunda beklenen sütun yok. Reference No alanı ayarını kontrol edin."
    else:
        hint = "Logo veritabanı hatası."
    return "{}\n\nTeknik ayrıntı: {}".format(hint, text)
