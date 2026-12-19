@echo off
setlocal

cd /d "%~dp0.."

:MENU
cls
echo ======================================================================
echo         SATTA ENTEGRASYON SATICI - KURULUM DERLEME MERKEZI
echo ======================================================================
echo.
echo   [1] Legacy surum   (.venv_legacy - Python 3.8 / PySide2, Server 2012 R2)
echo       ==^> installer\Output\SattaEntegrasyonSeller-Setup-Legacy.exe
echo.
echo   [2] Modern surum   (.venv - Python 3.12 / PySide6)
echo       ==^> installer\Output\SattaEntegrasyonSeller-Setup.exe
echo.
echo   [3] Her ikisi
echo.
echo   [4] Yalnizca LogoBridge (win-x86) derle
echo.
echo   [5] Derleme ortamlarini kur (.venv_legacy / .venv)
echo.
echo   [6] Cikis
echo.
echo ======================================================================
set "SECIM="
set /p SECIM="Seciminiz [1-6]: "

if "%SECIM%"=="1" call "%~dp0build_installer.bat" legacy & goto MENU
if "%SECIM%"=="2" call "%~dp0build_installer.bat" modern & goto MENU
if "%SECIM%"=="3" goto BOTH
if "%SECIM%"=="4" goto BRIDGE
if "%SECIM%"=="5" call "%~dp0setup_venvs.bat" & goto MENU
if "%SECIM%"=="6" exit /b 0

echo Gecersiz secim.
ping 127.0.0.1 -n 2 >nul
goto MENU

:BOTH
set "NOPAUSE=1"
call "%~dp0build_installer.bat" legacy
call "%~dp0build_installer.bat" modern
set "NOPAUSE="
echo.
dir /b installer\Output\*.exe 2>nul
pause
goto MENU

:BRIDGE
call "%~dp0build_bridge.bat"
pause
goto MENU
