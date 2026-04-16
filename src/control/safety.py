"""Safety overrides that can overrule the raw model output."""

from src.config import CFG
from src.constants import TrafficSignal


_red_hold_counter = 0


def safe_control(
    steering: float,
    speed: float,
    lane_conf: float,
    collision: bool,
    signal: TrafficSignal,
) -> tuple:
    """Turn a raw model output into a safer final command for the RC car.

    This is the last gate before commands reach the wheels, so it can force a
    stop even when the model wants to keep driving.
    """
    global _red_hold_counter

    # Traffic signal overrides
    if signal in (TrafficSignal.RED, TrafficSignal.STOP):
        _red_hold_counter = CFG["red_stop_frames"]
        return 0.0, 0.0

    if _red_hold_counter > 0:
        _red_hold_counter -= 1
        return 0.0, 0.0   # hold stop even after signal clears

    if signal == TrafficSignal.YELLOW:
        speed = min(speed, CFG["max_speed"] * CFG["yellow_speed_factor"])

    # Collision / lane-loss hard stop
    if collision or lane_conf < CFG["lane_conf_stop_thresh"]:
        return 0.0, 0.0

    # Speed cap + cornering slowdown
    speed = min(speed, CFG["max_speed"])
    speed *= (1.0 - 0.4 * abs(steering))

    return float(steering), float(speed)
