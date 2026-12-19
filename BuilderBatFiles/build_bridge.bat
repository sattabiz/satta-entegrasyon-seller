@echo off
setlocal

:: LogoBridge (LObjects, win-x86, self-contained) -> bridge\publish\LogoBridge.exe
:: Diger build betikleri bunu cagirir; tek basina da calisir.

cd /d "%~dp0.."
echo.
echo [BRIDGE] LogoBridge (win-x86 self-contained) derleniyor...

where dotnet >nul 2>nul
if errorlevel 1 goto NO_DOTNET

set "DOTNET_CLI_TELEMETRY_OPTOUT=1"
set "DOTNET_NOLOGO=1"
dotnet publish bridge\LogoBridge\LogoBridge.csproj -c Release -r win-x86 --self-contained true -nodeReuse:false -o bridge\publish
if errorlevel 1 goto FAILED
goto CHECK

:NO_DOTNET
echo [BILGI] dotnet bulunamadi, mevcut bridge\publish kullanilacak.

:CHECK
if not exist "bridge\publish\LogoBridge.exe" goto MISSING
echo [OK] bridge\publish\LogoBridge.exe hazir.
exit /b 0

:FAILED
echo [HATA] dotnet publish basarisiz oldu.
exit /b 1

:MISSING
echo [HATA] bridge\publish\LogoBridge.exe bulunamadi.
exit /b 1
