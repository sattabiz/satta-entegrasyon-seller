"""Delegate'lerin ortak çizim yardımcıları; renkler token'lardan gelir."""
from typing import Optional, Tuple

from app.core.qt import QColor, QFont, QFontMetrics, QPainter, QRect, QStyle, Qt
from app.ui.theme import TOKENS

_TONES = {
    "danger": (TOKENS.color.danger, TOKENS.color.danger_soft),
    "muted": (TOKENS.color.text_secondary, TOKENS.color.header),
    "warning": (TOKENS.color.warning, TOKENS.color.warning_soft),
}
PAIR_BAR_WIDTH = 4


def pair_color(position: int) -> Tuple[str, str]:
    """Kalem sırasına göre eşleşme rengi (koyu, açık)."""
    pairs = TOKENS.match.pairs
    return pairs[(max(position, 1) - 1) % len(pairs)]


def paint_row_background(painter: QPainter, option, tint: Optional[Tuple[str, str]] = None) -> None:
    """Satır zemini. tint verilirse seçim rengi yerine eşleşme renginin açık tonu kullanılır."""
    if tint is not None:
        painter.fillRect(option.rect, QColor(tint[1]))
        return
    color = TOKENS.color.selection if option.state & QStyle.State_Selected else TOKENS.color.surface
    painter.fillRect(option.rect, QColor(color))


def paint_pair_bar(painter: QPainter, rect: QRect, tint: Tuple[str, str]) -> None:
    """Eşleşme renginin koyu tonunda sol şerit."""
    painter.fillRect(QRect(rect.left(), rect.top(), PAIR_BAR_WIDTH, rect.height()), QColor(tint[0]))


def small_font(base: QFont) -> QFont:
    font = QFont(base)
    font.setPixelSize(TOKENS.font.size_sm)
    return font


def paint_badge(painter: QPainter, left: int, center_y: int, text: str, tone, base_font: QFont) -> int:
    """Hap biçimli rozet çizer; rozetin genişliğini döndürür.

    tone: "danger" | "muted" | "warning" ya da (yazı rengi, zemin rengi).
    """
    foreground, background = _TONES[tone] if isinstance(tone, str) else tone
    font = small_font(base_font)
    metrics = QFontMetrics(font)
    width = metrics.horizontalAdvance(text) if hasattr(metrics, "horizontalAdvance") else metrics.width(text)
    width += 2 * TOKENS.space.sm
    height = TOKENS.size.badge_height
    rect = QRect(left, center_y - height // 2, width, height)

    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(background))
    painter.drawRoundedRect(rect, TOKENS.radius.pill, TOKENS.radius.pill)
    painter.setPen(QColor(foreground))
    painter.setFont(font)
    painter.drawText(rect, Qt.AlignCenter, text)
    painter.restore()
    return width


def text_width(font: QFont, text: str) -> int:
    metrics = QFontMetrics(font)
    return metrics.horizontalAdvance(text) if hasattr(metrics, "horizontalAdvance") else metrics.width(text)
