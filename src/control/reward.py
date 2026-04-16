"""Reward logic used by the optional live-learning path."""

from src.config import CFG
from src.constants import TrafficSignal


def compute_reward(
    lane_center: float,
    lane_conf: float,
    steering: float,
    speed: float,
    collision: bool,
    signal: TrafficSignal,
    frame_width: int = 320,
    prev_steering: float = 0.0,
) -> float:
    """Score the last action so experimental RL has a learning signal.

    Higher reward means the car was centered better, drove smoothly, and
    avoided dangerous behavior such as collisions or running a red signal.
    """
    img_center = frame_width / 2
    error = (lane_center - img_center) / img_center  # normalised [-1,1]

    reward = 0.0
    reward += CFG["w_lane_center"] * (1.0 - abs(error))
    reward += CFG["w_speed"] * min(speed, CFG["max_speed"])
    reward += CFG["w_lane_conf"] * lane_conf
    reward -= CFG["w_steer_smooth"] * abs(steering - prev_steering)

    if lane_conf < 0.2:
        reward -= CFG["penalty_lane_lost"]

    if collision:
        reward -= CFG["penalty_collision"]

    # Running a red light / stop sign is a massive penalty
    if signal in (TrafficSignal.RED, TrafficSignal.STOP) and speed > 0.05:
        reward -= CFG["penalty_red_light"]

    return float(reward)
