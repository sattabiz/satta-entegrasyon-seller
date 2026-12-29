"""Katalog verisinin önbelleği.

Tüm ürünler ve müşteri listesi oturumda bir kez okunur; geçmiş ürünler müşteri
başına önbelleğe alınır. "Yenile" ile temizlenir (katip Logo'da yeni ürün açtığında).
"""
import threading
from typing import Dict, List, Optional, Tuple

from app.domain.customer_match import customer_by_name
from app.domain.models import CatalogItem, Customer, ShipAddress
from app.integrations.logo.catalog_repository import CatalogRepository


class CatalogService:
    def __init__(self, repository: CatalogRepository):
        self._repository = repository
        self._lock = threading.Lock()
        self._all: Optional[List[CatalogItem]] = None
        self._customers: Optional[List[Customer]] = None
        self._past: Dict[int, List[CatalogItem]] = {}
        self._by_code: Dict[str, Optional[Customer]] = {}   # bulunamayan kodlar da (None) tutulur

    def all_products(self) -> List[CatalogItem]:
        with self._lock:
            cached = self._all
        if cached is None:
            cached = self._repository.all_products()
            with self._lock:
                self._all = cached
        return cached

    def past_items(self, customer_ref: int) -> List[CatalogItem]:
        with self._lock:
            cached = self._past.get(customer_ref)
        if cached is None:
            cached = self._repository.past_items(customer_ref)
            with self._lock:
                self._past[customer_ref] = cached
        return cached

    def customers(self) -> List[Customer]:
        with self._lock:
            cached = self._customers
        if cached is None:
            cached = self._repository.ordering_customers()
            with self._lock:
                self._customers = cached
        return cached

    def customer_by_code(self, code: str) -> Optional[Customer]:
        """Satta'daki cari koduyla Logo carisi: önce müşteri listesinde, yoksa Logo'da aranır."""
        code = code.strip()
        if not code:
            return None
        with self._lock:
            known = next((c for c in self._customers or [] if c.code == code), None)
            if known is None and code in self._by_code:
                return self._by_code[code]
        if known is not None:
            return known
        found = self._repository.customer_by_code(code)
        with self._lock:
            self._by_code[code] = found
        return found

    def customer_for_order(self, code: str, name: str) -> Tuple[Optional[Customer], bool]:
        """Siparişin Logo carisi: önce cari koduyla, olmazsa müşteri adıyla. (cari, adla mı bulundu) döner."""
        found = self.customer_by_code(code) if code.strip() else None
        if found is not None:
            return found, False
        found = customer_by_name(name, self.customers())
        return found, found is not None

    def ship_addresses(self, customer_ref: int) -> List[ShipAddress]:
        """Önbelleğe alınmaz: gönderim anındaki adresler ve son kullanım geçerlidir."""
        return self._repository.ship_addresses(customer_ref)

    def order_ship_ref(self, logical_ref: int) -> int:
        return self._repository.order_ship_ref(logical_ref)

    def order_fiche_no(self, logical_ref: int) -> str:
        return self._repository.order_fiche_no(logical_ref)

    def order_logical_ref(self, fiche_no: str) -> int:
        return self._repository.order_logical_ref(fiche_no)

    def red_no_max_length(self) -> Optional[int]:
        return self._repository.red_no_max_length()

    def invalidate(self) -> None:
        with self._lock:
            self._all, self._customers, self._past, self._by_code = None, None, {}, {}
