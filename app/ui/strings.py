"""Arayüzdeki tüm metinler. Ekran kodunda metin sabiti yazılmaz."""

from versiyon import APP_DISPLAY_NAME


class Nav:
    NEW_ORDERS = "Yeni Siparişler"
    SETTINGS = "Ayarlar"


class Window:
    TITLE = APP_DISPLAY_NAME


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


class Setup:
    TITLE = "Başlamak için kurulumu tamamlayın"
    SATTA_MISSING = "Satta: Siparişlerin listelenmesi için e-posta ve şifrenizle giriş yapın."
    LOGO_MISSING = "Logo: Müşteri ve ürünlerin listelenmesi için SQL Server ve Database bilgilerini girin."
    OPEN_SETTINGS = "Ayarlara Git"
    SATTA_STATUS = "Siparişler, Satta bilgileri girilince listelenecek."
    LOGO_HINT = "Logo bağlantısı ayarlanmadığı için müşteri ve ürünler listelenemiyor."


class Lines:
    EMPTY_TITLE = "Sipariş seçilmedi"
    TITLE = "Sipariş {} · {}"
    SEND = "Siparişi Logo'ya Gönder"
    SENT_BADGE = "Logo: {}"
    COL_ITEM = "Kalem"
    COL_PRODUCT = "Ürün"
    COL_QTY = "Miktar"
    COL_STOCK = "Stok"
    COL_RED_NO = "Kırmızı no"
    UNMATCHED_BADGE = "eşleşmedi"
    PLANNED_BADGE = "Satta'ya gönderilmedi"
    LOGO_PRODUCT_TIP = "Logo: {}"
    SEND_DISABLED_UNMATCHED = "Önce tüm kalemleri eşleştirin."
    SEND_DISABLED_PLANNED = "Önce sağdaki 'Seçili Kalemleri Eşleştir' ile eşleşmeleri Satta'ya gönderin."
    SEND_DISABLED_SENT = "Bu sipariş Logo'ya gönderildi."
    STOCK_MARK = "✓"
    STOCK_PLACEHOLDER = "— (stok)"
    RED_NO_PLACEHOLDER = "Kırmızı no girin"
    REFERENCE_PREVIEW = "Doküman İzleme No: {}"


class Catalogue:
    TITLE = "Katalog"
    TAB_PAST = "Geçmiş ürünler"
    TAB_ALL = "Tüm ürünler"
    CUSTOMER = "Müşteri"
    PRODUCT_NAME = "Ürün adı"
    SEARCH_PLACEHOLDER = "Ara…"
    MATCH_ONE = "Seçili Kalemi Eşleştir"
    MATCH_MANY = "Seçili Kalemleri Eşleştir ({})"
    MATCH_DISABLED = "Önce alttaki tablodan bir kalem seçin, sonra listeden ürüne tıklayın."
    CLEAR_MATCHES = "Eşleşmeleri Kaldır"
    CUSTOMER_NONE = "(müşteri seçin)"
    CUSTOMER_NO_ORDER = "(önce sipariş seçin)"
    CUSTOMER_SEARCHING = "Cari {} Logo'da aranıyor…"
    CUSTOMER_NO_CODE = "Satta'da bu müşterinin cari kodu yok; cariyi listeden seçin."
    CUSTOMER_NOT_FOUND = "Cari kodu {} Logo'da bulunamadı; cariyi listeden seçin."
    CUSTOMER_BY_NAME = "Cari, müşteri adına göre seçildi; doğru olduğunu kontrol edin."
    CUSTOMER_NO_HISTORY = "Bu cariye daha önce sipariş geçilmemiş."
    ROW_CODE = "Kod {}"
    ROW_ORDER = "{} · Sipariş {} · Kırmızı no {}"
    ROW_NEVER_ORDERED = "Henüz sipariş edilmemiş"
    PAIR_BADGE = "{}. kalem"
    LOADING = "Logo kataloğu yükleniyor…"
    COUNT = "{} ürün"


class Send:
    CONFIRM_TITLE = "Siparişi Logo'ya Gönder"
    CONFIRM_TEXT = (
        "Sipariş {} Logo'ya gönderilecek.\n\nLogo'ya gidecek kalem: {}\nStok kalemi (gönderilmez): {}\n"
        "Özel Kod: {}\nDoküman İzleme No: {}"
    )
    WARNINGS_TITLE = "Uyarılar"
    WARNINGS_TEXT = "Göndermeden önce şunlara bakın:\n\n{}\n\nYine de gönderilsin mi?"
    CANNOT_SEND_TITLE = "Gönderilemez"
    SENDING = "Sipariş {} Logo'ya gönderiliyor…"

    ADDRESS_TITLE = "Sevkiyat Adresi Seçin"
    ADDRESS_TEXT = "Sipariş {} · {}\n\nSiparişin gideceği sevkiyat adresini seçin."
    ADDRESS_LAST_USED = "Son kullanım: {}"
    ADDRESS_NONE_TITLE = "Sevkiyat adresi yok"
    ADDRESS_NONE_TEXT = (
        "{} carisinin Logo'da kullanımda olan sevkiyat adresi yok.\n\n"
        "Sipariş sevkiyat adresi olmadan gönderilsin mi?"
    )
    ADDRESS_OK = "Seç ve Gönder"
    ADDRESS_CANCEL = "Vazgeç"
    ADDRESS_LOADING = "Sevkiyat adresleri Logo'dan okunuyor…"
    ADDRESS_CANCELLED = "Sevkiyat adresi seçilmedi; sipariş {} gönderilmedi."

    STEPS_TITLE = "Sipariş {} Logo'ya Gönderiliyor"
    STEP_CHECK_SATTA = "Sipariş Satta'da kontrol ediliyor"
    STEP_CHECK_LOGO = "Logo carisi ve Doküman İzleme No kontrol ediliyor"
    STEP_LOGO_ORDER = "Logo'da satış siparişi oluşturuluyor ({} kalem)"
    STEP_RED_NOS = "Kırmızı numaralar Satta'ya yazılıyor"
    RED_NO_ROW = "{}. kalem · {}"
    STEP_ORDER_REF = "Logo sipariş referansı Satta'ya yazılıyor"
    DONE_TEXT = "Sipariş {} Logo'ya gönderildi. Logo ref: {} · Fiş no: {}"
    SATTA_PENDING_TEXT = (
        "Logo siparişi oluşturuldu (Logo ref: {}), ancak Satta'ya yazma tamamlanamadı.\n\n"
        "Sipariş Logo'ya tekrar gönderilmeyecek. Uygulama açık kaldığı sürece kalan Satta yazmaları "
        "her yenilemede yeniden denenir."
    )
    FAILED = "Sipariş Logo'ya gönderilmedi; Satta'ya bir şey yazılmadı."
    FAILED_AFTER_LOGO = (
        "Logo siparişi oluştu ancak Logo referansı okunamadı; Satta'ya yazılmadı. "
        "Siparişi tekrar göndermeyin, Logo'yu kontrol edip destek ekibine bildirin."
    )
    CLOSE = "Kapat"


class Match:
    NOTHING_TITLE = "Eşleştirilecek kalem yok"
    NOTHING_TEXT = "Önce alttaki tablodan bir kalem seçin, sonra sağdaki listeden ürüne tıklayın."
    NOT_ALLOWED_TITLE = "Eşleştirilemez"
    PLANNED = "{}. kalem '{}' ile eşleştirildi. Bitince 'Seçili Kalem(ler)i Eşleştir' ile Satta'ya gönderin."
    CLEARED = "{} eşleşme kaldırıldı."
    UNIT_TITLE = "Birim farkı"
    SELECT_LINE = "Önce alttaki tablodan eşleştirilecek kalemi seçin."
    ALREADY_MATCHED = "{}. kalem zaten '{}' ile eşleşmiş."
    REMATCH_TITLE = "Eşleşme değiştirilsin mi?"
    REMATCH_TEXT = (
        "{}. kalem Satta'da zaten şu ürünle eşleşmiş:\n{}\n\n"
        "Bu eşleşme '{} · {}' ile değiştirilsin mi?\n"
        "(Satta'ya 'Seçili Kalemi Eşleştir' ile gönderilince değişir.)"
    )


class MatchSend:
    TITLE = "Eşleşmeler Satta'ya Gönderiliyor"
    STEP_PREPARE = "Eşleşmeler Satta'ya gönderilmeye hazırlanıyor"
    STEP_SEND = "Satta'ya gönderiliyor"
    ROW = "{}. kalem · {} ({})"
    DONE = "Eşleşmeler Satta'ya gönderildi."
    PARTIAL = "{} eşleşme gönderilemedi. Hatalı kalemler beklemede kaldı; düzeltip tekrar gönderebilirsiniz."
    FAILED = "Eşleşmeler Satta'ya gönderilemedi."
    CLOSE = "Kapat"
    STATUS_DONE = "{} eşleşme Satta'ya gönderildi."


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

    USER_GROUP = "Connector Kullanıcı Ayarları"
    LOGO_USER = "Logo Kullanıcı"
    LOGO_USER_PLACEHOLDER = "Logo kullanıcı adı"
    LOGO_PASSWORD = "Logo Parola"
    LOGO_PASSWORD_PLACEHOLDER = "Logo parola"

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
