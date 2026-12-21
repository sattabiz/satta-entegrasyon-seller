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

# Giriş: e-posta/şifre karşılığında yeni bir API anahtarı (201, "api_key").
# Body: {"email": "...", "password": "...", "name": "<anahtarın adı>"}
# Anahtar 30 gün geçerlidir; her girişte yeni anahtar oluşur (en fazla 10 aktif),
# bu yüzden bir kez alınıp saklanır, her istekte giriş yapılmaz.
LOGIN = "/api/v2/login"
API_KEY_NAME = "Satta Entegrasyon Satıcı"

# API anahtarının isteklerde gönderilme biçimi.
# TODO(doğrulanacak): dokümanda yazmıyor; Satta'dan teyit edilince gerekirse burada değişir.
AUTH_HEADER = "Authorization"
AUTH_VALUE = "Bearer {key}"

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

# Satış ürünü oluşturma. Body: {"company_product": {...}}
#   201 -> yeni ürün company_product içinde ("side": "sell")
#   409 -> bu erp_id ile ürün zaten var; company_product içinde değişmeden döner
#          (side "buy" ise satın alma ürünüdür, kullanılamaz)
CREATE_SELL_PRODUCT = "/api/v2/sell_company_products"
CREATE_SELL_PRODUCT_EXISTS = 409

# Sipariş kalemi güncelleme (PATCH; PUT de aynı). {id}: kalemin id'si (products_proposals[].id).
# Satıcı olarak seller_company_product_id gönderilir: kalem o satış ürününe bağlanır.
# Bağlanan kalem başka ürüne taşınamaz (422); aynı ürünü tekrar göndermek sorun değildir.
# Yanıt: products_proposal içinde kalemin satıcı tarafındaki hali (seller_company_product dahil).
UPDATE_PRODUCTS_PROPOSAL = "/api/v2/products_proposals/{id}"

# TODO(satta-ruby#150): Logo sipariş no ve kırmızı numaraların kaydı.
# Yol içinde sipariş id'si varsa "{order_id}" yer tutucusu kullanılır.
SAVE_LOGO_ORDER: Optional[str] = None

# Kullanılmaması gereken: POST /api/v1/company_products id döndürmüyor ve var olan
# ürünlerin üzerine yazıyor (agent-brief).
