"""Logo'da oluşan ama Satta'ya henüz yazılamayan siparişler (BELLEKTE).

Logo siparişi oluştuktan sonra Satta'ya kayıt başarısız olursa (ağ kesintisi vb.)
sipariş burada tutulur. Uygulama açık kaldığı sürece bu sipariş "gönderildi"
sayılır, tekrar gönderilemez ve Satta'ya yazma her yenilemede yeniden denenir.
Diske yazılmaz; buyer uygulamasındaki gibi önbellekte çalışır.
"""
import threading
from typing import Any, Dict, List


class PendingWritebacks:
    def __init__(self) -> None:
        self._items: Dict[int, Dict[str, Any]] = {}
        self._lock = threading.Lock()

    def add(self, order_id: int, logo_order_no: str, red_numbers: Dict[int, str]) -> None:
        with self._lock:
            self._items[order_id] = {
                "order_id": order_id,
                "logo_order_no": logo_order_no,
                "red_numbers": dict(red_numbers),
            }

    def remove(self, order_id: int) -> None:
        with self._lock:
            self._items.pop(order_id, None)

    def all(self) -> List[Dict[str, Any]]:
        """[{"order_id": int, "logo_order_no": str, "red_numbers": {line_id: red_no}}]"""
        with self._lock:
            return [dict(item, red_numbers=dict(item["red_numbers"])) for item in self._items.values()]

    def logo_order_no(self, order_id: int) -> str:
        with self._lock:
            return str(self._items.get(order_id, {}).get("logo_order_no", ""))
