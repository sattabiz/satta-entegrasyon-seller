"""Logo'da oluşan ama Satta'ya henüz tamamen yazılamayan siparişler (BELLEKTE).

Logo siparişi oluştuktan sonra Satta'ya yazma (kırmızı numaralar, ardından
seller_erp_order_no) yarıda kalırsa (ağ kesintisi vb.) sipariş burada tutulur.
Uygulama açık kaldığı sürece bu sipariş "gönderildi" sayılır, Logo'ya tekrar
gönderilemez ve Satta'ya kalan yazmalar her yenilemede yeniden denenir.
Diske yazılmaz.

logical_ref 0 ise Logo siparişi oluştu ama referansı okunamadı: yalnızca
yeniden gönderimi engeller, Satta'ya otomatik yazılmaz.
"""
import threading
from typing import Any, Dict, List


class PendingWritebacks:
    def __init__(self) -> None:
        self._items: Dict[int, Dict[str, Any]] = {}
        self._lock = threading.Lock()

    def add(self, order_id: int, logical_ref: int, fiche_no: str, red_numbers: Dict[int, str]) -> None:
        """red_numbers: Satta'ya henüz yazılmamış {kalem id: kırmızı no}."""
        with self._lock:
            self._items[order_id] = {
                "order_id": order_id,
                "logical_ref": logical_ref,
                "fiche_no": fiche_no,
                "logo_order_no": str(logical_ref) if logical_ref else fiche_no,
                "red_numbers": dict(red_numbers),
            }

    def red_no_saved(self, order_id: int, line_id: int) -> None:
        with self._lock:
            item = self._items.get(order_id)
            if item is not None:
                item["red_numbers"].pop(line_id, None)

    def remove(self, order_id: int) -> None:
        with self._lock:
            self._items.pop(order_id, None)

    def all(self) -> List[Dict[str, Any]]:
        """[{"order_id", "logical_ref", "fiche_no", "logo_order_no", "red_numbers": {kalem id: kırmızı no}}]"""
        with self._lock:
            return [dict(item, red_numbers=dict(item["red_numbers"])) for item in self._items.values()]

    def logo_order_no(self, order_id: int) -> str:
        with self._lock:
            return str(self._items.get(order_id, {}).get("logo_order_no", ""))
