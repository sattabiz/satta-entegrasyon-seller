@echo off
setlocal enabledelayedexpansion

:: Kullanim: build_installer.bat modern ^| legacy
::   modern : .venv        (Python 3.10+ / PySide6) -> installer\Output\SattaEntegrasyonSeller-Setup.exe
::   legacy : .venv_legacy (Python 3.8  / PySide2)  -> installer\Output\SattaEntegrasyonSeller-Setup-Legacy.exe
:: NOPAUSE=1 ortam degiskeni ile sonda pause yapmaz (otomasyon icin).

set "FLAVOR=%~1"
if /i "%FLAVOR%"=="modern" (
    set "VENV=.venv"
    set "BUILD_NAME=SattaEntegrasyonSeller"
    set "SETUP_NAME=SattaEntegrasyonSeller-Setup.exe"
    set "ISCC_DEFINE="
) else if /i "%FLAVOR%"=="legacy" (
    set "VENV=.venv_legacy"
    set "BUILD_NAME=SattaEntegrasyonSeller_Legacy"
    set "SETUP_NAME=SattaEntegrasyonSeller-Setup-Legacy.exe"
    set "ISCC_DEFINE=/DLegacy"
) else (
    echo Kullanim: %~nx0 modern ^| legacy
    set "RC=1"
    goto END
)

cd /d "%~dp0.."
echo ======================================================================
echo   SATTA ENTEGRASYON SATICI - %FLAVOR% PAKETLEME (%VENV%)
echo ======================================================================

:: 0. Surum (versiyon.py)
set "APP_VERSION="
for /f "tokens=2 delims==" %%A in ('findstr /b /c:"APP_VERSION" versiyon.py') do (
    set "TMP_VER=%%A"
    set "TMP_VER=!TMP_VER: =!"
    set "TMP_VER=!TMP_VER:"=!"
    set "APP_VERSION=!TMP_VER!"
)
if not defined APP_VERSION (
    echo [HATA] versiyon.py icinde APP_VERSION okunamadi.
    set "RC=1"
    goto END
)
echo [BILGI] Surum: %APP_VERSION%
> "installer\version.iss" echo #define MyAppVersion "%APP_VERSION%"

:: 1. Inno Setup
set "ISCC="
if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" set "ISCC=C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "C:\Program Files\Inno Setup 6\ISCC.exe" set "ISCC=C:\Program Files\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not defined ISCC for /f "tokens=*" %%i in ('where iscc 2^>nul') do set "ISCC=%%i"
if not defined ISCC (
    echo [HATA] Inno Setup 6 ^(ISCC.exe^) bulunamadi. https://jrsoftware.org/isdl.php
    set "RC=1"
    goto END
)

:: 2. Python ortami
if not exist "%VENV%\Scripts\python.exe" (
    echo [HATA] %VENV% bulunamadi. Once BuilderBatFiles\setup_venvs.bat calistirin.
    set "RC=1"
    goto END
)

:: 3. LogoBridge
echo.
echo [1/3] LogoBridge
call "%~dp0build_bridge.bat"
if errorlevel 1 (
    set "RC=1"
    goto END
)

:: 4. PyInstaller
echo.
echo [2/3] PyInstaller (%VENV%)
"%VENV%\Scripts\python.exe" -m PyInstaller --noconfirm --clean SattaEntegrasyonSeller.spec
if errorlevel 1 (
    echo [HATA] PyInstaller basarisiz oldu.
    set "RC=1"
    goto END
)
if not exist "dist\%BUILD_NAME%\%BUILD_NAME%.exe" (
    echo [HATA] dist\%BUILD_NAME%\%BUILD_NAME%.exe olusmadi.
    set "RC=1"
    goto END
)

:: 5. Inno Setup
echo.
echo [3/3] Inno Setup (v%APP_VERSION%)
"%ISCC%" /Q %ISCC_DEFINE% /DMyAppVersion="%APP_VERSION%" "installer\setup.iss"
if errorlevel 1 (
    echo [HATA] Inno Setup derlemesi basarisiz oldu.
    set "RC=1"
    goto END
)

echo.
echo ======================================================================
echo   [BASARILI] %FLAVOR% kurulum paketi hazir
echo   Surum       : %APP_VERSION%
echo   Uygulama    : dist\%BUILD_NAME%\%BUILD_NAME%.exe
echo   Kurulum     : installer\Output\%SETUP_NAME%
echo ======================================================================
set "RC=0"

:END
if not "%NOPAUSE%"=="1" pause
exit /b %RC%
