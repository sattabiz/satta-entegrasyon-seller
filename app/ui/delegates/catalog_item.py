"""Katalog listesindeki ürün kartı (SVG'deki üç satırlık görünüm):

    Mavi poşet 40x60 baskılı                    (kalın)
    Kod 150.40.60 · Müşteri A
    14.10.2026 · Sipariş SS-0912 · Kırmızı no 308901
"""
from app.core.qt import QColor, QFont, QSize, QStyledItemDelegate, Qt
from app.domain.models import CatalogItem
from app.ui import strings
from app.ui.delegates.painting import paint_row_background, small_font
from app.ui.formatting import format_date
from app.ui.models.roles import OBJECT_ROLE
from app.ui.theme import TOKENS

S = strings.Catalogue


class CatalogItemDelegate(QStyledItemDelegate):
    def sizeHint(self, option, index):
        return QSize(option.rect.width(), TOKENS.size.catalogue_row_height)

    def paint(self, painter, option, index):
        item: CatalogItem = index.data(OBJECT_ROLE)
        if item is None:
            return super().paint(painter, option, index)

        paint_row_background(painter, option)
        rect = option.rect.adjusted(TOKENS.space.md, TOKENS.space.xs + 2, -TOKENS.space.md, -TOKENS.space.xs)
        line_height = rect.height() // 3

        title_font = QFont(option.font)
        title_font.setBold(True)
        detail_font = small_font(option.font)

        painter.save()
        self._text(painter, rect, 0, line_height, title_font, TOKENS.color.text, item.name)
        code_line = S.ROW_CODE.format(item.code)
        if item.last_customer_name:
            code_line += " · " + item.last_customer_name
        self._text(painter, rect, 1, line_height, detail_font, TOKENS.color.text_secondary, code_line)
        self._text(painter, rect, 2, line_height, detail_font, TOKENS.color.text_secondary, self._order_line(item))
        painter.setPen(QColor(TOKENS.color.border_subtle))
        painter.drawLine(option.rect.bottomLeft(), option.rect.bottomRight())
        painter.restore()

    @staticmethod
    def _order_line(item: CatalogItem) -> str:
        if not item.last_order_no:
            return S.ROW_NEVER_ORDERED
        return S.ROW_ORDER.format(format_date(item.last_order_date), item.last_order_no, item.last_red_no or strings.Common.DASH)

    @staticmethod
    def _text(painter, rect, row, line_height, font, color, text):
        painter.setFont(font)
        painter.setPen(QColor(color))
        target = rect.adjusted(0, row * line_height, 0, 0)
        target.setHeight(line_height)
        elided = painter.fontMetrics().elidedText(text, Qt.ElideRight, target.width())
        painter.drawText(target, Qt.AlignVCenter | Qt.AlignLeft, elided)
