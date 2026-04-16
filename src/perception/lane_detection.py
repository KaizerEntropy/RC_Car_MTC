"""Classical lane-estimation utilities for the RC-car track."""

import cv2
import numpy as np

from src.config import CFG


def estimate_lane(frame: np.ndarray):
    """
    Returns (lane_center_x, confidence).
    Uses bottom half of frame. Separates left/right lane candidates,
    fits dominant boundaries, then estimates lane centre.

    In plain language:
      This tries to find the left and right track edges from simple image lines,
      then guesses where the middle of the lane is.
    """
    h, w = frame.shape[:2]
    roi = frame[h // 2:, :]

    # Convert to a simpler grayscale image before edge detection.
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blur, int(CFG["lane_canny_lo"]), int(CFG["lane_canny_hi"]))
    # Slight dilation helps merge broken edge fragments into longer lines.
    kernel_size = int(CFG["lane_dilate_kernel"])
    edges = cv2.dilate(edges, np.ones((kernel_size, kernel_size), dtype=np.uint8), iterations=1)

    lines = cv2.HoughLinesP(
        edges,
        1,
        np.pi / 180,
        int(CFG["lane_hough_threshold"]),
        minLineLength=int(CFG["lane_min_line_length"]),
        maxLineGap=int(CFG["lane_max_line_gap"]),
    )

    if lines is None:
        return w / 2, 0.0

    left_pts = []
    right_pts = []
    min_slope = CFG["lane_min_slope"]
    max_slope = CFG["lane_max_slope"]
    for line in lines:
        x1, y1, x2, y2 = line[0]
        dx = x2 - x1
        dy = y2 - y1
        if dx == 0:
            slope = np.inf
        else:
            slope = dy / dx

        abs_slope = abs(slope)
        if not (min_slope <= abs_slope <= max_slope):
            continue

        length = float(np.hypot(dx, dy))
        if length < float(CFG["lane_min_segment_length"]):
            continue

        mid_x = (x1 + x2) / 2.0
        if slope < 0 and mid_x < w * float(CFG["lane_left_region_max_frac"]):
            left_pts.extend([(x1, y1), (x2, y2)])
        elif slope > 0 and mid_x > w * float(CFG["lane_right_region_min_frac"]):
            right_pts.extend([(x1, y1), (x2, y2)])

    def fit_boundary(points):
        # A boundary fit only makes sense when we have at least a few points.
        if len(points) < 4:
            return None

        pts = np.array(points, dtype=np.float32)
        ys = pts[:, 1]
        xs = pts[:, 0]

        # Fit x as a function of y so vertical lane lines remain stable.
        a, b = np.polyfit(ys, xs, 1)
        y_bot = roi.shape[0] - 1
        y_top = int(roi.shape[0] * CFG["lane_horizon_frac"])
        x_bot = a * y_bot + b
        x_top = a * y_top + b

        return {
            "x_bot": float(x_bot),
            "x_top": float(x_top),
            "count": len(points) // 2,
        }

    left_fit = fit_boundary(left_pts)
    right_fit = fit_boundary(right_pts)

    if left_fit and right_fit:
        lane_center = (left_fit["x_bot"] + right_fit["x_bot"]) / 2.0
        support = left_fit["count"] + right_fit["count"]
        width = right_fit["x_bot"] - left_fit["x_bot"]
        width_ok = (
            float(CFG["lane_width_min_frac"]) * w
            < width
            < float(CFG["lane_width_max_frac"]) * w
        )
        confidence = min(support / float(CFG["lane_support_target"]), 1.0)
        if not width_ok:
            confidence *= float(CFG["lane_bad_width_confidence_scale"])
    elif left_fit:
        lane_center = left_fit["x_bot"] + CFG["nominal_lane_width_px"] / 2.0
        confidence = (
            min(left_fit["count"] / float(CFG["lane_single_side_support_target"]), 1.0)
            * float(CFG["lane_single_side_confidence_scale"])
        )
    elif right_fit:
        lane_center = right_fit["x_bot"] - CFG["nominal_lane_width_px"] / 2.0
        confidence = (
            min(right_fit["count"] / float(CFG["lane_single_side_support_target"]), 1.0)
            * float(CFG["lane_single_side_confidence_scale"])
        )
    else:
        return w / 2, 0.0

    lane_center = float(np.clip(lane_center, 0.0, w - 1.0))
    return lane_center, float(confidence)
