"""Şifrelerin diskte saklanması (Windows DPAPI).

Legacy uygulama şifreleri JSON dosyalarında düz metin tutuyordu. Burada:
- Kullanıcı kapsamı: sadece o Windows kullanıcısı çözebilir (kişisel Logo/Satta şifresi).
- Makine kapsamı: o bilgisayardaki her kullanıcı çözebilir (ortak SQL şifresi).

Saklanan değer "dpapi:<base64>" biçimindedir. Ön eki olmayan değerler düz metin
kabul edilir; elle yazılmış veya eski ayar dosyaları böylece okunabilir ve ilk
kayıtta şifrelenir.
"""
import base64
import ctypes
import logging
import sys

log = logging.getLogger(__name__)

_PREFIX = "dpapi:"
_FALLBACK_PREFIX = "b64:"
_CRYPTPROTECT_UI_FORBIDDEN = 0x01
_CRYPTPROTECT_LOCAL_MACHINE = 0x04


class _DataBlob(ctypes.Structure):
    _fields_ = [("cbData", ctypes.c_uint32), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _blob(data: bytes) -> _DataBlob:
    buffer = ctypes.create_string_buffer(data, len(data))
    return _DataBlob(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char)))


def _blob_bytes(blob: _DataBlob) -> bytes:
    data = ctypes.string_at(blob.pbData, blob.cbData)
    ctypes.windll.kernel32.LocalFree(blob.pbData)
    return data


def _dpapi_protect(data: bytes, machine_scope: bool) -> bytes:
    flags = _CRYPTPROTECT_UI_FORBIDDEN | (_CRYPTPROTECT_LOCAL_MACHINE if machine_scope else 0)
    source, result = _blob(data), _DataBlob()
    if not ctypes.windll.crypt32.CryptProtectData(
        ctypes.byref(source), None, None, None, None, flags, ctypes.byref(result)
    ):
        raise OSError("CryptProtectData başarısız oldu.")
    return _blob_bytes(result)


def _dpapi_unprotect(data: bytes) -> bytes:
    source, result = _blob(data), _DataBlob()
    if not ctypes.windll.crypt32.CryptUnprotectData(
        ctypes.byref(source), None, None, None, None, _CRYPTPROTECT_UI_FORBIDDEN, ctypes.byref(result)
    ):
        raise OSError("CryptUnprotectData başarısız oldu.")
    return _blob_bytes(result)


def protect(plain_text: str, machine_scope: bool = False) -> str:
    if not plain_text:
        return ""
    raw = plain_text.encode("utf-8")
    if sys.platform.startswith("win"):
        return _PREFIX + base64.b64encode(_dpapi_protect(raw, machine_scope)).decode("ascii")
    log.warning("DPAPI yok; şifre yalnızca base64 ile saklanıyor (Windows dışı geliştirme ortamı).")
    return _FALLBACK_PREFIX + base64.b64encode(raw).decode("ascii")


def unprotect(stored: str) -> str:
    if not stored:
        return ""
    try:
        if stored.startswith(_PREFIX):
            return _dpapi_unprotect(base64.b64decode(stored[len(_PREFIX):])).decode("utf-8")
        if stored.startswith(_FALLBACK_PREFIX):
            return base64.b64decode(stored[len(_FALLBACK_PREFIX):]).decode("utf-8")
    except Exception:  # noqa: BLE001 - bozuk/başka kullanıcıya ait değer: boş kabul edilir
        log.warning("Şifreli ayar çözülemedi; alan boş kabul edildi.")
        return ""
    return stored
