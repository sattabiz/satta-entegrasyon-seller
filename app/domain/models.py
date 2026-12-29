"""Uygulamanın kendi veri modelleri.

Satta JSON'u ve Logo SQL satırları bu modellere dönüştürülür (mappers); ekranlar
ve servisler yalnızca bu modelleri tanır.
"""
from dataclasses import dataclass, field
from datetime import date
from typing import List, Optional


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
class OrderLine:
    """Satta sipariş kalemi (products_proposals)."""

    id: int                                       # products_proposal_id
    position: int
    name: str                                     # Satta'daki metin; KPT ise müşterinin yazdığı ürün metni
    amount: float
    unit: str                                     # Satta'da girilen birim
    description: str = ""
    category_id: Optional[int] = None
    category_name: str = ""                       # Satta kategorisi (product.category_name)
    tax_rate: Optional[float] = None
    seller_company_product_id: Optional[int] = None
    erp_id: str = ""                              # eşleşen ürünün Logo malzeme kodu (ITEMS.CODE)
    product_name: str = ""                        # eşleşen ürünün adı
    product_unit: str = ""                        # eşleşen ürünün birimi (Logo kataloğundan)
    seller_unit: str = ""                         # seller_company_product.unit: Logo siparişine giden birim
    is_stock: bool = False                        # Satta stok bilgisini henüz vermiyor; gelince mapper'da doldurulacak
    red_no: str = ""
    # Katibin katalogdan seçtiği ürün; "Eşleşmeleri Satta'ya Gönder" ile Satta'ya
    # yazılana kadar yalnızca uygulamada durur.
    planned_item: Optional[CatalogItem] = None

    @property
    def is_matched(self) -> bool:
        return self.seller_company_product_id is not None

    @property
    def is_planned(self) -> bool:
        return self.planned_item is not None

    @property
    def needs_match(self) -> bool:
        return not self.is_stock and not self.is_matched

    @property
    def goes_to_logo(self) -> bool:
        """Tip 1 kalem: stok değil, Logo siparişine girer."""
        return not self.is_stock

    @property
    def display_product(self) -> str:
        """Kalem tablosundaki ad: her zaman Satta'dan gelen ürün; eşleştirme bunu değiştirmez."""
        return self.name or self.product_name

    @property
    def logo_product(self) -> str:
        """Kalemin bağlandığı Logo ürünü (ad · kod): önce bekleyen seçim, yoksa Satta'daki eşleşme."""
        if self.planned_item is not None:
            parts = (self.planned_item.name, self.planned_item.code)
        elif self.is_matched:
            parts = (self.product_name, self.erp_id)
        else:
            parts = ()
        return " · ".join(part for part in parts if part)


@dataclass
class Order:
    id: int
    order_no: str
    customer_name: str
    order_date: Optional[date]
    customer_code: str = ""                       # müşterinin Logo cari kodu (CLCARD.CODE), Satta client_erp_id
    logo_order_no: str = ""                       # seller_erp_order_no (Logo LOGICALREF); boşsa "Logo'ya gönderilmedi"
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

    @property
    def planned_lines(self) -> List[OrderLine]:
        return [line for line in self.lines if line.is_planned]

    @property
    def ready_for_logo(self) -> bool:
        """Logo'ya Gönder açılır mı: her kalem Satta'da eşleşmiş ya da stok, bekleyen eşleşme yok."""
        return not self.is_sent and self.unmatched_count == 0 and not self.planned_lines

    def line_by_id(self, line_id: int) -> Optional[OrderLine]:
        return next((line for line in self.lines if line.id == line_id), None)


@dataclass
class Customer:
    ref: int                                      # CLCARD.LOGICALREF
    code: str
    name: str


@dataclass
class ShipAddress:
    """Carinin Logo'daki sevkiyat adresi (SHIPINFO)."""

    ref: int                                      # SHIPINFO.LOGICALREF
    code: str
    name: str = ""
    last_used: Optional[date] = None              # bu adresle açılmış son satış siparişinin tarihi
    address: str = ""                             # adres satırı ve şehir (seçim penceresinde gösterilir)

    @property
    def label(self) -> str:
        return " · ".join(part for part in (self.code, self.name) if part)


@dataclass
class SellProduct:
    """Satta'da oluşturulacak satış ürünü (POST /api/v2/sell_company_products).

    erp_id, ad, birim ve KDV katibin eşleştirdiği Logo ürününden; kategori Satta kaleminden.
    """

    erp_id: str
    product_name: str
    unit: str
    category_text: str
    tax_rate: Optional[float]


@dataclass
class MatchResult:
    """Bir kalemin Satta'ya gönderilen eşleşmesi: başarılıysa product_id, değilse error."""

    line_id: int
    product_id: Optional[int] = None
    error: str = ""

    @property
    def ok(self) -> bool:
        return self.product_id is not None


@dataclass
class LogoOrderResult:
    fiche_no: str
    logical_ref: int = 0


@dataclass
class SendOutcome:
    order_id: int
    logical_ref: int                              # Satta'ya seller_erp_order_no olarak yazılır
    fiche_no: str                                 # Logo'nun verdiği sipariş fiş numarası (bilgi için)
    satta_saved: bool                             # kırmızı numaralar ve Logo referansı Satta'ya yazıldı mı
    message: str = ""
    notice: str = ""                              # katibin Logo'da elle yapması gereken iş (sevkiyat adresi)

    @property
    def logo_order_no(self) -> str:
        return str(self.logical_ref) if self.logical_ref else ""
