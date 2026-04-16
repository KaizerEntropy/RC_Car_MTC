"""Short rolling memory used by the optional online-RL path."""

from collections import deque

from src.config import CFG


# The deque automatically discards old items once it reaches its fixed size.
memory = deque(maxlen=CFG["memory_maxlen"])
