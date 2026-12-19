"""Delegate'lerin ortak çizim yardımcıları; renkler token'lardan gelir."""
from app.core.qt import QColor, QFont, QFontMetrics, QPainter, QRect, QStyle, Qt
from app.ui.theme import TOKENS

_TONES = {
    "danger": (TOKENS.color.danger, TOKENS.color.danger_soft),
    "muted": (TOKENS.color.text_secondary, TOKENS.color.header),
}


def paint_row_background(painter: QPainter, option) -> None:
    color = TOKENS.color.selection if option.state & QStyle.State_Selected else TOKENS.color.surface
    painter.fillRect(option.rect, QColor(color))


def small_font(base: QFont) -> QFont:
    font = QFont(base)
    font.setPixelSize(TOKENS.font.size_sm)
    return font


def paint_badge(painter: QPainter, left: int, center_y: int, text: str, tone: str, base_font: QFont) -> int:
    """Hap biçimli rozet çizer; rozetin genişliğini döndürür."""
    foreground, background = _TONES[tone]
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
