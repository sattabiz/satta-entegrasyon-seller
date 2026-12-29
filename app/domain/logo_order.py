"""PPM'in Logo satış siparişi kuralları.

- Özel Kod (ORFICHE.SPECODE): her siparişte sabit "P".
- Doküman İzleme No (ORFICHE.DOCTRACKINGNR): katibin kalemlere girdiği kırmızı
  numaralar, girildiği gibi (kısaltılmadan), kalem sırasıyla virgülle yan yana.
- Sevkiyat adresi (ORFICHE.SHIPINFOREF): carinin Logo'daki adreslerinden katip her gönderimde seçer.
"""
from typing import Iterable

SPECIAL_CODE = "P"
SPECIAL_CODE_COLUMN = "SPECODE"
RED_NO_COLUMN = "DOCTRACKINGNR"
RED_NO_SEPARATOR = ", "


def join_red_numbers(red_numbers: Iterable[str]) -> str:
    return RED_NO_SEPARATOR.join(value.strip() for value in red_numbers if value and value.strip())
