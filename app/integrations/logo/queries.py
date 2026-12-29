"""Katalog SQL sorguları (middleware.md: Catalogue query, agent-brief: Logo catalogue query).

- Satış siparişleri: ORFICHE.TRCODE = 1, ürün satırları: ORFLINE.LINETYPE = 0
- Join: ORFLINE.ORDFICHEREF -> ORFICHE.LOGICALREF, ORFLINE.STOCKREF -> ITEMS.LOGICALREF,
        ORFICHE.CLIENTREF -> CLCARD.LOGICALREF
- Ürün başına tek satır, son siparişiyle (en yeni DATE_, eşitlikte en yeni kayıt)
- Geçmiş ürünler: müşterinin LOGICALREF'i ile filtrelenir
- Tüm ürünler: ITEMS'tan başlar, varsa son sipariş eklenir
Sadece okuma yapılır; NOLOCK ile Logo kullanıcıları kilitlenmez.
"""
from app.integrations.logo.tables import LogoTables

CATALOG_COLUMNS = (
    "item_ref", "code", "name", "unit", "vat_rate",
    "last_order_no", "last_order_date", "last_red_no", "last_customer_ref", "last_customer_name",
)


def catalog_query(tables: LogoTables, reference_column: str, for_customer: bool) -> str:
    """for_customer=True: Geçmiş ürünler (tek parametre: CLCARD.LOGICALREF)."""
    customer_filter = "AND F.CLIENTREF = ?" if for_customer else ""
    item_join = "INNER JOIN" if for_customer else "LEFT JOIN"
    return """
WITH last_order AS (
    SELECT
        L.STOCKREF,
        F.FICHENO,
        F.DATE_,
        F.{ref} AS REFERENCE_NO,
        F.CLIENTREF,
        ROW_NUMBER() OVER (PARTITION BY L.STOCKREF ORDER BY F.DATE_ DESC, F.LOGICALREF DESC) AS RN
    FROM {orfline} L WITH (NOLOCK)
    INNER JOIN {orfiche} F WITH (NOLOCK) ON F.LOGICALREF = L.ORDFICHEREF
    WHERE F.TRCODE = 1 AND L.LINETYPE = 0 {customer_filter}
)
SELECT
    I.LOGICALREF   AS item_ref,
    I.CODE         AS code,
    I.NAME         AS name,
    U.CODE         AS unit,
    I.VAT          AS vat_rate,
    LO.FICHENO     AS last_order_no,
    LO.DATE_       AS last_order_date,
    LO.REFERENCE_NO AS last_red_no,
    C.LOGICALREF   AS last_customer_ref,
    C.DEFINITION_  AS last_customer_name
FROM {items} I WITH (NOLOCK)
{item_join} last_order LO ON LO.STOCKREF = I.LOGICALREF AND LO.RN = 1
LEFT JOIN {clcard} C WITH (NOLOCK) ON C.LOGICALREF = LO.CLIENTREF
LEFT JOIN {unitsetl} U WITH (NOLOCK) ON U.UNITSETREF = I.UNITSETREF AND U.MAINUNIT = 1
ORDER BY CASE WHEN LO.DATE_ IS NULL THEN 1 ELSE 0 END, LO.DATE_ DESC, I.NAME
""".format(
        ref=reference_column,
        orfline=tables.orfline,
        orfiche=tables.orfiche,
        items=tables.items,
        clcard=tables.clcard,
        unitsetl=tables.unitsetl,
        customer_filter=customer_filter,
        item_join=item_join,
    ).strip()


def ordering_customers_query(tables: LogoTables) -> str:
    """Geçmiş ürünler sekmesindeki müşteri listesi: satış siparişi olan cariler."""
    return """
SELECT C.LOGICALREF AS ref, C.CODE AS code, C.DEFINITION_ AS name
FROM {clcard} C WITH (NOLOCK)
WHERE EXISTS (
    SELECT 1 FROM {orfiche} F WITH (NOLOCK) WHERE F.CLIENTREF = C.LOGICALREF AND F.TRCODE = 1
)
ORDER BY C.DEFINITION_
""".format(clcard=tables.clcard, orfiche=tables.orfiche).strip()


def customer_by_code_query(tables: LogoTables) -> str:
    """Satta'daki cari kodu (client_erp_id) ile Logo carisi."""
    return "SELECT LOGICALREF AS ref, CODE AS code, DEFINITION_ AS name FROM {} WITH (NOLOCK) WHERE CODE = ?".format(
        tables.clcard
    )


def ship_addresses_query(tables: LogoTables) -> str:
    """Carinin kullanımdaki (ACTIVE = 0) sevkiyat adresleri; satış siparişinde en son kullanılan önce.

    Parametreler: CLCARD.LOGICALREF (iki kez).
    """
    return """
SELECT S.LOGICALREF AS ref, S.CODE AS code, S.NAME AS name, U.LAST_DATE AS last_used, S.ADDR1 AS addr1, S.CITY AS city
FROM {shipinfo} S WITH (NOLOCK)
LEFT JOIN (
    SELECT SHIPINFOREF, MAX(DATE_) AS LAST_DATE, MAX(LOGICALREF) AS LAST_REF
    FROM {orfiche} WITH (NOLOCK)
    WHERE CLIENTREF = ? AND TRCODE = 1 AND SHIPINFOREF > 0
    GROUP BY SHIPINFOREF
) U ON U.SHIPINFOREF = S.LOGICALREF
WHERE S.CLIENTREF = ? AND S.ACTIVE = 0
ORDER BY CASE WHEN U.LAST_DATE IS NULL THEN 1 ELSE 0 END, U.LAST_DATE DESC, U.LAST_REF DESC, S.CODE
""".format(shipinfo=tables.shipinfo, orfiche=tables.orfiche).strip()


def order_ship_ref_query(tables: LogoTables) -> str:
    """Siparişe yazılmış sevkiyat adresi (SHIPINFO.LOGICALREF)."""
    return "SELECT SHIPINFOREF FROM {} WITH (NOLOCK) WHERE LOGICALREF = ?".format(tables.orfiche)


def order_fiche_no_query(tables: LogoTables) -> str:
    return "SELECT FICHENO FROM {} WITH (NOLOCK) WHERE LOGICALREF = ?".format(tables.orfiche)


def order_logical_ref_query(tables: LogoTables) -> str:
    """Fiş numarasıyla satış siparişinin LOGICALREF'i (bridge referansı okuyamazsa)."""
    return "SELECT LOGICALREF FROM {} WITH (NOLOCK) WHERE FICHENO = ? AND TRCODE = 1 ORDER BY LOGICALREF DESC".format(
        tables.orfiche
    )


def column_max_length_query() -> str:
    """Bir sütunun karakter sınırı (parametreler: tablo adı, sütun adı)."""
    return (
        "SELECT CHARACTER_MAXIMUM_LENGTH FROM INFORMATION_SCHEMA.COLUMNS "
        "WHERE TABLE_NAME = ? AND COLUMN_NAME = ?"
    )
