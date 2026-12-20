"""Ayarlar sayfası (buyer entegrasyonundaki Ayarlar sekmesinin seller uyarlaması).

Satta grubu | Logo connector grubu (Bilgi, Database, Connector Kullanıcı, PPM kuralları)
Herkes Logo'ya kendi hesabıyla girer: Logo kullanıcı/parola ve Satta hesabı kişiye
özeldir; SQL bağlantısı ve PPM kuralları bilgisayardaki herkes için ortaktır
(hangi alanın nerede saklandığı config/schema.py'de).
"""
from app.config.schema import REFERENCE_FIELDS, TAX_SOURCE_LOGO_ITEM, TAX_SOURCE_SATTA_LINE, AppSettings
from app.core.qt import QCheckBox, QSpinBox, QWidget, Signal
from app.core.tasks import TaskRunner
from app.integrations.satta.api import api_key_from_settings, store_api_key
from app.integrations.satta.api_key import ApiKey
from app.integrations.satta.endpoints import DEFAULT_BASE_URL
from app.integrations.satta.http_client import SattaHttpClient, normalize_base_url
from app.services.connection_tests import test_logo
from app.services.context import AppContext
from app.ui import strings
from app.ui.components import (
    FormGroup,
    button,
    combo,
    flash_feedback,
    hbox,
    label,
    password_field,
    show_error,
    show_info,
    show_warning,
    text_field,
    vbox,
)
from app.ui.components.inputs import select_combo_data
from app.ui.theme import TOKENS

S = strings.Settings


class SettingsPage(QWidget):
    settings_saved = Signal()

    def __init__(self, context: AppContext, tasks: TaskRunner, parent=None):
        super().__init__(parent)
        self.setObjectName("Canvas")
        self._ctx = context
        self._tasks = tasks
        self._loading = False
        self._api_key = ApiKey()  # tam anahtar yalnızca burada ve şifreli ayar dosyasında durur

        root = vbox(self, margin=TOKENS.space.lg, spacing=TOKENS.space.md)
        root.addWidget(label(S.TITLE, "title"))
        content = hbox(spacing=TOKENS.space.lg)
        content.addWidget(self._build_satta_group(), 1)
        content.addLayout(self._build_logo_column(), 1)
        root.addLayout(content)
        root.addStretch(1)
        self.save_button = button(S.SAVE, "primary")
        root.addWidget(self.save_button)

        self.save_button.clicked.connect(self._save)
        self.satta_login_button.clicked.connect(self._satta_login)
        self.logo_test_button.clicked.connect(self._test_logo)
        for field in (self.satta_url, self.satta_email, self.satta_password):
            field.textChanged.connect(self._satta_credentials_changed)

        self.load()

    # --- Gruplar ----------------------------------------------------------------
    def _build_satta_group(self) -> FormGroup:
        group = FormGroup(S.SATTA_GROUP)
        self.satta_url = group.add_row(S.SATTA_URL, text_field(S.SATTA_URL_PLACEHOLDER))
        self.satta_email = group.add_row(S.SATTA_EMAIL, text_field(S.SATTA_EMAIL_PLACEHOLDER))
        self.satta_password = group.add_row(S.SATTA_PASSWORD, password_field(S.SATTA_PASSWORD_PLACEHOLDER))
        self.satta_api_key = group.add_row(S.SATTA_API_KEY, text_field(S.SATTA_API_KEY_PLACEHOLDER, read_only=True))
        self.satta_login_button = group.add_row("", button(S.SATTA_LOGIN, "secondary"))
        self.satta_use_stub = group.add_widget(QCheckBox(S.SATTA_USE_STUB))
        group.add_widget(label(S.PERSONAL_HINT + ": " + S.SATTA_PERSONAL_FIELDS, "hint"))
        return group

    def _build_logo_column(self):
        column = vbox(spacing=TOKENS.space.md)
        info = FormGroup(S.LOGO_GROUP)
        info.add_widget(label(S.INFO_TEXT, "hint", wrap=True))
        column.addWidget(info)

        database = FormGroup(S.DB_GROUP, hint=S.SHARED_HINT)
        self.db_server = database.add_row(S.DB_SERVER, text_field(S.DB_SERVER_PLACEHOLDER))
        self.db_name = database.add_row(S.DB_NAME, text_field(S.DB_NAME_PLACEHOLDER))
        self.db_user = database.add_row(S.DB_USER, text_field(S.DB_USER_PLACEHOLDER))
        self.db_password = database.add_row(S.DB_PASSWORD, password_field(S.DB_PASSWORD_PLACEHOLDER))
        self.db_driver = database.add_row(S.DB_DRIVER, text_field("SQL Server"))
        self.firm_no = database.add_row(S.FIRM_NO, _spin(1, 999))
        self.period_no = database.add_row(S.PERIOD_NO, _spin(1, 99))
        self.logo_use_demo = database.add_widget(QCheckBox(S.LOGO_USE_DEMO))
        column.addWidget(database)

        user = FormGroup(S.USER_GROUP, hint=S.PERSONAL_HINT)
        self.logo_user = user.add_row(S.LOGO_USER, text_field(S.LOGO_USER_PLACEHOLDER))
        self.logo_password = user.add_row(S.LOGO_PASSWORD, password_field(S.LOGO_PASSWORD_PLACEHOLDER))
        column.addWidget(user)

        rules = FormGroup(S.RULES_GROUP, hint=S.SHARED_HINT)
        self.reference_field = rules.add_row(
            S.REFERENCE_FIELD, combo((S.REFERENCE_FIELD_LABELS.get(name, name), name) for name in REFERENCE_FIELDS)
        )
        rules.add_widget(label(S.REFERENCE_FIELD_HINT, "hint"))
        self.tax_source = rules.add_row(
            S.TAX_SOURCE,
            combo(((S.TAX_SOURCE_SATTA, TAX_SOURCE_SATTA_LINE), (S.TAX_SOURCE_LOGO, TAX_SOURCE_LOGO_ITEM))),
        )
        column.addWidget(rules)

        self.logo_test_button = button(S.LOGO_TEST, "secondary")
        column.addWidget(self.logo_test_button)
        return column

    # --- Yükle / topla ------------------------------------------------------------
    def load(self) -> None:
        self._loading = True
        try:
            s = self._ctx.store.load()
            self.satta_url.setText(normalize_base_url(s.satta.base_url) or DEFAULT_BASE_URL)
            self.satta_email.setText(s.satta.email)
            self.satta_password.setText(s.satta.password)
            self._api_key = api_key_from_settings(s.satta)
            self.satta_use_stub.setChecked(s.satta.use_stub)
            self.db_server.setText(s.logo_sql.server)
            self.db_name.setText(s.logo_sql.database)
            self.db_user.setText(s.logo_sql.db_username)
            self.db_password.setText(s.logo_sql.db_password)
            self.db_driver.setText(s.logo_sql.odbc_driver)
            self.firm_no.setValue(s.logo_sql.firm_no)
            self.period_no.setValue(s.logo_sql.period_no)
            self.logo_use_demo.setChecked(s.logo_sql.use_demo)
            self.logo_user.setText(s.logo_user.logo_user)
            self.logo_password.setText(s.logo_user.logo_password)
            select_combo_data(self.reference_field, s.rules.reference_field)
            select_combo_data(self.tax_source, s.rules.tax_rate_source)
            self._update_satta_button()
        finally:
            self._loading = False

    def collect(self) -> AppSettings:
        s = AppSettings()
        s.satta.base_url = normalize_base_url(self.satta_url.text()) or DEFAULT_BASE_URL
        s.satta.email = self.satta_email.text().strip()
        s.satta.password = self.satta_password.text()
        store_api_key(s.satta, self._api_key)
        s.satta.use_stub = self.satta_use_stub.isChecked()
        s.logo_sql.server = self.db_server.text().strip()
        s.logo_sql.database = self.db_name.text().strip()
        s.logo_sql.db_username = self.db_user.text().strip()
        s.logo_sql.db_password = self.db_password.text()
        s.logo_sql.odbc_driver = self.db_driver.text().strip() or "SQL Server"
        s.logo_sql.firm_no = self.firm_no.value()
        s.logo_sql.period_no = self.period_no.value()
        s.logo_sql.use_demo = self.logo_use_demo.isChecked()
        s.logo_user.logo_user = self.logo_user.text().strip()
        s.logo_user.logo_password = self.logo_password.text()
        s.rules.reference_field = self.reference_field.currentData()
        s.rules.tax_rate_source = self.tax_source.currentData()
        return s

    # --- Kaydet -------------------------------------------------------------------
    def _save(self) -> None:
        self.save_button.setText(S.SAVING)
        self.save_button.setEnabled(False)
        try:
            self._ctx.store.save(self.collect())
            self._ctx.reload()
        except Exception as error:  # noqa: BLE001
            self.save_button.setEnabled(True)
            flash_feedback(self.save_button, S.SAVE_FAILED_FEEDBACK, ok=False, restore_text=S.SAVE)
            show_error(self, error, S.SAVE_ERROR_TITLE)
            return
        self.save_button.setEnabled(True)
        flash_feedback(self.save_button, S.SAVED_FEEDBACK, ok=True, restore_text=S.SAVE)
        self.settings_saved.emit()

    # --- Satta girişi -------------------------------------------------------------
    def _satta_login(self) -> None:
        if not self.satta_email.text().strip() or not self.satta_password.text():
            show_warning(self, strings.Common.WARNING_TITLE, S.SATTA_LOGIN_MISSING)
            return
        client = SattaHttpClient(self.satta_url.text(), self.satta_email.text(), self.satta_password.text())
        self.satta_login_button.setEnabled(False)

        def done(api_key: ApiKey):
            self.satta_login_button.setEnabled(True)
            self.satta_url.setText(client.base_url)
            self._api_key = api_key
            self._ctx.store.save(self.collect())
            self._ctx.reload()
            self._update_satta_button()
            self.settings_saved.emit()
            show_info(self, S.SATTA_LOGIN, S.SATTA_LOGIN_OK.format(_describe_api_key(api_key)))

        def failed(error):
            self.satta_login_button.setEnabled(True)
            show_error(self, error, S.SATTA_LOGIN_ERROR_TITLE)

        self._tasks.run(client.login, done, failed)

    def _satta_credentials_changed(self) -> None:
        if self._loading:
            return
        self._api_key = ApiKey()  # başka hesap/adres: eski anahtar kullanılmaz
        self._update_satta_button()

    def _update_satta_button(self) -> None:
        self.satta_api_key.setText(_describe_api_key(self._api_key))
        if not self._api_key.key:
            self.satta_login_button.setText(S.SATTA_LOGIN)
            self.satta_login_button.setVisible(True)
        elif not self._api_key.is_usable():
            self.satta_login_button.setText(S.SATTA_RENEW_API_KEY)
            self.satta_login_button.setVisible(True)
        else:
            self.satta_login_button.setVisible(False)

    # --- Logo testi ---------------------------------------------------------------
    def _test_logo(self) -> None:
        settings = self.collect()
        self.logo_test_button.setEnabled(False)
        self.logo_test_button.setText(S.LOGO_TESTING)

        def finish():
            self.logo_test_button.setEnabled(True)
            self.logo_test_button.setText(S.LOGO_TEST)

        def done(message):
            finish()
            show_info(self, S.LOGO_TEST_OK_TITLE, message)

        def failed(error):
            finish()
            show_error(self, error, S.LOGO_TEST_ERROR_TITLE)

        self._tasks.run(lambda: test_logo(settings), done, failed)


def _describe_api_key(api_key: ApiKey) -> str:
    """Ekranda tam anahtar değil, Satta'daki 'API Anahtarları' sayfasında görünen ön ek gösterilir."""
    if not api_key.key:
        return ""
    prefix = api_key.prefix or api_key.key[:12]
    expires = api_key.expires
    if expires is None:
        return S.SATTA_API_KEY_NO_DATE.format(prefix=prefix)
    date = expires.astimezone().strftime("%d.%m.%Y %H:%M")
    template = S.SATTA_API_KEY_VALID if api_key.is_usable() else S.SATTA_API_KEY_RENEW
    return template.format(prefix=prefix, date=date)


def _spin(minimum: int, maximum: int) -> QSpinBox:
    widget = QSpinBox()
    widget.setRange(minimum, maximum)
    return widget
