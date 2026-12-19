from typing import Sequence

from app.core.qt import QAbstractItemView, QHeaderView, QListView, Qt, QTableView
from app.ui.theme import TOKENS


def configure_table(
    view: QTableView, model, stretch_column: int = -1, column_widths: Sequence[int] = ()
) -> QTableView:
    """Tüm tabloların ortak davranışı: satır seçimi, sabit satır yüksekliği, ızgarasız görünüm.

    Sütun ayarları model atandıktan sonra yapılmalı (modelsiz başlıkta PySide2 çöker).
    column_widths: sütun başına genişlik, 0 = varsayılan.
    """
    view.setModel(model)
    view.setSelectionBehavior(QAbstractItemView.SelectRows)
    view.setSelectionMode(QAbstractItemView.SingleSelection)
    view.setShowGrid(False)
    view.setAlternatingRowColors(False)
    view.setWordWrap(False)
    view.verticalHeader().setVisible(False)
    view.verticalHeader().setDefaultSectionSize(TOKENS.size.row_height)
    header = view.horizontalHeader()
    header.setHighlightSections(False)
    header.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    for column, width in enumerate(column_widths):
        if width:
            view.setColumnWidth(column, width)
    if stretch_column >= 0:
        header.setSectionResizeMode(stretch_column, QHeaderView.Stretch)
    return view


def configure_list(view: QListView) -> QListView:
    view.setSelectionMode(QAbstractItemView.SingleSelection)
    view.setUniformItemSizes(True)
    view.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
    return view
