# ================================================================
#  detection_engine/utils/logger.py
#  Structured console + file logging with colour support
# ================================================================
import logging
import os
import sys
from datetime import datetime

try:
    import colorlog
    HAS_COLOR = True
except ImportError:
    HAS_COLOR = False


def setup_logger(name: str, log_file: str | None = None,
                 level: int = logging.DEBUG) -> logging.Logger:
    """
    Create a logger with:
     - Coloured console output (if colorlog is installed)
     - Optional file output with timestamps
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)

    if logger.handlers:         # avoid adding duplicate handlers on re-import
        return logger

    # ── Console handler ───────────────────────────────────────
    if HAS_COLOR:
        fmt = colorlog.ColoredFormatter(
            "%(log_color)s%(asctime)s [%(levelname)s] %(name)s%(reset)s  %(message)s",
            datefmt="%H:%M:%S",
            log_colors={
                "DEBUG":    "cyan",
                "INFO":     "green",
                "WARNING":  "yellow",
                "ERROR":    "red",
                "CRITICAL": "bold_red",
            }
        )
    else:
        fmt = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s  %(message)s",
            datefmt="%H:%M:%S"
        )

    ch = logging.StreamHandler(sys.stdout)
    ch.setFormatter(fmt)
    logger.addHandler(ch)

    # ── File handler ──────────────────────────────────────────
    if log_file:
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        fh = logging.FileHandler(log_file, encoding="utf-8")
        fh.setFormatter(logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s  %(message)s"
        ))
        logger.addHandler(fh)

    return logger
