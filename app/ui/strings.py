"""Arayüzdeki tüm metinler. Ekran kodunda metin sabiti yazılmaz."""


class Nav:
    NEW_ORDERS = "Yeni Siparişler"
    SETTINGS = "Ayarlar"


class Window:
    TITLE = "Satta–Logo Entegrasyon"


class Orders:
    SEARCH_PLACEHOLDER = "Sipariş no veya müşteri ara…"
    STATUS_LABEL = "Logo durumu:"
    STATUS_NOT_SENT = "Logo'ya gönderilmedi"
    STATUS_SENT = "Logo'ya gönderildi"
    STATUS_ALL = "Tümü"
    REFRESH = "Yenile"
    COL_ORDER_NO = "Sipariş no"
    COL_CUSTOMER = "Müşteri"
    COL_DATE = "Tarih"
    COL_ITEMS = "Kalem"
    COL_UNMATCHED = "Eşleşmemiş"
    COL_LOGO_ORDER = "Logo sipariş"
    LOADING = "Siparişler Satta'dan yükleniyor…"
    LOADED = "{} sipariş yüklendi."
    PENDING_SUFFIX = " (Satta'ya yazılmayı bekliyor)"


class Lines:
    EMPTY_TITLE = "Sipariş seçilmedi"
    TITLE = "Sipariş {} · {}"
    SEND = "Logo'ya Gönder"
    SENT_BADGE = "Logo: {}"
    COL_ITEM = "Kalem"
    COL_PRODUCT = "Ürün"
    COL_QTY = "Miktar"
    COL_STOCK = "Stok"
    COL_RED_NO = "Kırmızı no"
    UNMATCHED_BADGE = "eşleşmedi"
    STOCK_PLACEHOLDER = "— (stok)"
    REFERENCE_PREVIEW = "Reference No: {}"


class Catalogue:
    TITLE = "Katalog"
    TAB_PAST = "Geçmiş ürünler"
    TAB_ALL = "Tüm ürünler"
    CUSTOMER = "Müşteri"
    PRODUCT_NAME = "Ürün adı"
    SEARCH_PLACEHOLDER = "Ara…"
    MATCH = "Seçili kaleme eşleştir"
    REFRESH = "Logo'dan yenile"
    CUSTOMER_NONE = "(müşteri seçin)"
    ROW_CODE = "Kod {}"
    ROW_ORDER = "{} · Sipariş {} · Kırmızı no {}"
    ROW_NEVER_ORDERED = "Henüz sipariş edilmemiş"
    LOADING = "Logo kataloğu yükleniyor…"
    COUNT = "{} ürün"


class Send:
    CONFIRM_TITLE = "Logo'ya Gönder"
    CONFIRM_TEXT = "Sipariş {} Logo'ya gönderilecek.\n\nLogo'ya gidecek kalem: {}\nStok kalemi (gönderilmez): {}\nReference No: {}"
    WARNINGS_TITLE = "Uyarılar"
    WARNINGS_TEXT = "Göndermeden önce şunlara bakın:\n\n{}\n\nYine de gönderilsin mi?"
    CANNOT_SEND_TITLE = "Gönderilemez"
    SENDING = "Sipariş {} Logo'ya gönderiliyor…"
    DONE_TITLE = "Logo'ya Gönderildi"
    DONE_TEXT = "Logo siparişi oluşturuldu.\n\nSatta sipariş: {}\nLogo sipariş no: {}"
    SATTA_PENDING_TITLE = "Satta'ya Yazılamadı"
    SATTA_PENDING_TEXT = (
        "Logo siparişi oluşturuldu (Logo sipariş no: {}), ancak bu bilgi Satta'ya yazılamadı.\n\n"
        "Sipariş tekrar gönderilmeyecek; uygulama açık kaldığı sürece Satta'ya yazmayı her yenilemede yeniden deneyecek.\n\nHata: {}"
    )


class Match:
    NO_LINE_TITLE = "Kalem seçilmedi"
    NO_LINE_TEXT = "Önce alttaki tablodan eşleştirilecek kalemi seçin."
    NO_PRODUCT_TITLE = "Ürün seçilmedi"
    NO_PRODUCT_TEXT = "Katalogdan bir ürün seçin."
    NOT_ALLOWED_TITLE = "Eşleştirilemez"
    MATCHING = "{}. kalem eşleştiriliyor…"
    DONE = "{}. kalem '{}' ürününe eşleştirildi."
    UNIT_TITLE = "Birim farkı"


class Settings:
    TITLE = "Ayarlar"
    SAVE = "Ayarları Kaydet"
    SAVING = "Kaydediliyor…"
    SAVED_FEEDBACK = "✓ Ayarlar Başarıyla Kaydedildi"
    SAVE_FAILED_FEEDBACK = "✕ Kayıt Başarısız"
    SAVED_TITLE = "Ayarlar Kaydedildi"
    SAVED_TEXT = "Tüm ayarlar başarıyla kaydedildi."
    SAVE_ERROR_TITLE = "Kayıt Hatası"

    SATTA_GROUP = "Satta Kullanıcı Girişi ve API Ayarları"
    SATTA_URL = "Base URL"
    SATTA_URL_PLACEHOLDER = "https://test.satta.biz (login linki de yapıştırılabilir)"
    SATTA_EMAIL = "E-posta"
    SATTA_EMAIL_PLACEHOLDER = "Satta e-posta"
    SATTA_PASSWORD = "Şifre"
    SATTA_PASSWORD_PLACEHOLDER = "Satta şifre"
    SATTA_API_KEY = "API anahtarı"
    SATTA_API_KEY_PLACEHOLDER = "Giriş yapınca alınır"
    SATTA_API_KEY_VALID = "{prefix}… · {date} tarihine kadar geçerli"
    SATTA_API_KEY_RENEW = "{prefix}… · süresi doluyor/doldu ({date})"
    SATTA_API_KEY_NO_DATE = "{prefix}…"
    SATTA_LOGIN = "Satta'ya Giriş Yap"
    SATTA_RENEW_API_KEY = "Yeni Anahtar Al"
    SATTA_USE_STUB = "Satta test verisi kullan (API'ler test ortamına çıkana kadar)"
    SATTA_LOGIN_MISSING = "Satta e-posta ve şifre alanlarını doldur."
    SATTA_LOGIN_OK = "Satta API anahtarı alındı ve kaydedildi.\n\n{}"
    SATTA_PERSONAL_FIELDS = "e-posta, şifre, API anahtarı"
    SATTA_LOGIN_ERROR_TITLE = "Satta Giriş Hatası"

    LOGO_GROUP = "Logo Connector Ayarları"
    INFO_GROUP = "Bilgi ve Yönlendirme"
    INFO_TEXT = (
        "Bu connector iki ayrı katmanla çalışır:\n"
        "- Database Bağlantı Ayarları: Katiplerin Logo veritabanı (bu bilgisayardaki herkes için ortak)\n"
        "- Connector Kullanıcı Ayarları: Logo'da sipariş açacak kişinin kendi Logo hesabı (sadece size özel)\n\n"
        "Not: SQL kullanıcı adı boş bırakılırsa Windows Authentication kullanılır."
    )
    DB_GROUP = "Database Bağlantı Ayarları"
    DB_SERVER = "SQL Server"
    DB_SERVER_PLACEHOLDER = "127.0.0.1 veya SERVER\\INSTANCE"
    DB_NAME = "Database"
    DB_NAME_PLACEHOLDER = "TIGERDB"
    DB_USER = "DB Kullanıcı"
    DB_USER_PLACEHOLDER = "SQL kullanıcı adı (opsiyonel)"
    DB_PASSWORD = "DB Şifre"
    DB_PASSWORD_PLACEHOLDER = "SQL şifre"
    DB_DRIVER = "ODBC Sürücüsü"
    FIRM_NO = "Firma No"
    PERIOD_NO = "Dönem No"
    LOGO_USE_DEMO = "Logo demo verisi kullan (Logo'ya bağlanmadan ekranı denemek için)"

    USER_GROUP = "Connector Kullanıcı Ayarları"
    LOGO_USER = "Logo Kullanıcı"
    LOGO_USER_PLACEHOLDER = "Logo kullanıcı adı"
    LOGO_PASSWORD = "Logo Parola"
    LOGO_PASSWORD_PLACEHOLDER = "Logo parola"

    RULES_GROUP = "PPM Sipariş Kuralları"
    REFERENCE_FIELD = "Reference No alanı"
    REFERENCE_FIELD_HINT = "Kırmızı numaraların yazılacağı Logo sipariş alanı (ORFICHE)"
    REFERENCE_FIELD_LABELS = {
        "DOCTRACKINGNR": "Doküman İzleme No (DOCTRACKINGNR)",
        "DOCODE": "Belge No (DOCODE)",
        "SPECODE": "Özel Kod (SPECODE)",
    }
    TAX_SOURCE = "KDV oranı kaynağı"
    TAX_SOURCE_SATTA = "Satta sipariş kalemi"
    TAX_SOURCE_LOGO = "Logo malzeme kartı"

    LOGO_TEST = "Logo ve DB Bağlantısını Test Et"
    LOGO_TESTING = "Test ediliyor…"
    LOGO_TEST_OK_TITLE = "Bağlantı Başarılı"
    LOGO_TEST_ERROR_TITLE = "Logo Bağlantı Hatası"
    SHARED_HINT = "Bu bilgisayardaki tüm kullanıcılar için ortak"
    PERSONAL_HINT = "Sadece sizin Windows kullanıcınıza özel"


class Update:
    TITLE = "Yeni Sürüm Mevcut"
    QUESTION = "Uygulamanın yeni bir sürümü ({}) bulundu.\nŞu anki sürüm: {}\n\nİndirip kurmak ister misiniz?"
    DOWNLOADING_TITLE = "İndiriliyor"
    DOWNLOADING = "Güncelleme indiriliyor…"
    CANCEL = "İptal"
    DOWNLOAD_ERROR = "İndirme sırasında bir hata oluştu:\n{}"


class Common:
    ERROR_TITLE = "Hata"
    UNEXPECTED_ERROR = (
        "Beklenmeyen bir program hatası oluştu.\n\n"
        "Hata: {} {}\n"
        "Ne yapmalı: İşlemi tekrar deneyin. Sürerse bu mesajı ve log klasöründeki app.log dosyasını "
        "destek ekibine iletin.\n\n"
        "Log klasörü: {}"
    )
    INFO_TITLE = "Bilgi"
    WARNING_TITLE = "Uyarı"
    YES = "Evet"
    NO = "Hayır"
    DASH = "—"
