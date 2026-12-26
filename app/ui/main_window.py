"""Ana pencere: solda menü (Yeni Siparişler / Ayarlar), sağda sayfalar."""
from app.core.qt import QButtonGroup, QFrame, QMainWindow, QStackedWidget, QWidget
from app.core.tasks import TaskRunner
from app.services.context import AppContext
from app.ui import strings
from app.ui.components import hbox, label, nav_button, vbox
from app.ui.pages.new_orders import NewOrdersPage
from app.ui.pages.settings import SettingsPage
from app.ui.theme import TOKENS
from versiyon import APP_VERSION


class MainWindow(QMainWindow):
    def __init__(self, context: AppContext):
        super().__init__()
        self.setWindowTitle("{} v{} — {}".format(strings.Window.TITLE, APP_VERSION, strings.Nav.NEW_ORDERS))
        self.resize(1280, 780)
        self.setMinimumSize(1100, 680)

        self._tasks = TaskRunner(self)
        self.new_orders = NewOrdersPage(context, self._tasks)
        self.settings = SettingsPage(context, self._tasks)

        self.stack = QStackedWidget()
        self.stack.addWidget(self.new_orders)
        self.stack.addWidget(self.settings)

        central = QWidget()
        row = hbox(central, spacing=0)
        row.addWidget(self._build_nav())
        row.addWidget(self.stack, 1)
        self.setCentralWidget(central)

        self.new_orders.status_message.connect(lambda text: self.statusBar().showMessage(text))
        self.settings.settings_saved.connect(self.new_orders.reload_after_settings)
        self.new_orders.settings_requested.connect(self._settings_button.click)
        self.new_orders.refresh()

    def _build_nav(self) -> QFrame:
        nav = QFrame()
        nav.setProperty("role", "nav")
        nav.setFixedWidth(TOKENS.size.nav_width)
        layout = vbox(nav, margin=TOKENS.space.sm, spacing=TOKENS.space.xs)
        layout.addWidget(label("Satta", "app-title"))
        layout.addSpacing(TOKENS.space.md)

        group = QButtonGroup(self)
        group.setExclusive(True)
        for index, text in enumerate((strings.Nav.NEW_ORDERS, strings.Nav.SETTINGS)):
            item = nav_button(text)
            group.addButton(item, index)
            layout.addWidget(item)
            item.clicked.connect(lambda _checked=False, i=index, t=text: self._show_page(i, t))
            item.setChecked(index == 0)
        self._settings_button = group.button(1)
        layout.addStretch(1)
        return nav

    def _show_page(self, index: int, title: str) -> None:
        self.stack.setCurrentIndex(index)
        self.setWindowTitle("{} v{} — {}".format(strings.Window.TITLE, APP_VERSION, title))
