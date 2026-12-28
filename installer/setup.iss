; Satta Entegrasyon - Satıcı kurulum betiği (modern ve legacy tek dosyada).
;   Modern : ISCC setup.iss            -> Output\SattaEntegrasyonSeller-Setup.exe
;   Legacy : ISCC /DLegacy setup.iss   -> Output\SattaEntegrasyonSeller-Setup-Legacy.exe
; Sürüm build betiğinin yazdığı version.iss'ten (versiyon.py) gelir.
; Güncelleyici bu dosyaları /VERYSILENT /SUPPRESSMSGBOXES /FORCECLOSEAPPLICATIONS ile çalıştırır.

#define MyAppName "Satta Entegrasyon - Seller"
#define MyOldAppName "Satta Entegrasyon - Satıcı"
#define MyAppPublisher "Satta"

#if FileExists("version.iss")
  #include "version.iss"
#endif
#ifndef MyAppVersion
  #define MyAppVersion "0.0.0"
#endif

#ifdef Legacy
  #define MyBuildName "SattaEntegrasyonSeller_Legacy"
  #define MyAppDirName "SattaEntegrasyonSeller-Legacy"
  #define MyOutputBaseFilename "SattaEntegrasyonSeller-Setup-Legacy"
  #define MyAppIdSuffix "-Legacy"
#else
  #define MyBuildName "SattaEntegrasyonSeller"
  #define MyAppDirName "SattaEntegrasyonSeller"
  #define MyOutputBaseFilename "SattaEntegrasyonSeller-Setup"
  #define MyAppIdSuffix ""
#endif
#define MyAppExeName MyBuildName + ".exe"

[Setup]
AppId={{81404420-02AE-4A27-9424-A8A0101A82CD}{#MyAppIdSuffix}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\Satta\{#MyAppDirName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=Output
OutputBaseFilename={#MyOutputBaseFilename}
SetupIconFile=..\App_Icons\exeIcon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
CloseApplications=force

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "desktopicon"; Description: "Masaüstü kısayolu oluştur (tüm kullanıcılar)"; GroupDescription: "Ek görevler:"

[Dirs]
; Ortak ayarlar (SQL bağlantısı, Satta adresi). RDP sunucusundaki her
; kullanıcı kendi oturumundan kaydedebilsin diye "users-modify" izni verilir.
Name: "{commonappdata}\Satta\SattaEntegrasyonSeller"; Permissions: users-modify

[Files]
Source: "..\dist\{#MyBuildName}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
; Eski sürümden kalan bridge dosyaları yenisiyle karışmasın.
Type: filesandordirs; Name: "{app}\_internal\bridge"
; Eski adla oluşturulmuş kısayollar yenisinin yanında kalmasın.
Type: files; Name: "{commondesktop}\{#MyOldAppName}.lnk"
Type: files; Name: "{group}\{#MyOldAppName}.lnk"

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{commondesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
; Güncelleme sessiz kurulduğunda da uygulama yeniden açılır (buyer ile aynı davranış).
Filename: "{app}\{#MyAppExeName}"; Description: "{#MyAppName} uygulamasını başlat"; Flags: nowait postinstall
