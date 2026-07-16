import logging
import os
from logging.handlers import RotatingFileHandler
from utils.constants import LOG_DIR, LOG_FILE

def setup_logger() -> logging.Logger:
    """
    Set up the application logger to write to both stdout and a rotating log file.
    """
    # Create logs directory if it doesn't exist
    if not os.path.exists(LOG_DIR):
        os.makedirs(LOG_DIR, exist_ok=True)

    logger = logging.getLogger("NetWatch")
    logger.setLevel(logging.DEBUG)

    # Prevent adding handlers multiple times if logger is re-initialized
    if logger.handlers:
        return logger

    # Log Formatter
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] (%(threadName)s) %(name)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # Console Handler (Stdout)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File Handler (Rotating, Max 5MB per file, keep 3 backup copies)
    try:
        file_handler = RotatingFileHandler(
            LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except Exception as e:
        console_handler.handle(
            logging.LogRecord(
                "NetWatch",
                logging.ERROR,
                __file__,
                0,
                f"Failed to initialize rotating file logger: {e}",
                None,
                None
            )
        )

    logger.info("Logging initialized. Writing logs to: %s", LOG_FILE)
    return logger
