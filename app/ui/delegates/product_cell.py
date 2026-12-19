"""Kalem tablosundaki Ürün hücresi: KPT metni italik + "eşleşmedi" rozeti."""
from app.core.qt import QColor, QFont, QStyledItemDelegate, Qt
from app.domain.models import OrderLine
from app.ui import strings
from app.ui.delegates.painting import paint_badge, paint_row_background, text_width
from app.ui.models.roles import OBJECT_ROLE
from app.ui.theme import TOKENS


class ProductCellDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        line: OrderLine = index.data(OBJECT_ROLE)
        if line is None:
            return super().paint(painter, option, index)

        paint_row_background(painter, option)
        rect = option.rect.adjusted(TOKENS.space.sm, 0, -TOKENS.space.sm, 0)
        font = QFont(option.font)
        font.setItalic(line.needs_match)

        painter.save()
        painter.setFont(font)
        painter.setPen(QColor(TOKENS.color.text))
        text = painter.fontMetrics().elidedText(line.display_product, Qt.ElideRight, rect.width() - 90)
        painter.drawText(rect, Qt.AlignVCenter | Qt.AlignLeft, text)
        painter.restore()

        if line.needs_match:
            left = rect.left() + text_width(font, text) + TOKENS.space.md
            paint_badge(painter, left, rect.center().y(), strings.Lines.UNMATCHED_BADGE, "danger", option.font)
