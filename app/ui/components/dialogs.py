from app.core.errors import AppError
from app.core.paths import logs_dir
from app.core.qt import QMessageBox, QWidget, qt_exec
from app.ui import strings


def show_info(parent: QWidget, title: str, text: str) -> None:
    QMessageBox.information(parent, title, text)


def show_warning(parent: QWidget, title: str, text: str) -> None:
    QMessageBox.warning(parent, title, text)


def show_error(parent: QWidget, error: Exception, title: str = strings.Common.ERROR_TITLE) -> None:
    QMessageBox.critical(parent, title, error_text(error))


def error_text(error: Exception) -> str:
    """AppError mesajı zaten katip için yazılmıştır; diğerleri program hatasıdır."""
    if isinstance(error, AppError):
        return str(error) or strings.Common.UNEXPECTED_ERROR.format(error.__class__.__name__, "", logs_dir())
    return strings.Common.UNEXPECTED_ERROR.format(error.__class__.__name__, error, logs_dir())


def confirm(parent: QWidget, title: str, text: str) -> bool:
    return ask(parent, title, text, QMessageBox.Question)


def ask(parent: QWidget, title: str, text: str, icon=QMessageBox.Warning) -> bool:
    box = QMessageBox(icon, title, text, parent=parent)
    yes = box.addButton(strings.Common.YES, QMessageBox.YesRole)
    box.addButton(strings.Common.NO, QMessageBox.NoRole)
    qt_exec(box)
    return box.clickedButton() is yes
