@echo off
setlocal

:: Derleme ortamlarini kurar (bir kez yeterli; requirements degisince tekrar calistirin).
::   .venv_legacy : Python 3.8  + requirements_legacy.txt  (Server 2012 R2 icin)
::   .venv        : Python 3.12 + requirements.txt         (modern Windows icin)
:: Python'lar "py" baslaticisiyla bulunur: py -3.8 / py -3.12

cd /d "%~dp0.."

echo [1/2] .venv_legacy (Python 3.8)
py -3.8 --version >nul 2>nul
if errorlevel 1 (
    echo [ATLANDI] Python 3.8 kurulu degil.
) else (
    if not exist ".venv_legacy\Scripts\python.exe" py -3.8 -m venv .venv_legacy
    ".venv_legacy\Scripts\python.exe" -m pip install --upgrade pip
    ".venv_legacy\Scripts\python.exe" -m pip install -r requirements_legacy.txt
)

echo.
echo [2/2] .venv (Python 3.12)
py -3.12 --version >nul 2>nul
if errorlevel 1 (
    echo [ATLANDI] Python 3.12 kurulu degil.
) else (
    if not exist ".venv\Scripts\python.exe" py -3.12 -m venv .venv
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)

echo.
echo Tamamlandi.
if not "%NOPAUSE%"=="1" pause
