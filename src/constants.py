"""Shared enums and symbolic values used across multiple modules."""

from enum import IntEnum


class TrafficSignal(IntEnum):
    """Simple integer labels for signal states used by perception and safety code."""
    UNKNOWN = 0
    GREEN   = 1   # proceed normally
    YELLOW  = 2   # slow down, prepare to stop
    RED     = 3   # full stop
    STOP    = 4   # stop sign detected
