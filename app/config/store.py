"""Ayarların okunması ve yazılması.

İki dosya vardır:
- %PROGRAMDATA%\\Satta\\SattaEntegrasyonSeller\\settings.json   (ortak)
- %LOCALAPPDATA%\\Satta\\SattaEntegrasyonSeller\\settings.json  (kişisel)

Hangi alanın hangi dosyaya gideceği schema.py'deki metadata'dan okunur; bu
dosyada alan adı geçmez. Yeni bir ayar eklemek için sadece şemaya alan eklenir.
"""
import json
import logging
import os
from dataclasses import fields
from pathlib import Path
from typing import Any, Dict, Optional

from app.config.schema import ENV_ONLY, SHARED, USER, AppSettings
from app.core import secrets
from app.core.paths import ensure_dir, shared_data_dir, user_data_dir

log = logging.getLogger(__name__)

SETTINGS_FILE_NAME = "settings.json"


class SettingsStore:
    def __init__(self, shared_dir: Optional[Path] = None, user_dir: Optional[Path] = None):
        self._paths = {
            SHARED: (shared_dir or shared_data_dir()) / SETTINGS_FILE_NAME,
            USER: (user_dir or user_data_dir()) / SETTINGS_FILE_NAME,
        }

    def load(self) -> AppSettings:
        raw = {scope: self._read(path) for scope, path in self._paths.items()}
        settings = AppSettings()
        for section_name, section in self._sections(settings):
            for spec in fields(section):
                meta = spec.metadata
                stored = raw.get(meta["scope"], {}).get(section_name, {}).get(spec.name)
                value = self._env_value(meta.get("env"), spec.default)
                if value is None and stored is not None:
                    value = secrets.unprotect(stored) if meta.get("secret") else stored
                if value is not None:
                    setattr(section, spec.name, _coerce(value, spec.default))
        return settings

    def save(self, settings: AppSettings) -> None:
        output: Dict[str, Dict[str, Dict[str, Any]]] = {SHARED: {}, USER: {}}
        for section_name, section in self._sections(settings):
            for spec in fields(section):
                meta = spec.metadata
                if meta["scope"] == ENV_ONLY:
                    continue
                value = getattr(section, spec.name)
                if meta.get("secret"):
                    value = secrets.protect(str(value or ""), machine_scope=meta["scope"] == SHARED)
                output[meta["scope"]].setdefault(section_name, {})[spec.name] = value

        for scope, path in self._paths.items():
            ensure_dir(path.parent)
            path.write_text(json.dumps(output[scope], ensure_ascii=False, indent=2), encoding="utf-8")

    @staticmethod
    def _sections(settings: AppSettings):
        for spec in fields(settings):
            yield spec.name, getattr(settings, spec.name)

    @staticmethod
    def _read(path: Path) -> Dict[str, Any]:
        if not path.exists():
            return {}
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, json.JSONDecodeError):
            log.warning("Ayar dosyası okunamadı, varsayılanlar kullanılıyor: %s", path)
            return {}

    @staticmethod
    def _env_value(env_name: Optional[str], default: Any) -> Any:
        if not env_name or env_name not in os.environ:
            return None
        return _coerce(os.environ[env_name], default)


def _coerce(value: Any, default: Any) -> Any:
    """Dosyadan/ortamdan gelen değeri şemadaki varsayılanın tipine çevirir."""
    if isinstance(default, bool):
        if isinstance(value, str):
            return value.strip().lower() in {"1", "true", "yes", "evet"}
        return bool(value)
    if isinstance(default, int):
        try:
            return int(value)
        except (TypeError, ValueError):
            return default
    return "" if value is None else str(value)
