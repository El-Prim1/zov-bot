import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


def setup_logger():
    project_root = Path(__file__).resolve().parents[1]
    log_file = project_root / "zovbot.log"

    handlers = [
        logging.StreamHandler(),
        RotatingFileHandler(
            log_file,
            maxBytes=5 * 1024 * 1024,
            backupCount=3,
            encoding="utf-8",
        ),
    ]

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=handlers,
    )
    return logging.getLogger("zazyvala")
