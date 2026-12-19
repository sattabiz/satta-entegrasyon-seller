"""Katalog verisinin önbelleği.

Tüm ürünler ve müşteri listesi oturumda bir kez okunur; geçmiş ürünler müşteri
başına önbelleğe alınır. "Yenile" ile temizlenir (katip Logo'da yeni ürün açtığında).
"""
import threading
from typing import Dict, List, Optional

from app.domain.models import CatalogItem, Customer
from app.integrations.logo.catalog_repository import CatalogRepository


class CatalogService:
    def __init__(self, repository: CatalogRepository):
        self._repository = repository
        self._lock = threading.Lock()
        self._all: Optional[List[CatalogItem]] = None
        self._customers: Optional[List[Customer]] = None
        self._past: Dict[int, List[CatalogItem]] = {}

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

    def customer(self, customer_ref: int) -> Optional[Customer]:
        return self._repository.customer(customer_ref)

    def order_fiche_no(self, logical_ref: int) -> str:
        return self._repository.order_fiche_no(logical_ref)

    def invalidate(self) -> None:
        with self._lock:
            self._all, self._customers, self._past = None, None, {}
