"""Bağımlılıkların tek yerden kurulması.

Ayarlar kaydedildiğinde reload() ile Satta API'si, Logo katalog deposu ve
Logo yazıcısı yeni ayarlarla yeniden oluşturulur. Ekranlar servisleri her
seferinde context'ten alır, bu yüzden eski referans tutmaz.
"""
import logging
from typing import Optional

from app.config.schema import AppSettings
from app.config.store import SettingsStore
from app.core.paths import bridge_executable
from app.integrations.logo.bridge import LogoBridgeClient
from app.integrations.logo.catalog_repository import SqlCatalogRepository
from app.integrations.logo.demo import DemoCatalogRepository, DemoLogoOrderWriter
from app.integrations.satta.api import api_key_from_settings, create_satta_api, store_api_key
from app.integrations.satta.api_key import ApiKey
from app.services.catalog_service import CatalogService
from app.services.order_service import OrderService
from app.services.pending_writebacks import PendingWritebacks
from app.services.send_service import SendService

log = logging.getLogger(__name__)


def build_catalog_repository(settings: AppSettings):
    if settings.logo_sql.use_demo:
        return DemoCatalogRepository()
    return SqlCatalogRepository(settings.logo_sql)


def build_logo_writer(settings: AppSettings):
    if settings.logo_sql.use_demo:
        return DemoLogoOrderWriter()
    return LogoBridgeClient(bridge_executable(), settings.logo_sql, settings.logo_user)


class AppContext:
    def __init__(self, store: SettingsStore, pending: Optional[PendingWritebacks] = None):
        self.store = store
        self.pending = pending or PendingWritebacks()
        self.reload()

    def reload(self) -> None:
        self.settings: AppSettings = self.store.load()
        satta_api = create_satta_api(self.settings.satta, on_api_key_changed=self._save_api_key)
        self.catalog = CatalogService(build_catalog_repository(self.settings))
        self.orders = OrderService(satta_api, self.pending, self.catalog)
        self.sender = SendService(satta_api, self.catalog, build_logo_writer(self.settings), self.pending)

    @property
    def satta_ready(self) -> bool:
        """Satta'ya bağlanacak bilgi girilmiş mi (geçerli anahtar ya da e-posta + şifre)."""
        satta = self.settings.satta
        has_login = bool(satta.email.strip() and satta.password)
        return satta.use_stub or has_login or api_key_from_settings(satta).is_usable()

    @property
    def logo_ready(self) -> bool:
        """Logo veritabanı bilgileri girilmiş mi."""
        return self.settings.logo_sql.use_demo or self.settings.logo_sql.is_configured

    def _save_api_key(self, api_key: ApiKey) -> None:
        """Arka planda alınan yeni anahtarı kaydeder (bir sonraki açılışta yeniden giriş gerekmez)."""
        current = self.store.load()
        store_api_key(current.satta, api_key)
        self.store.save(current)
        store_api_key(self.settings.satta, api_key)
