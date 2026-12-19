import logging
from logging.handlers import RotatingFileHandler

from app.core.paths import ensure_dir, logs_dir


def configure_logging(level: int = logging.INFO) -> None:
    log_file = ensure_dir(logs_dir()) / "app.log"
    handler = RotatingFileHandler(log_file, maxBytes=2_000_000, backupCount=5, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))

    root = logging.getLogger()
    root.setLevel(level)
    root.addHandler(handler)
    root.addHandler(logging.StreamHandler())
