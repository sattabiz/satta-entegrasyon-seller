"""Satta müşteri adıyla Logo carisini bulma (Satta'da cari kodu yokken yedek yol).

Satta'daki ad genelde kısaltılmıştır ("Fruko Meşrubat Sanayi"), Logo'daki tam unvandır
("FRUKO MEŞRUBAT SANAYİİ LTD.ŞTİ."). Satta adının her kelimesi, Logo adındaki sıradaki
kelimenin başı olmalıdır; Logo adının sonunda fazladan kelime olabilir. Yalnızca tek
cari uyuyorsa sonuç döner, birden çok uyan varsa katip seçer.
"""
import re
from typing import Iterable, List, Optional

from app.domain.models import Customer

_TR_FOLD = str.maketrans({
    "İ": "i", "I": "i", "ı": "i", "Ş": "s", "ş": "s", "Ğ": "g", "ğ": "g",
    "Ü": "u", "ü": "u", "Ö": "o", "ö": "o", "Ç": "c", "ç": "c",
})
_WORD = re.compile(r"[a-z0-9]+")


def name_words(name: str) -> List[str]:
    return _WORD.findall((name or "").translate(_TR_FOLD).lower())


def name_matches(satta_name: str, logo_name: str) -> bool:
    wanted, words = name_words(satta_name), name_words(logo_name)
    if not wanted or len(wanted) > len(words):
        return False
    return all(word.startswith(part) for part, word in zip(wanted, words))


def customer_by_name(name: str, customers: Iterable[Customer]) -> Optional[Customer]:
    matches = [customer for customer in customers if name_matches(name, customer.name)]
    if len(matches) == 1:
        return matches[0]
    exact = [customer for customer in matches if name_words(customer.name) == name_words(name)]
    return exact[0] if len(exact) == 1 else None
