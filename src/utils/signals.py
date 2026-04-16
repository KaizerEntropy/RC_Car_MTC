"""Helpers for clean shutdown when the user presses Ctrl+C or the OS stops us."""

import signal


def install_signal_handlers(stop_fn):
    """Register the same stop callback for common termination signals."""
    signal.signal(signal.SIGINT, lambda s, f: stop_fn("SIGINT"))
    signal.signal(signal.SIGTERM, lambda s, f: stop_fn("SIGTERM"))
