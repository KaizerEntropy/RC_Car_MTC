"""Optional traffic-light and stop-sign detection for richer RC tracks."""

import cv2
import numpy as np

from src.config import CFG
from src.constants import TrafficSignal


def detect_traffic_signal(frame: np.ndarray) -> TrafficSignal:
    """
    Detect traffic lights and stop signs using colour segmentation.

    Traffic lights are in the TOP portion of the frame (above the road).
    Stop signs are searched in the full frame using shape + colour.

    Returns the highest-priority signal detected:
      RED / STOP > YELLOW > GREEN > UNKNOWN

    In plain language:
      This looks for colored blobs that look like traffic lights, plus a rough
      red-octagon check for stop signs.
    """
    h, _ = frame.shape[:2]
    top = int(h * CFG["signal_roi_top_frac"])
    bot = int(h * CFG["signal_roi_bot_frac"])
    roi = frame[top:bot, :]

    # HSV is easier than raw BGR for color-based thresholding.
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)

    def blob_area(lo, hi):
        mask = cv2.inRange(hsv, np.array(lo), np.array(hi))
        # Morphological cleanup - remove noise, join fragments
        open_kernel = int(CFG["signal_open_kernel"])
        mask = cv2.morphologyEx(
            mask,
            cv2.MORPH_OPEN,
            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (open_kernel, open_kernel)),
        )
        return mask, int(mask.sum() / 255)

    # Red (wraps around hue 0)
    mask_r1, area_r1 = blob_area(CFG["red_hsv_lo1"], CFG["red_hsv_hi1"])
    mask_r2, area_r2 = blob_area(CFG["red_hsv_lo2"], CFG["red_hsv_hi2"])
    red_area = area_r1 + area_r2
    red_mask = cv2.bitwise_or(mask_r1, mask_r2)

    # Yellow
    yellow_mask, yellow_area = blob_area(CFG["yellow_hsv_lo"], CFG["yellow_hsv_hi"])

    # Green
    green_mask, green_area = blob_area(CFG["green_hsv_lo"], CFG["green_hsv_hi"])

    thresh = CFG["signal_min_px"]

    # Validate with circularity (traffic lights are round blobs)
    def is_circular_blob(mask, min_area=thresh):
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < min_area:
                continue
            peri = cv2.arcLength(cnt, True)
            if peri == 0:
                continue
            circularity = 4 * np.pi * area / (peri ** 2)
            if circularity > float(CFG["signal_circularity_min"]):   # roughly circular
                return True
        return False

    has_red = red_area > thresh and is_circular_blob(red_mask)
    has_yellow = yellow_area > thresh and is_circular_blob(yellow_mask)
    has_green = green_area > thresh and is_circular_blob(green_mask)

    # Stop-sign detection is optional because many RC tracks do not use it.
    has_stop = False
    if CFG["enable_stop_sign_detection"]:
        full_hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        r1 = cv2.inRange(full_hsv, np.array(CFG["red_hsv_lo1"]), np.array(CFG["red_hsv_hi1"]))
        r2 = cv2.inRange(full_hsv, np.array(CFG["red_hsv_lo2"]), np.array(CFG["red_hsv_hi2"]))
        stop_mask = cv2.bitwise_or(r1, r2)
        stop_mask = cv2.morphologyEx(
            stop_mask,
            cv2.MORPH_OPEN,
            cv2.getStructuringElement(
                cv2.MORPH_ELLIPSE,
                (int(CFG["stop_open_kernel"]), int(CFG["stop_open_kernel"])),
            ),
        )
        cnts, _ = cv2.findContours(stop_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for cnt in cnts:
            area = cv2.contourArea(cnt)
            if area < float(CFG["stop_min_area"]):
                continue
            peri = cv2.arcLength(cnt, True)
            approx = cv2.approxPolyDP(cnt, float(CFG["stop_poly_epsilon"]) * peri, True)
            if int(CFG["stop_min_vertices"]) <= len(approx) <= int(CFG["stop_max_vertices"]):
                has_stop = True
                break

    # Priority: STOP/RED > YELLOW > GREEN
    if has_stop:
        return TrafficSignal.STOP
    if has_red:
        return TrafficSignal.RED
    if has_yellow:
        return TrafficSignal.YELLOW
    if has_green:
        return TrafficSignal.GREEN
    return TrafficSignal.UNKNOWN
