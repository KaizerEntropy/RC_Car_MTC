"""Simple file logging helpers used during runs."""

import os
from datetime import datetime

from src.config import LOG_DIR


def log_run_message(message: str, log_name: str = "runtime.log"):
    """Append a timestamped line to the runtime log file."""
    os.makedirs(os.path.join(LOG_DIR, "runs"), exist_ok=True)
    path = os.path.join(LOG_DIR, "runs", log_name)
    stamp = datetime.now().isoformat(timespec="seconds")
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(f"[{stamp}] {message}\n")
