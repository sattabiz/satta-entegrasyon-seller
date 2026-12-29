"""Kalem tablosundaki Ürün hücresi.

Ad her zaman Satta'dan gelen üründür; eşleştirme yalnızca rozeti ve rengi değiştirir.

- Eşleşmemiş kalem: italik + "eşleşmedi" rozeti.
- Katalogdan ürün seçilmiş ama Satta'ya gönderilmemiş: "Satta'ya gönderilmedi" rozeti.
- Satırın eşleşme rengi varsa zemin o renktedir (bkz. PairTintDelegate).
"""
from app.core.qt import QColor, QFont, QStyledItemDelegate, Qt
from app.domain.models import OrderLine
from app.ui import strings
from app.ui.delegates.painting import paint_badge, paint_row_background, text_width
from app.ui.models.roles import OBJECT_ROLE, PAIR_COLOR_ROLE
from app.ui.theme import TOKENS

BADGE_SPACE = 150


class ProductCellDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        line: OrderLine = index.data(OBJECT_ROLE)
        if line is None:
            return super().paint(painter, option, index)

        paint_row_background(painter, option, index.data(PAIR_COLOR_ROLE))
        rect = option.rect.adjusted(TOKENS.space.sm, 0, -TOKENS.space.sm, 0)
        unmatched = line.needs_match and not line.is_planned
        font = QFont(option.font)
        font.setItalic(unmatched)

        painter.save()
        painter.setFont(font)
        painter.setPen(QColor(TOKENS.color.text))
        reserve = BADGE_SPACE if (unmatched or line.is_planned) else 0
        text = painter.fontMetrics().elidedText(line.display_product, Qt.ElideRight, rect.width() - reserve)
        painter.drawText(rect, Qt.AlignVCenter | Qt.AlignLeft, text)
        painter.restore()

        left = rect.left() + text_width(font, text) + TOKENS.space.md
        if line.is_planned:
            paint_badge(painter, left, rect.center().y(), strings.Lines.PLANNED_BADGE, "warning", option.font)
        elif unmatched:
            paint_badge(painter, left, rect.center().y(), strings.Lines.UNMATCHED_BADGE, "danger", option.font)
