"""Dosya yolları.

- Statik dosyalar (ikon, bridge exe): uygulama klasörü (PyInstaller'da _MEIPASS).
- Kullanıcıya özel veriler (kişisel Satta/Logo hesabı, log): %LOCALAPPDATA%.
- Bilgisayardaki tüm kullanıcılar için ortak veriler (SQL bağlantısı, Satta adresi,
  PPM kuralları): %PROGRAMDATA%. RDP sunucusundaki tüm katipler aynı
  ortak ayarları görür.
"""
import os
import sys
from pathlib import Path

VENDOR = "Satta"
APP_FOLDER = "SattaEntegrasyonSeller"


def base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS"))
    return Path(__file__).resolve().parents[2]


def resource_path(*parts: str) -> Path:
    return base_dir().joinpath(*parts)


def user_data_dir() -> Path:
    root = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(root) / VENDOR / APP_FOLDER


def shared_data_dir() -> Path:
    root = os.environ.get("PROGRAMDATA") or "C:/ProgramData"
    return Path(root) / VENDOR / APP_FOLDER


def logs_dir() -> Path:
    return user_data_dir() / "logs"


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def bridge_executable() -> Path:
    """LogoBridge.exe yolu: önce paketlenmiş konum, sonra geliştirme çıktıları."""
    candidates = [
        resource_path("bridge", "publish", "LogoBridge.exe"),
        resource_path("bridge", "LogoBridge", "bin", "Release", "net8.0-windows", "win-x86", "LogoBridge.exe"),
        resource_path("bridge", "LogoBridge", "bin", "Debug", "net8.0-windows", "win-x86", "LogoBridge.exe"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[0]
