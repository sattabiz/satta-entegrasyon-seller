"""Qt bağlama katmanı.

Uygulamanın geri kalanı Qt'yi yalnızca bu modülden içe aktarır. Böylece
Windows Server 2012 R2 için PySide2 (Python <= 3.9) ve güncel sistemler için
PySide6 aynı kodla çalışır. Buyer entegrasyonundaki qt_compat ile aynı kural:
Python 3.9 ve altı PySide2, üstü PySide6. SATTA_QT_API ortam değişkeni
("pyside2" / "pyside6") bu seçimi ezer.
"""
import os
import sys

_forced = os.environ.get("SATTA_QT_API", "").strip().lower()
_use_pyside2 = _forced == "pyside2" or (not _forced and sys.version_info < (3, 10))

if _use_pyside2:
    from PySide2.QtCore import (  # noqa: F401
        QAbstractListModel,
        QEventLoop,
        QAbstractTableModel,
        QModelIndex,
        QObject,
        QRect,
        QRunnable,
        QSize,
        QSortFilterProxyModel,
        QThread,
        Qt,
        QThreadPool,
        QTimer,
        Signal,
    )
    from PySide2.QtGui import QColor, QFont, QFontMetrics, QIcon, QPainter, QPen  # noqa: F401
    from PySide2.QtWidgets import (  # noqa: F401
        QAbstractItemView,
        QApplication,
        QButtonGroup,
        QCheckBox,
        QComboBox,
        QDialog,
        QFormLayout,
        QFrame,
        QGroupBox,
        QHBoxLayout,
        QHeaderView,
        QLabel,
        QLineEdit,
        QListView,
        QListWidget,
        QMainWindow,
        QMessageBox,
        QProgressDialog,
        QPushButton,
        QSpinBox,
        QSplitter,
        QStackedWidget,
        QStyle,
        QStyledItemDelegate,
        QStyleOptionViewItem,
        QTableView,
        QTabWidget,
        QVBoxLayout,
        QWidget,
    )

    QT_BINDING = "PySide2"
else:
    from PySide6.QtCore import (  # noqa: F401
        QAbstractListModel,
        QEventLoop,
        QAbstractTableModel,
        QModelIndex,
        QObject,
        QRect,
        QRunnable,
        QSize,
        QSortFilterProxyModel,
        QThread,
        Qt,
        QThreadPool,
        QTimer,
        Signal,
    )
    from PySide6.QtGui import QColor, QFont, QFontMetrics, QIcon, QPainter, QPen  # noqa: F401
    from PySide6.QtWidgets import (  # noqa: F401
        QAbstractItemView,
        QApplication,
        QButtonGroup,
        QCheckBox,
        QComboBox,
        QDialog,
        QFormLayout,
        QFrame,
        QGroupBox,
        QHBoxLayout,
        QHeaderView,
        QLabel,
        QLineEdit,
        QListView,
        QListWidget,
        QMainWindow,
        QMessageBox,
        QProgressDialog,
        QPushButton,
        QSpinBox,
        QSplitter,
        QStackedWidget,
        QStyle,
        QStyledItemDelegate,
        QStyleOptionViewItem,
        QTableView,
        QTabWidget,
        QVBoxLayout,
        QWidget,
    )

    QT_BINDING = "PySide6"


def qt_exec(target) -> int:
    """QApplication / QDialog / QMessageBox için exec_() ve exec() farkını gizler."""
    runner = getattr(target, "exec", None) or getattr(target, "exec_")
    return runner()


def refresh_style(widget) -> None:
    """Dinamik property (variant, state...) değişince QSS'in yeniden uygulanmasını sağlar."""
    style = widget.style()
    style.unpolish(widget)
    style.polish(widget)
    widget.update()
