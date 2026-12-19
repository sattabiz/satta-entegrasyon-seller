"""Satta API uç noktaları: TEK MERKEZ.

Swagger: <base_url>/api-docs. Yeni uç noktalar sattabiz/satta-ruby #146-#150
issue'larında; test ortamına çıkınca aşağıdaki TODO'lu yollar doküman/Swagger'a
göre doldurulacak. Yol None iken HTTP modunda çağrılırsa açık bir hata verilir
(stub modu bu değerleri kullanmaz).
"""
from typing import Optional

# Ayarlarda adres boşsa kullanılan varsayılan. Kullanıcı başka bir adres girerse
# (canlı, test ...) tüm istekler o adrese gider; bkz. http_client.normalize_base_url.
DEFAULT_BASE_URL = "https://test.satta.biz"

# Body: {"api_user": {"email": "...", "password": "..."}} -> token
LOGIN = "/api/v1/login.json"

# Var olan uç nokta; satta-ruby#147 ile yeni alanlar ekleniyor.
NEW_ORDERS = "/api/v1/supplier_order_list_by_state"
NEW_ORDERS_STATE = "order_approved"

# TODO(satta-ruby#148): Ürün find-or-create (erp_id ile).
FIND_OR_CREATE_PRODUCT: Optional[str] = None

# TODO(satta-ruby#149): Sipariş kalemine company_product atama.
# Yol içinde kalem id'si varsa "{line_id}" yer tutucusu kullanılır.
ASSIGN_LINE_PRODUCT: Optional[str] = None

# TODO(satta-ruby#150): Logo sipariş no ve kırmızı numaraların kaydı.
# Yol içinde sipariş id'si varsa "{order_id}" yer tutucusu kullanılır.
SAVE_LOGO_ORDER: Optional[str] = None

# Kullanılmaması gereken: POST /api/v1/company_products id döndürmüyor ve var olan
# ürünlerin üzerine yazıyor (agent-brief).
