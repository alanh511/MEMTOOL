from __future__ import annotations

import logging
import os
from pathlib import Path


def get_logger(log_path: Path) -> logging.Logger:
    resolved_log_path = log_path.expanduser().resolve(strict=False)
    logger = logging.getLogger("memtool")
    level_name = os.environ.get("MEMTOOL_LOG_LEVEL", "INFO").upper()
    logger.setLevel(getattr(logging, level_name, logging.INFO))
    logger.propagate = False
    resolved_log_path.parent.mkdir(parents=True, exist_ok=True)

    active_handler: logging.FileHandler | None = None
    for handler in list(logger.handlers):
        if isinstance(handler, logging.FileHandler):
            handler_path = Path(handler.baseFilename).resolve(strict=False)
            if handler_path == resolved_log_path and active_handler is None:
                active_handler = handler
                continue
        logger.removeHandler(handler)
        handler.close()

    if active_handler is None:
        new_handler = logging.FileHandler(resolved_log_path, encoding="utf-8")
        formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
        new_handler.setFormatter(formatter)
        logger.addHandler(new_handler)

    return logger
