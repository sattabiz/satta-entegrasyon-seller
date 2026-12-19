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

# Login v1'de kalır (test sunucusunda /api/v2/login.json yok).

# Satıcı sipariş listesi (v2). Parametreler:
#   state       virgülle ayrılmış durumlar (zorunlu)
#   include_all false -> seller_erp_order_no'su dolu (ERP'ye alınmış) siparişler gelmez
#   page        1'den başlar; per_page en fazla 100
# Yanıt: {"pagination": {page, per_page, total_pages, total_count}, "orders": [...]}
NEW_ORDERS = "/api/v2/seller_order_list_by_state"
NEW_ORDERS_STATE = "order_approved"
NEW_ORDERS_INCLUDE_ALL = False
NEW_ORDERS_PER_PAGE = 100
# Sonsuz döngüye karşı üst sınır (100 x 50 = 5.000 sipariş).
NEW_ORDERS_MAX_PAGES = 50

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
