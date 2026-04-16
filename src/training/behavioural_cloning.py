"""Behavioural-cloning data collection and offline training utilities."""

import os

import cv2
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim

from src.config import BC_DATA_PATH, CFG, CHECKPOINT, device
from src.perception.preprocess import preprocess


def collect_bc_data(cap, motor):
    """
    Manual drive mode. WASD to steer, Q to quit.
    Frames + actions saved as BC training data.

    In plain language:
      A human drives the RC car, and the project records what the camera saw
      together with what the human did.
    """
    print("[BC] Collecting. WASD to drive, Q to quit.")
    bc_data = []
    steering = 0.0
    speed = float(CFG["collect_start_speed"])

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # The keyboard becomes a very simple "human driver" for labeling data.
        key = cv2.waitKey(1) & 0xFF
        if key == ord("a"):
            steering = max(steering - float(CFG["collect_steer_step"]), -1.0)
        elif key == ord("d"):
            steering = min(steering + float(CFG["collect_steer_step"]), 1.0)
        elif key == ord("w"):
            speed = min(speed + float(CFG["collect_speed_step"]), 1.0)
        elif key == ord("s"):
            speed = max(speed - float(CFG["collect_speed_step"]), 0.0)
        elif key == ord("q"):
            break
        else:
            steering *= float(CFG["collect_autocenter_decay"])   # auto-centre

        # We save the same kind of processed state the model will later see.
        tensor = preprocess(frame)
        bc_data.append({"state": tensor.cpu(), "steering": steering, "speed": speed})
        motor.set_controls(steering, speed)

        cv2.putText(
            frame,
            f"BC | Steer:{steering:.2f} Spd:{speed:.2f}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 255),
            2,
        )
        cv2.imshow("DriverAgent - BC Collection", frame)

    os.makedirs(os.path.dirname(BC_DATA_PATH), exist_ok=True)
    torch.save(bc_data, BC_DATA_PATH)
    print(f"[BC] Saved {len(bc_data)} samples to {BC_DATA_PATH}")
    motor.stop()


def train_bc(model):
    """Train the network offline so it imitates the human driver.

    This is the recommended learning path for the RC car:
      1. collect data
      2. train offline
      3. run the trained model
    """
    if not os.path.exists(BC_DATA_PATH):
        print(f"[BC] No {BC_DATA_PATH} found. Run --collect first.")
        return

    # The saved file is a list of dictionaries produced by collect mode.
    data = torch.load(BC_DATA_PATH)
    print(f"[BC] Training on {len(data)} samples ...")

    bc_opt = optim.Adam(model.parameters(), lr=float(CFG["bc_lr"]))
    mse = nn.MSELoss()
    batch_size = int(CFG["batch_size"])

    for epoch in range(int(CFG["bc_epochs"])):
        np.random.shuffle(data)
        total_loss = 0.0
        # The loop trains in small batches because the dataset can be larger
        # than the memory budget of a Raspberry Pi-like environment.
        for i in range(0, len(data) - batch_size, batch_size):
            batch = data[i:i + batch_size]
            states = torch.cat([b["state"] for b in batch]).to(device)
            t_steer = torch.tensor([b["steering"] for b in batch], dtype=torch.float32).to(device)
            t_speed = torch.tensor([b["speed"] for b in batch], dtype=torch.float32).to(device)

            p_steer, p_speed, _, _ = model(states)
            loss = mse(p_steer, t_steer) + mse(p_speed, t_speed)

            bc_opt.zero_grad()
            loss.backward()
            bc_opt.step()
            total_loss += loss.item()

        print(f"  Epoch {epoch + 1:02d} | loss {total_loss:.4f}")

    os.makedirs(os.path.dirname(CHECKPOINT), exist_ok=True)
    torch.save(model.state_dict(), CHECKPOINT)
    print(f"[BC] Saved model to {CHECKPOINT}")
