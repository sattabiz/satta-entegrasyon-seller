"""Kalem tablosundaki Kırmızı no hücresi: düzenlenebilen kalemlerde metin kutusu her zaman görünür.

Boş kutuda ipucu yazar. Tıklanınca gerçek düzenleme kutusu tam aynı yere açılır.
Stok kalemlerinde ve gönderilmiş siparişlerde kutu çizilmez.
"""
from app.core.qt import QColor, QPainter, QRect, Qt
from app.ui import strings
from app.ui.delegates.pair_tint import PairTintDelegate
from app.ui.theme import TOKENS


class RedNoCellDelegate(PairTintDelegate):
    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        if not index.flags() & Qt.ItemIsEditable:
            return
        color, space = TOKENS.color, TOKENS.space
        box = _box_rect(option.rect)
        text = index.data(Qt.DisplayRole) or ""

        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QColor(color.border_strong))
        painter.setBrush(QColor(color.surface))
        painter.drawRoundedRect(box.adjusted(0, 0, -1, -1), TOKENS.radius.sm, TOKENS.radius.sm)
        painter.setFont(option.font)
        painter.setPen(QColor(color.text if text else color.text_muted))
        inner = box.adjusted(space.sm, 0, -space.sm, 0)
        shown = painter.fontMetrics().elidedText(text or strings.Lines.RED_NO_PLACEHOLDER, Qt.ElideRight, inner.width())
        painter.drawText(inner, Qt.AlignVCenter | Qt.AlignLeft, shown)
        painter.restore()

    def createEditor(self, parent, option, index):
        editor = super().createEditor(parent, option, index)
        editor.setPlaceholderText(strings.Lines.RED_NO_PLACEHOLDER)
        return editor

    def updateEditorGeometry(self, editor, option, index):
        editor.setGeometry(_box_rect(option.rect))


def _box_rect(cell: QRect) -> QRect:
    return cell.adjusted(TOKENS.space.xs, 2, -TOKENS.space.xs, -3)
