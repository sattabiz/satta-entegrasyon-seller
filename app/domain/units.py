"""Birim karşılaştırma.

KPT kalemin Satta'daki birimi ile eşleşen Logo ürününün birimi farklıysa
(ör. 5.000 adet <-> kg ile tutulan ürün) katip uyarılır. Aynı birimin farklı
yazımları burada tek bir koda indirgenir; yeni yazımlar sadece bu tabloya eklenir.
"""
_ALIASES = {
    "KG": {"KG", "KGM", "KILO", "KILOGRAM", "KİLOGRAM"},
    "ADET": {"ADET", "AD", "ADT", "PCS", "PIECE", "PIECES", "C62", "NIU"},
    "METRE": {"M", "MT", "MTR", "METRE", "METER", "MTR."},
    "KOLI": {"KOLI", "KOLİ", "KL", "BOX", "CT"},
    "RULO": {"RULO", "RL", "ROLL"},
    "TON": {"TON", "TNE"},
}

_CANONICAL = {alias: code for code, aliases in _ALIASES.items() for alias in aliases}


def normalize_unit(unit: str) -> str:
    key = (unit or "").strip().upper()
    return _CANONICAL.get(key, key)


def units_differ(first: str, second: str) -> bool:
    if not first or not second:
        return False
    return normalize_unit(first) != normalize_unit(second)
