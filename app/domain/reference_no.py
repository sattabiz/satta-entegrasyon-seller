"""Kırmızı numaralardan Logo siparişinin Reference No metnini üretir.

PPM'deki elle yazım kuralı (field-findings/1, 2):
- ardışık iki form:   308947, 308948          -> "308947-8"
- ardışık 3+ form:    319687 ... 319693       -> "319687-...-93"
- tek form:           308947                  -> "308947"
Bitiş numarasının yalnızca başlangıçtan farklılaşan son haneleri yazılır.
Ardışık olmayan gruplar ve sayısal olmayan değerler virgülle eklenir.
"""
from typing import Iterable, List


def build_reference_no(red_numbers: Iterable[str]) -> str:
    cleaned = [value.strip() for value in red_numbers if value and value.strip()]
    numeric = sorted({int(value) for value in cleaned if value.isdigit()})
    others = [value for value in cleaned if not value.isdigit()]

    parts = [_format_run(run) for run in _consecutive_runs(numeric)]
    parts.extend(dict.fromkeys(others))  # sırayı koruyarak tekrarları atar
    return ", ".join(parts)


def _consecutive_runs(numbers: List[int]) -> List[List[int]]:
    runs: List[List[int]] = []
    for number in numbers:
        if runs and number == runs[-1][-1] + 1:
            runs[-1].append(number)
        else:
            runs.append([number])
    return runs


def _format_run(run: List[int]) -> str:
    start, end = str(run[0]), str(run[-1])
    if len(run) == 1:
        return start
    suffix = _differing_suffix(start, end)
    return "{}-{}".format(start, suffix) if len(run) == 2 else "{}-...-{}".format(start, suffix)


def _differing_suffix(start: str, end: str) -> str:
    if len(start) != len(end):
        return end
    common = 0
    while common < len(start) and start[common] == end[common]:
        common += 1
    return end[common:]
