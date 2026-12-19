@echo off
:: Legacy surum (.venv_legacy, Python 3.8 / PySide2) - Windows Server 2012 R2
call "%~dp0build_installer.bat" legacy
exit /b %ERRORLEVEL%
