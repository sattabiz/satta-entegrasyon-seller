@echo off
:: Modern surum (.venv, Python 3.10+ / PySide6) - Windows 10/11, Server 2016+
call "%~dp0build_installer.bat" modern
exit /b %ERRORLEVEL%
