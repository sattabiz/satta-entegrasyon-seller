"""Arka plan işleri.

Satta API ve SQL çağrıları ekranı dondurmasın diye QThreadPool'da çalışır;
sonuç ve hata, Qt sinyaliyle tekrar arayüz thread'ine döner.
"""
import logging
from typing import Any, Callable, Optional

from app.core.errors import AppError
from app.core.qt import QObject, QRunnable, QThreadPool, Signal

log = logging.getLogger(__name__)


class _Signals(QObject):
    succeeded = Signal(object)
    failed = Signal(object)
    progress = Signal(object)


class _Job(QRunnable):
    def __init__(self, fn: Callable[[], Any], signals: _Signals):
        super().__init__()
        self._fn = fn
        self.signals = signals

    def run(self) -> None:
        try:
            result = self._fn()
        except AppError as exc:  # beklenen hata (ayar eksik, Satta/Logo hatası): iz gereksiz
            log.warning("Arka plan işi: %s", exc)
            self.signals.failed.emit(exc)
        except Exception as exc:  # noqa: BLE001 - tüm hatalar arayüze iletilir
            log.exception("Arka plan işi hata verdi")
            self.signals.failed.emit(exc)
        else:
            self.signals.succeeded.emit(result)


class TaskRunner(QObject):
    """run(fn, on_success, on_error): fn arka planda, callback'ler arayüz thread'inde.

    on_progress verilirse fn tek argümanla çağrılır: report(değer). report arka
    plandan çağrılır, on_progress(değer) arayüz thread'inde çalışır.
    """

    def __init__(self, parent: Optional[QObject] = None):
        super().__init__(parent)
        self._pool = QThreadPool.globalInstance()
        self._alive = set()

    def run(
        self,
        fn: Callable[[], Any],
        on_success: Optional[Callable[[Any], None]] = None,
        on_error: Optional[Callable[[Exception], None]] = None,
        on_progress: Optional[Callable[[Any], None]] = None,
    ) -> None:
        signals = _Signals()
        self._alive.add(signals)
        if on_progress is not None:
            signals.progress.connect(on_progress)
            job_fn = fn
            fn = lambda: job_fn(signals.progress.emit)  # noqa: E731

        def finish(handler, value):
            self._alive.discard(signals)
            if handler:
                handler(value)

        signals.succeeded.connect(lambda value: finish(on_success, value))
        signals.failed.connect(lambda exc: finish(on_error, exc))
        self._pool.start(_Job(fn, signals))
