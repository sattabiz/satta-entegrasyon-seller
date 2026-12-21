"""Kalem tablosunun hücreleri: eşleşme rengi olan satır, seçim mavisi yerine o rengi alır.

İlk sütunda rengin koyu tonunda bir şerit çizilir; sağdaki katalogda aynı renk
eşleştirilen ürünü gösterir.
"""
from app.core.qt import QColor, QStyle, QStyledItemDelegate, QStyleOptionViewItem
from app.ui.delegates.painting import paint_pair_bar
from app.ui.models.roles import PAIR_COLOR_ROLE


class PairTintDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        tint = index.data(PAIR_COLOR_ROLE)
        if tint is None:
            return super().paint(painter, option, index)
        painter.fillRect(option.rect, QColor(tint[1]))
        if index.column() == 0:
            paint_pair_bar(painter, option.rect, tint)
        plain = QStyleOptionViewItem(option)
        plain.state = plain.state & ~QStyle.State_Selected
        super().paint(painter, plain, index)
