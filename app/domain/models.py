"""Uygulamanın kendi veri modelleri.

Satta JSON'u ve Logo SQL satırları bu modellere dönüştürülür (mappers); ekranlar
ve servisler yalnızca bu modelleri tanır.
"""
from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List, Optional


@dataclass
class OrderLine:
    """Satta sipariş kalemi (products_proposals)."""

    id: int                                       # products_proposal_id
    position: int
    name: str                                     # Satta'daki metin; KPT ise müşterinin yazdığı ürün metni
    amount: float
    unit: str                                     # Satta'da girilen birim
    description: str = ""
    category_id: Optional[int] = None
    tax_rate: Optional[float] = None
    seller_company_product_id: Optional[int] = None
    erp_id: str = ""                              # eşleşen ürünün Logo malzeme kodu (ITEMS.CODE)
    product_name: str = ""                        # eşleşen ürünün adı
    product_unit: str = ""                        # eşleşen ürünün birimi (Logo'dan)
    product_is_stock: bool = False                # company_product.stock_item
    stock_ticked: bool = False                    # katip KPT satırını elle "Stok" işaretledi
    red_no: str = ""

    @property
    def is_matched(self) -> bool:
        return self.seller_company_product_id is not None

    @property
    def is_stock(self) -> bool:
        return self.product_is_stock or self.stock_ticked

    @property
    def needs_match(self) -> bool:
        return not self.is_stock and not self.is_matched

    @property
    def goes_to_logo(self) -> bool:
        """Tip 1 kalem: stok değil, Logo siparişine girer."""
        return not self.is_stock

    @property
    def stock_editable(self) -> bool:
        """Stok kutusunu katip sadece eşleşmemiş (KPT) kalemlerde değiştirebilir."""
        return not self.is_matched

    @property
    def display_product(self) -> str:
        if self.is_matched and self.product_name:
            return "{} · {}".format(self.product_name, self.erp_id) if self.erp_id else self.product_name
        return self.name


@dataclass
class Order:
    id: int
    order_no: str
    customer_name: str
    order_date: Optional[date]
    client_erp_id: Optional[int] = None           # CLCARD.LOGICALREF (katiplerin Logo veritabanı)
    logo_order_no: str = ""                       # boşsa "Logo'ya gönderilmedi"
    lines: List[OrderLine] = field(default_factory=list)

    @property
    def is_sent(self) -> bool:
        return bool(self.logo_order_no)

    @property
    def item_count(self) -> int:
        return len(self.lines)

    @property
    def unmatched_count(self) -> int:
        return sum(1 for line in self.lines if line.needs_match)

    @property
    def logo_lines(self) -> List[OrderLine]:
        return [line for line in self.lines if line.goes_to_logo]

    def line_by_id(self, line_id: int) -> Optional[OrderLine]:
        return next((line for line in self.lines if line.id == line_id), None)


@dataclass
class CatalogItem:
    """Katalogdaki bir Logo ürünü ve (varsa) son siparişi."""

    item_ref: int                                 # ITEMS.LOGICALREF (sadece ekranda; Satta'ya CODE gider)
    code: str                                     # ITEMS.CODE
    name: str
    unit: str = ""
    vat_rate: Optional[float] = None
    last_order_no: str = ""                       # ORFICHE.FICHENO
    last_order_date: Optional[date] = None
    last_red_no: str = ""                         # ORFICHE'deki Reference No alanı
    last_customer_ref: Optional[int] = None
    last_customer_name: str = ""

    @property
    def search_text(self) -> str:
        return "{} {}".format(self.name, self.code).casefold()


@dataclass
class Customer:
    ref: int                                      # CLCARD.LOGICALREF
    code: str
    name: str


@dataclass
class ProductUpsert:
    """Satta find-or-create isteği."""

    erp_id: str
    product_name: str
    unit: str
    category_id: Optional[int]
    tax_rate: Optional[float]
    sell: bool = True


@dataclass
class LogoOrderResult:
    fiche_no: str
    logical_ref: int = 0


@dataclass
class SendOutcome:
    order_id: int
    logo_order_no: str
    satta_saved: bool
    red_numbers: Dict[int, str] = field(default_factory=dict)
    message: str = ""
