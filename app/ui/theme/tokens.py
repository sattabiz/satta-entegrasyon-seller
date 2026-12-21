"""Tasarım token'ları: uygulamanın tüm görsel değerleri BURADA.

Renk, boşluk, köşe ve yazı boyutu başka hiçbir dosyada sabit olarak yazılmaz.
Değerler features/assets/1-new-orders-layout.svg tasarımından alınmıştır.
Bir rengi değiştirmek için yalnızca bu dosya güncellenir; QSS (stylesheet.py)
ve özel çizimler (delegates) değeri buradan okur.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Colors:
    canvas: str = "#f4f5f7"           # pencere zemini
    surface: str = "#ffffff"          # panel, tablo, liste
    surface_muted: str = "#f7f8fa"    # başlık şeridi
    header: str = "#eceef1"           # tablo başlığı, sekme çubuğu
    chrome: str = "#dfe2e7"           # yan menü
    border: str = "#c8ccd2"
    border_subtle: str = "#e3e6ea"
    border_strong: str = "#9aa1ab"    # input kenarı
    text: str = "#222222"
    text_secondary: str = "#555555"
    text_muted: str = "#8a919b"
    text_inverse: str = "#ffffff"
    primary: str = "#1f6feb"
    primary_hover: str = "#1a5fd0"
    primary_pressed: str = "#164fb0"
    selection: str = "#d6e6fb"
    danger: str = "#b3261e"
    danger_soft: str = "#fde2e0"
    success: str = "#2e7d32"
    success_soft: str = "#e3f1e4"
    warning: str = "#8a5a00"
    warning_soft: str = "#fff3d6"


@dataclass(frozen=True)
class MatchColors:
    """Kalem–ürün eşleşme renkleri: (koyu, açık). Kalem sırasına göre dönerek kullanılır;
    kalem satırı ve sağdaki ürün aynı rengi alır."""

    pairs: tuple = (
        ("#1f6feb", "#dce9fd"),   # mavi
        ("#2e7d32", "#dcefdd"),   # yeşil
        ("#c25e00", "#fde7d2"),   # turuncu
        ("#7b3fbf", "#ece1f8"),   # mor
        ("#00838f", "#d5eff1"),   # camgöbeği
        ("#c2185b", "#f9dde8"),   # pembe
    )


@dataclass(frozen=True)
class Spacing:
    xs: int = 4
    sm: int = 8
    md: int = 12
    lg: int = 16
    xl: int = 24


@dataclass(frozen=True)
class Radius:
    sm: int = 3
    md: int = 4
    pill: int = 9


@dataclass(frozen=True)
class Typography:
    family: str = "Segoe UI"
    size_sm: int = 11
    size_md: int = 13
    size_lg: int = 15
    size_xl: int = 18


@dataclass(frozen=True)
class Metrics:
    control_height: int = 30
    row_height: int = 30
    catalogue_row_height: int = 60
    nav_width: int = 168
    badge_height: int = 18


@dataclass(frozen=True)
class Tokens:
    color: Colors = Colors()
    match: MatchColors = MatchColors()
    space: Spacing = Spacing()
    radius: Radius = Radius()
    font: Typography = Typography()
    size: Metrics = Metrics()


TOKENS = Tokens()
