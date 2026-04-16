"""Very lightweight obstacle / blockage heuristic based on optical flow."""

import cv2
import numpy as np

from src.config import CFG


_prev_gray = None


def detect_collision_heuristic(frame: np.ndarray, ctrl_speed: float) -> bool:
    """
    Low optical-flow while moving -> obstacle blocking camera.
    Gated on ctrl_speed > 0.1 to avoid false positives when stationary.

    In plain language:
      If the image barely changes even though the car thinks it is moving,
      we treat that as a rough sign that something may be blocking the car.
    """
    global _prev_gray
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    flow_size = int(CFG["collision_flow_size"])
    gray = cv2.resize(gray, (flow_size, flow_size))

    collision = False
    if _prev_gray is not None and ctrl_speed > float(CFG["collision_speed_gate"]):
        flow = cv2.calcOpticalFlowFarneback(
            _prev_gray, gray, None,
            float(CFG["collision_flow_scale"]),
            int(CFG["collision_flow_levels"]),
            int(CFG["collision_flow_winsize"]),
            int(CFG["collision_flow_iters"]),
            int(CFG["collision_flow_poly_n"]),
            float(CFG["collision_flow_poly_sigma"]),
            int(CFG["collision_flow_flags"]),
        )
        mag = np.sqrt(flow[..., 0] ** 2 + flow[..., 1] ** 2)
        if mag.mean() < float(CFG["collision_flow_mean_thresh"]):
            collision = True

    _prev_gray = gray
    return collision
