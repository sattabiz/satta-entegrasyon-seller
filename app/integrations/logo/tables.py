"""Logo tablo adları.

Firma düzeyi: LG_<firma>_ITEMS, LG_<firma>_CLCARD, LG_<firma>_UNITSETL, LG_<firma>_SHIPINFO
Dönem düzeyi: LG_<firma>_<dönem>_ORFICHE, LG_<firma>_<dönem>_ORFLINE
Numaralar int olarak doğrulandığı ve sütun adları sabit olduğu için
SQL metnine güvenle yerleştirilir; kullanıcı girdisi her zaman parametreyle gider.
"""
from dataclasses import dataclass

from app.core.errors import ConfigurationError


@dataclass(frozen=True)
class LogoTables:
    firm_no: int
    period_no: int

    def __post_init__(self):
        if not 1 <= int(self.firm_no) <= 999:
            raise ConfigurationError("Logo firma numarası 1-999 arasında olmalı.")
        if not 1 <= int(self.period_no) <= 99:
            raise ConfigurationError("Logo dönem numarası 1-99 arasında olmalı.")

    @property
    def _firm(self) -> str:
        return "LG_{:03d}".format(int(self.firm_no))

    @property
    def _period(self) -> str:
        return "{}_{:02d}".format(self._firm, int(self.period_no))

    @property
    def items(self) -> str:
        return self._firm + "_ITEMS"

    @property
    def clcard(self) -> str:
        return self._firm + "_CLCARD"

    @property
    def unitsetl(self) -> str:
        return self._firm + "_UNITSETL"

    @property
    def shipinfo(self) -> str:
        return self._firm + "_SHIPINFO"

    @property
    def orfiche(self) -> str:
        return self._period + "_ORFICHE"

    @property
    def orfline(self) -> str:
        return self._period + "_ORFLINE"

