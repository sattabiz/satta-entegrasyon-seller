"""Logo'dan katalog, müşteri ve sipariş numarası okuma."""
from datetime import date, datetime
from typing import Any, List, Optional, Sequence

from app.config.schema import LogoSqlSettings
from app.core.errors import IntegrationError
from app.domain.models import CatalogItem, Customer, ShipAddress
from app.integrations.logo import queries
from app.integrations.logo.connection import describe_sql_error, open_connection
from app.domain.logo_order import RED_NO_COLUMN
from app.integrations.logo.tables import LogoTables

try:  # Python 3.8: typing.Protocol mevcut
    from typing import Protocol
except ImportError:  # pragma: no cover
    Protocol = object  # type: ignore


class CatalogRepository(Protocol):
    def all_products(self) -> List[CatalogItem]: ...

    def past_items(self, customer_ref: int) -> List[CatalogItem]: ...

    def ordering_customers(self) -> List[Customer]: ...

    def customer_by_code(self, code: str) -> Optional[Customer]: ...

    def ship_addresses(self, customer_ref: int) -> List[ShipAddress]: ...

    def order_ship_ref(self, logical_ref: int) -> int: ...

    def order_fiche_no(self, logical_ref: int) -> str: ...

    def order_logical_ref(self, fiche_no: str) -> int: ...

    def red_no_max_length(self) -> Optional[int]: ...


class SqlCatalogRepository:
    def __init__(self, sql: LogoSqlSettings):
        self._sql = sql
        self._tables = LogoTables(sql.firm_no, sql.period_no)
        self._reference_column = RED_NO_COLUMN

    def all_products(self) -> List[CatalogItem]:
        rows = self._fetch(queries.catalog_query(self._tables, self._reference_column, for_customer=False))
        return [_catalog_item(row) for row in rows]

    def past_items(self, customer_ref: int) -> List[CatalogItem]:
        sql = queries.catalog_query(self._tables, self._reference_column, for_customer=True)
        return [_catalog_item(row) for row in self._fetch(sql, customer_ref)]

    def ordering_customers(self) -> List[Customer]:
        rows = self._fetch(queries.ordering_customers_query(self._tables))
        return [Customer(ref=int(r[0]), code=_text(r[1]), name=_text(r[2])) for r in rows]

    def customer_by_code(self, code: str) -> Optional[Customer]:
        rows = self._fetch(queries.customer_by_code_query(self._tables), code)
        return Customer(ref=int(rows[0][0]), code=_text(rows[0][1]), name=_text(rows[0][2])) if rows else None

    def ship_addresses(self, customer_ref: int) -> List[ShipAddress]:
        rows = self._fetch(queries.ship_addresses_query(self._tables), customer_ref, customer_ref)
        return [
            ShipAddress(
                ref=int(r[0]),
                code=_text(r[1]),
                name=_text(r[2]),
                last_used=_as_date(r[3]),
                address=", ".join(part for part in (_text(r[4]), _text(r[5])) if part),
            )
            for r in rows
        ]

    def order_ship_ref(self, logical_ref: int) -> int:
        rows = self._fetch(queries.order_ship_ref_query(self._tables), logical_ref)
        return int(rows[0][0] or 0) if rows else 0

    def order_fiche_no(self, logical_ref: int) -> str:
        rows = self._fetch(queries.order_fiche_no_query(self._tables), logical_ref)
        return _text(rows[0][0]) if rows else ""

    def order_logical_ref(self, fiche_no: str) -> int:
        rows = self._fetch(queries.order_logical_ref_query(self._tables), fiche_no)
        return int(rows[0][0]) if rows and rows[0][0] is not None else 0

    def red_no_max_length(self) -> Optional[int]:
        """Doküman İzleme No sütununun karakter sınırı; okunamazsa None."""
        rows = self._fetch(queries.column_max_length_query(), self._tables.orfiche, RED_NO_COLUMN)
        value = rows[0][0] if rows else None
        return int(value) if value is not None and int(value) > 0 else None

    def _fetch(self, sql: str, *params: Any) -> Sequence[Sequence[Any]]:
        with open_connection(self._sql) as connection:
            cursor = connection.cursor()
            try:
                cursor.execute(sql, *params)
                return cursor.fetchall()
            except Exception as exc:  # noqa: BLE001 - pyodbc.Error dahil
                raise IntegrationError(describe_sql_error(exc, self._sql)) from exc


def _catalog_item(row: Sequence[Any]) -> CatalogItem:
    values = dict(zip(queries.CATALOG_COLUMNS, row))
    return CatalogItem(
        item_ref=int(values["item_ref"]),
        code=_text(values["code"]),
        name=_text(values["name"]),
        unit=_text(values["unit"]),
        vat_rate=float(values["vat_rate"]) if values["vat_rate"] is not None else None,
        last_order_no=_text(values["last_order_no"]),
        last_order_date=_as_date(values["last_order_date"]),
        last_red_no=_text(values["last_red_no"]),
        last_customer_ref=int(values["last_customer_ref"]) if values["last_customer_ref"] is not None else None,
        last_customer_name=_text(values["last_customer_name"]),
    )


def _text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _as_date(value: Any) -> Optional[date]:
    if isinstance(value, datetime):
        return value.date()
    return value if isinstance(value, date) else None
