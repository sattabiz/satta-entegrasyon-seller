"""Ayarlar sayfasındaki bağlantı testleri (arka planda çalışır)."""
from app.config.schema import AppSettings
from app.integrations.logo.connection import open_connection
from app.integrations.logo.tables import LogoTables
from app.services.context import build_logo_writer


def test_logo(settings: AppSettings) -> str:
    """Önce SQL (tablo erişimi dahil), sonra LObjects girişi; buyer'daki sırayla."""
    sql = settings.logo_sql
    if sql.use_demo:
        return build_logo_writer(settings).test_connection()

    tables = LogoTables(sql.firm_no, sql.period_no)
    with open_connection(sql) as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT COUNT(*) FROM {} WITH (NOLOCK)".format(tables.items))
        item_count = cursor.fetchone()[0]
        cursor.execute("SELECT TOP 1 1 FROM {} WITH (NOLOCK)".format(tables.orfiche))

    bridge_message = build_logo_writer(settings).test_connection()
    return "SQL bağlantısı başarılı ({} tablosunda {} ürün).\n{}".format(tables.items, item_count, bridge_message)
