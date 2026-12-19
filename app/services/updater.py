"""GitHub release üzerinden güncelleme (buyer'daki updater.py ile aynı mantık).

1. releases/latest okunur, etiket (v1.2.3) mevcut sürümle karşılaştırılır.
2. Python sürümüne göre doğru kurulum dosyası seçilir (<3.10 -> Legacy).
3. Kurulum geçici klasöre indirilir ve sessiz modda çalıştırılır; uygulama kapanır.

Bu modül Qt kullanmaz; kullanıcıya soran ve ilerlemeyi gösteren kısım
app/ui/update_prompt.py içindedir.
"""
import logging
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from typing import Callable, Optional, Tuple

import requests

from versiyon import APP_NAME, APP_VERSION, UPDATE_REPO

log = logging.getLogger(__name__)

LATEST_RELEASE_URL = "https://api.github.com/repos/{repo}/releases/latest"
SILENT_ARGS = "/VERYSILENT /SUPPRESSMSGBOXES /FORCECLOSEAPPLICATIONS"
SKIP_ENV = "SATTA_SKIP_UPDATE"


def installer_name() -> str:
    """Bu derlemenin güncellemesinde kullanılacak kurulum dosyasının adı."""
    suffix = "-Legacy" if sys.version_info < (3, 10) else ""  # app/core/qt.py ile aynı sınır
    return "{}-Setup{}.exe".format(APP_NAME, suffix)


def parse_version(text: str) -> Optional[Tuple[int, ...]]:
    try:
        return tuple(int(part) for part in text.strip().lstrip("vV").split("."))
    except ValueError:
        return None


@dataclass(frozen=True)
class UpdateInfo:
    version: str
    download_url: str
    file_name: str


def update_checks_enabled() -> bool:
    """Geliştirme ortamında (python main.py) ve SATTA_SKIP_UPDATE=1 iken kontrol yapılmaz."""
    if os.environ.get(SKIP_ENV, "").strip() in ("1", "true", "yes"):
        return False
    return bool(getattr(sys, "frozen", False))


def find_update(current_version: str = APP_VERSION, timeout: float = 5.0) -> Optional[UpdateInfo]:
    """Daha yeni bir sürüm ve bu derlemeye uygun kurulum dosyası varsa döner."""
    response = requests.get(
        LATEST_RELEASE_URL.format(repo=UPDATE_REPO),
        headers={"Accept": "application/vnd.github+json"},
        timeout=timeout,
    )
    response.raise_for_status()
    release = response.json()

    tag = str(release.get("tag_name") or "")
    latest, current = parse_version(tag), parse_version(current_version)
    if latest is None or current is None or latest <= current:
        return None

    wanted = installer_name()
    for asset in release.get("assets") or []:
        if asset.get("name") == wanted and asset.get("browser_download_url"):
            return UpdateInfo(tag.lstrip("vV"), str(asset["browser_download_url"]), wanted)

    log.warning("Sürüm %s bulundu ama '%s' dosyası release içinde yok.", tag, wanted)
    return None


def download(info: UpdateInfo, on_progress: Callable[[int, int], None],
             is_cancelled: Callable[[], bool] = lambda: False) -> Optional[str]:
    """Kurulum dosyasını indirir; iptal edilirse None döner."""
    target = os.path.join(tempfile.gettempdir(), info.file_name)
    with requests.get(info.download_url, stream=True, timeout=30) as response:
        response.raise_for_status()
        total = int(response.headers.get("content-length") or 0)
        done = 0
        with open(target, "wb") as handle:
            for chunk in response.iter_content(chunk_size=64 * 1024):
                if is_cancelled():
                    return None
                if chunk:
                    handle.write(chunk)
                    done += len(chunk)
                    on_progress(done, total)
    return target


def launch_installer(path: str) -> None:
    """Uygulama kapandıktan birkaç saniye sonra kurulumu sessiz başlatır (buyer ile aynı komut)."""
    command = 'cmd.exe /c ping 127.0.0.1 -n 3 > nul & "{}" {}'.format(path, SILENT_ARGS)
    subprocess.Popen(command, shell=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
