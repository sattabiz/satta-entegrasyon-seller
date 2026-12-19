"""Açılışta güncelleme sorusu ve indirme ilerlemesi (buyer'daki akışla aynı)."""
import logging
import os
from typing import Optional

from app.core.qt import QEventLoop, QProgressDialog, Qt, QThread, QWidget, Signal, qt_exec
from app.services import updater
from app.ui import strings
from app.ui.components import ask, show_warning
from versiyon import APP_VERSION

log = logging.getLogger(__name__)


class _DownloadThread(QThread):
    progress = Signal(int, int)
    done = Signal(str)
    failed = Signal(str)

    def __init__(self, info: updater.UpdateInfo):
        super().__init__()
        self._info = info
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    def run(self) -> None:
        try:
            path = updater.download(self._info, self.progress.emit, lambda: self._cancelled)
            self.done.emit(path or "")
        except Exception as exc:  # noqa: BLE001 - kullanıcıya gösterilir
            self.failed.emit(str(exc))


def check_and_update(parent: Optional[QWidget] = None) -> bool:
    """Güncelleme kurulumu başlatıldıysa True döner; çağıran uygulamayı kapatmalıdır."""
    if not updater.update_checks_enabled():
        return False
    try:
        info = updater.find_update()
    except Exception as exc:  # noqa: BLE001 - ağ yoksa uygulama yine açılır
        log.warning("Güncelleme kontrolü başarısız: %s", exc)
        return False
    if info is None:
        return False

    if not ask(parent, strings.Update.TITLE, strings.Update.QUESTION.format(info.version, APP_VERSION)):
        return False

    path = _download_with_progress(parent, info)
    if not path or not os.path.exists(path):
        return False
    log.info("Güncelleme %s kuruluyor: %s", info.version, path)
    updater.launch_installer(path)
    return True


def _download_with_progress(parent: Optional[QWidget], info: updater.UpdateInfo) -> str:
    dialog = QProgressDialog(strings.Update.DOWNLOADING, strings.Update.CANCEL, 0, 100, parent)
    dialog.setWindowTitle(strings.Update.DOWNLOADING_TITLE)
    dialog.setWindowModality(Qt.ApplicationModal)
    dialog.setMinimumDuration(0)
    dialog.setAutoClose(False)
    dialog.setAutoReset(False)
    dialog.resize(400, 100)

    thread = _DownloadThread(info)
    result = {"path": ""}
    loop = QEventLoop()

    def on_progress(done: int, total: int) -> None:
        if total > 0:
            dialog.setValue(int(done * 100 / total))

    def on_done(path: str) -> None:
        result["path"] = path
        loop.quit()

    def on_failed(message: str) -> None:
        show_warning(parent, strings.Common.ERROR_TITLE, strings.Update.DOWNLOAD_ERROR.format(message))
        loop.quit()

    thread.progress.connect(on_progress)
    thread.done.connect(on_done)
    thread.failed.connect(on_failed)
    dialog.canceled.connect(thread.cancel)

    dialog.show()
    thread.start()
    qt_exec(loop)
    thread.wait()
    dialog.close()
    return result["path"]
