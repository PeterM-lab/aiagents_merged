from __future__ import annotations
import logging
import os

DEFAULT_FMT = "[%(levelname)s] %(asctime)s %(name)s: %(message)s"
DEFAULT_DATEFMT = "%Y-%m-%d %H:%M:%S"


def _coerce_level(level: str | None) -> int:
    lvl = (level or os.getenv("LOG_LEVEL", "INFO")).upper()
    return getattr(logging, lvl, logging.INFO)


def _ensure_formatter(logger: logging.Logger, fmt: str, datefmt: str) -> None:
    formatter = logging.Formatter(fmt=fmt, datefmt=datefmt)
    for h in logger.handlers:
        h.setFormatter(formatter)


def setup_logging(level: str | None = None) -> None:
    lvl = _coerce_level(level)
    root = logging.getLogger()
    if root.handlers:
        root.setLevel(lvl)
        _ensure_formatter(root, DEFAULT_FMT, DEFAULT_DATEFMT)
    else:
        logging.basicConfig(level=lvl, format=DEFAULT_FMT, datefmt=DEFAULT_DATEFMT)

    for name in ("uvicorn", "uvicorn.access", "uvicorn.error"):
        lg = logging.getLogger(name)
        lg.setLevel(lvl)
        _ensure_formatter(lg, DEFAULT_FMT, DEFAULT_DATEFMT)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
