import logging
import sys

from app.config.store import SettingsStore
from app.core.logging_setup import configure_logging
from app.core.qt import QT_BINDING, QApplication, QIcon, qt_exec
from app.core.paths import resource_path
from app.services.context import AppContext
from app.ui.main_window import MainWindow
from app.ui.theme import apply_theme
from app.ui.update_prompt import check_and_update
from versiyon import APP_DISPLAY_NAME, APP_VERSION


def run() -> int:
    configure_logging()
    logging.getLogger(__name__).info("%s v%s başlıyor (%s, Python %s)", APP_DISPLAY_NAME, APP_VERSION, QT_BINDING, sys.version.split()[0])

    app = QApplication(sys.argv)
    app.setApplicationName(APP_DISPLAY_NAME)
    icon = resource_path("App_Icons", "exeIcon.ico")
    if icon.exists():
        app.setWindowIcon(QIcon(str(icon)))
    apply_theme(app)

    # Buyer'daki gibi: pencere açılmadan önce GitHub release kontrolü.
    if check_and_update():
        return 0

    window = MainWindow(AppContext(SettingsStore()))
    window.show()
    return qt_exec(app)
