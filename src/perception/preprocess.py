"""Image preparation for both inference and data collection."""

import cv2
import numpy as np
import torch

from src.config import CFG, device


def preprocess(frame: np.ndarray) -> torch.Tensor:
    """
    Crop bottom road region -> resize -> CLAHE -> normalise -> tensor.
    Top half (sky/ceiling) is discarded to keep irrelevant pixels out.

    In plain language:
      We keep the road, shrink it to a small model-friendly size, improve
      contrast a bit, then turn it into the numeric tensor that PyTorch needs.
    """
    h, _ = frame.shape[:2]
    # The lower half usually contains the track, while the top half often
    # contains irrelevant ceiling, walls, or background clutter.
    road = frame[h // 2:, :]
    road = cv2.resize(road, (CFG["img_size"], CFG["img_size"]))

    # CLAHE gives the network a more contrast-balanced view under uneven light.
    lab = cv2.cvtColor(road, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    l = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(4, 4)).apply(l)
    road = cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)

    tensor = torch.from_numpy(
        road.astype(np.float32) / 255.0
    ).permute(2, 0, 1).unsqueeze(0).to(device)

    return tensor
