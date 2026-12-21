"""Katalog listesindeki ürün kartı (SVG'deki üç satırlık görünüm):

    Mavi poşet 40x60 baskılı                    (kalın)
    Kod 150.40.60 · Müşteri A
    14.10.2026 · Sipariş SS-0912 · Kırmızı no 308901

Eşleşme renkleri (set_pairing):
- Seçili ürün, alttaki tabloda seçili kalemin rengini alır.
- Bir kaleme seçilmiş (Satta'ya gönderilmemiş) ürün o kalemin renginde şerit ve
  "2. kalem" rozetiyle gösterilir.
"""
from typing import Dict, List, Optional, Tuple

from app.core.qt import QColor, QFont, QSize, QStyle, QStyledItemDelegate, Qt
from app.domain.models import CatalogItem
from app.ui import strings
from app.ui.delegates.painting import (
    paint_badge, paint_pair_bar, paint_row_background, pair_color, small_font, text_width,
)
from app.ui.formatting import format_date
from app.ui.models.roles import OBJECT_ROLE
from app.ui.theme import TOKENS

S = strings.Catalogue


class CatalogItemDelegate(QStyledItemDelegate):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._active_tint: Optional[Tuple[str, str]] = None
        self._planned: Dict[str, List[int]] = {}

    def set_pairing(self, active_position: Optional[int], planned: Dict[str, List[int]]) -> None:
        """active_position: seçili kalemin sırası (eşleştirilebilirse). planned: ürün kodu -> kalem sıraları."""
        self._active_tint = pair_color(active_position) if active_position else None
        self._planned = planned

    def sizeHint(self, option, index):
        return QSize(option.rect.width(), TOKENS.size.catalogue_row_height)

    def paint(self, painter, option, index):
        item: CatalogItem = index.data(OBJECT_ROLE)
        if item is None:
            return super().paint(painter, option, index)

        positions = self._planned.get(item.code, [])
        if option.state & QStyle.State_Selected and self._active_tint is not None:
            tint = self._active_tint
        else:
            tint = pair_color(positions[0]) if positions else None
        paint_row_background(painter, option, tint)
        if tint is not None:
            paint_pair_bar(painter, option.rect, tint)
        rect = option.rect.adjusted(TOKENS.space.md, TOKENS.space.xs + 2, -TOKENS.space.md, -TOKENS.space.xs)
        badges_width = self._paint_pair_badges(painter, rect, positions, option.font)
        line_height = rect.height() // 3

        title_font = QFont(option.font)
        title_font.setBold(True)
        detail_font = small_font(option.font)

        painter.save()
        title_rect = rect.adjusted(0, 0, -badges_width, 0)
        self._text(painter, title_rect, 0, line_height, title_font, TOKENS.color.text, item.name)
        code_line = S.ROW_CODE.format(item.code)
        if item.last_customer_name:
            code_line += " · " + item.last_customer_name
        self._text(painter, rect, 1, line_height, detail_font, TOKENS.color.text_secondary, code_line)
        self._text(painter, rect, 2, line_height, detail_font, TOKENS.color.text_secondary, self._order_line(item))
        painter.setPen(QColor(TOKENS.color.border_subtle))
        painter.drawLine(option.rect.bottomLeft(), option.rect.bottomRight())
        painter.restore()

    @staticmethod
    def _paint_pair_badges(painter, rect, positions: List[int], base_font) -> int:
        """Sağ üstte "2. kalem" rozetleri (sağdan sola); kapladığı genişliği döner."""
        right = rect.right()
        center_y = rect.top() + rect.height() // 6
        for position in reversed(positions):
            text = S.PAIR_BADGE.format(position)
            strong, _soft = pair_color(position)
            width = text_width(small_font(base_font), text) + 2 * TOKENS.space.sm
            right -= width
            paint_badge(painter, right, center_y, text, (TOKENS.color.text_inverse, strong), base_font)
            right -= TOKENS.space.xs
        return rect.right() - right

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
