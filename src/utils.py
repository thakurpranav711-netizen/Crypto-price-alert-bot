"""
Utility helpers: logging setup, timestamp formatting.
"""

import logging
import os
from datetime import datetime, timezone


def setup_logger(name: str = "crypto_bot", level: str = "INFO") -> logging.Logger:
    """
    Creates and returns a logger that writes to both console and logs/bot.log.
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    # Prevent duplicate handlers if called multiple times
    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # ── Console handler ──
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # ── File handler ──
    log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
    os.makedirs(log_dir, exist_ok=True)
    file_handler = logging.FileHandler(
        os.path.join(log_dir, "bot.log"), encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger


def now_str() -> str:
    """Returns the current UTC time as a human-readable string."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def format_currency(value: float, symbol: str = "$") -> str:
    """Pretty-print a price value like $68,432.15"""
    if value >= 1:
        return f"{symbol}{value:,.2f}"
    # For very small prices (meme coins) show more decimals
    return f"{symbol}{value:,.6f}"