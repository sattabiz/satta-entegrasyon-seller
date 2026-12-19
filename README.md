# Satta Entegrasyon – Satıcı

PPM katipleri için masaüstü uygulaması: Satta'daki `order_approved` siparişleri okur, KPT kalemlerini Logo ürünleriyle eşleştirir, Stok kalemlerini işaretler, kırmızı numaraları alır ve **Logo'ya Gönder** ile LObjects üzerinden Logo satış siparişi oluşturur. Kurallar: `satta_fpii/implementation/factories/ppm/middleware/agent-brief.md`.

Veritabanı yok: siparişler ve taslaklar bellekte, ayarlar JSON dosyalarında.

## Klasörler

| Klasör | İçerik |
|---|---|
| `app/` | Python uygulaması (config, domain, integrations, services, ui) |
| `bridge/LogoBridge/` | LObjects ile Logo'ya sipariş yazan C# konsol (net8.0, win-x86, self-contained; buyer ile aynı runtime) |
| `BuilderBatFiles/` | Derleme betikleri |
| `installer/setup.iss` | Inno Setup betiği (modern ve legacy) |
| `SattaEntegrasyonSeller.spec` | PyInstaller (Python sürümüne göre legacy/modern) |

## Geliştirme ortamı (bir kez)

Gerekenler: Python 3.8 (legacy) ve/veya Python 3.12 (modern) `py` başlatıcısıyla, .NET SDK 8 veya üzeri (köprü net8.0, runtime 8.0.25), Inno Setup 6.

```bat
BuilderBatFiles\setup_venvs.bat
```

Kaynaktan çalıştırma (güncelleme kontrolü yapılmaz):

```bat
.venv_legacy\Scripts\python.exe main.py
```

## Derleme

```bat
BuilderBatFiles\build_all_installers.bat
```

Menü: `[1]` Legacy, `[2]` Modern, `[3]` İkisi, `[4]` Sadece LogoBridge, `[5]` Ortam kurulumu.

Doğrudan: `BuilderBatFiles\build_installer.bat legacy` (veya `modern`). Adımlar:

1. `versiyon.py` → `installer\version.iss`
2. `dotnet publish` → `bridge\publish\LogoBridge.exe`
3. PyInstaller → `dist\SattaEntegrasyonSeller_Legacy\SattaEntegrasyonSeller_Legacy.exe`
4. Inno Setup → `installer\Output\SattaEntegrasyonSeller-Setup-Legacy.exe`

Windows Server 2012 R2 için **Legacy** kurulumu kullanılır (Python 3.8 / PySide2).

## Güncelleme (buyer ile aynı)

Kurulu uygulama açılışta `https://api.github.com/repos/sattabiz/satta-entegrasyon-seller/releases/latest` kaydını okur. Etiket daha yeniyse kullanıcıya sorar, kendi kurulum dosyasını indirir ve `/VERYSILENT /SUPPRESSMSGBOXES /FORCECLOSEAPPLICATIONS` ile kurar.

Yeni sürüm yayınlamak:

1. `versiyon.py` içinde `APP_VERSION` değerini artırın (ör. `0.1.1`).
2. Derleyin (menüde `[3]`).
3. GitHub'da `v0.1.1` etiketli bir release açın ve iki dosyayı ekleyin:
   `SattaEntegrasyonSeller-Setup.exe`, `SattaEntegrasyonSeller-Setup-Legacy.exe`.

Notlar:
- Depo private ise GitHub API kimliksiz isteğe 404 döner; güncelleme kontrolü sessizce atlanır.
- Kurulum yönetici yetkisi ister (Program Files ve ProgramData izinleri).
- `SATTA_SKIP_UPDATE=1` güncelleme kontrolünü kapatır.

## Ayarlar

| Kapsam | Konum | İçerik |
|---|---|---|
| Ortak | `%PROGRAMDATA%\Satta\SattaEntegrasyonSeller\settings.json` | Satta adresi, Logo SQL bağlantısı, firma/dönem, PPM kuralları |
| Kişisel | `%LOCALAPPDATA%\Satta\SattaEntegrasyonSeller\settings.json` | Satta e-posta/şifre/token, Logo kullanıcı adı/şifresi |
| Log | `%LOCALAPPDATA%\Satta\SattaEntegrasyonSeller\logs\app.log` | |

Şifreler Windows DPAPI ile şifrelenir. Ortam değişkenleri (`SATTA_BASE_URL`, `LOGO_SQL_SERVER`, `LOGO_FIRM_NO` …) dosyadaki değerleri ezer. Kimlik bilgilerini koda veya depoya koymayın.

## LogoBridge sözleşmesi

stdin JSON → stdout JSON (şifre diske yazılmaz):

```json
{"command": "create_sales_order",
 "credentials": {"logo_user": "...", "logo_password": "...", "firm_no": 1, "period_no": 1},
 "order": {"satta_order_no": "10482", "customer_code": "120.01.001", "date": "2026-12-17",
           "reference_field": "DOCTRACKINGNR", "reference_no": "308947-8",
           "lines": [{"code": "150.40.60", "quantity": 1000, "unit_code": "ADET"}]}}
```

```json
{"is_success": true, "message": "...", "error_code": "", "logical_ref": 123, "fiche_no": "0000045", "details": {}}
```

`command`: `test_connection` veya `create_sales_order`. Reference No, Ayarlar'da seçilen `ORFICHE` sütununa (`DOCODE` / `DOCTRACKINGNR` / `SPECODE`) LObjects alanının `DBFieldName` değeriyle eşlenerek yazılır.
