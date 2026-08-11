import logging
import sys
from pathlib import Path

try:
    from config import LOG_LEVEL, LOG_FILE as LOG_FILE_CFG
    _level = getattr(logging, LOG_LEVEL.upper(), logging.INFO)
    _log_path = Path(__file__).resolve().parent.parent / LOG_FILE_CFG
except Exception:
    _level = logging.INFO
    _log_path = Path(__file__).resolve().parent.parent / "logs" / "arbitraje.log"

LOG_DIR = _log_path.parent


def setup_logger(name: str = "ArbitrajeIntegral", level: int = _level) -> logging.Logger:
    logger = logging.getLogger(name)

    if logger.handlers:
        return logger

    logger.setLevel(level)

    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)

    logger.addHandler(console_handler)

    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(_log_path, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except Exception:
        pass

    return logger


def get_logger(name: str = None) -> logging.Logger:
    return logging.getLogger(name or "ArbitrajeIntegral")
