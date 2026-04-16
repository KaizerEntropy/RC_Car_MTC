"""Main runtime loop for collecting data, calibrating hardware, and driving.

This file is the orchestration layer of the project. It does not define the
model itself or the image-processing algorithms. Instead, it wires those pieces
together into the actual workflows a user can run from the command line.
"""

import os
import sys
import time
from collections import Counter, deque

try:
    # OpenCV is optional at import time for the same reason as torch: tests and
    # help output should still work even if the vision stack is not installed.
    import cv2
except ModuleNotFoundError:
    cv2 = None
import numpy as np

try:
    # Torch is optional at import time so tests can still import this module
    # even on machines that do not yet have the ML dependency installed.
    import torch
except ModuleNotFoundError:
    torch = None

from src.config import CFG, DATA_DIR, LATEST_MODEL, VEHICLE_CFG, save_vehicle_config
from src.constants import TrafficSignal
from src.control.controller import apply_controls
from src.control.reward import compute_reward
from src.control.safety import safe_control
from src.hardware.arduino_serial import ArduinoSerial
from src.hardware.camera import open_camera
from src.hardware.motor_controller import MotorController
from src.perception.collision import detect_collision_heuristic
from src.perception.lane_detection import estimate_lane
from src.perception.preprocess import preprocess
from src.perception.traffic_signal import detect_traffic_signal
from src.training.behavioural_cloning import collect_bc_data, train_bc
from src.training.online_rl import begin_rl_session, maybe_train, sample_actions
from src.training.replay_buffer import memory
from src.utils.logging import log_run_message
from src.utils.runtime_options import resolve_runtime_profile
from src.utils.signals import install_signal_handlers


_safe_stop_triggered = False
_frame_count = 0


def safe_stop(motor, arduino, reason: str = ""):
    """Stop the RC car immediately and log why the stop happened."""
    global _safe_stop_triggered
    _safe_stop_triggered = True
    motor.stop()
    arduino.close()
    print(f"\n[SAFE-STOP] {reason}")
    log_run_message(f"[SAFE-STOP] {reason}")


def _build_signal_state(enable_traffic_signals: bool):
    """Create the signal smoothing buffer used by the traffic-light subsystem."""
    signal_window = int(CFG["traffic_signal_vote_window"])
    if not enable_traffic_signals:
        signal_window = 1
    return deque([TrafficSignal.UNKNOWN] * signal_window, maxlen=signal_window)


def run(cap, model, optimizer, motor, arduino, runtime_options):
    """
    Autonomous run loop.

    Safe profile:
      Uses the trained model, safety rules, and no live RL updates.

    Experimental profile:
      Can optionally enable online RL during the run.
    """
    global _frame_count

    enable_online_rl = runtime_options["enable_online_rl"]
    enable_traffic_signals = runtime_options["enable_traffic_signals"]
    enable_collision_heuristic = runtime_options["enable_collision_heuristic"]
    dry_run = runtime_options["dry_run"]

    if torch is None:
        raise RuntimeError("Torch is required for run mode.")
    if cv2 is None:
        raise RuntimeError("OpenCV is required for run mode.")

    print("=" * 60)
    print("  DriverAgent - Autonomous Run")
    print(f"  Profile        : {runtime_options['runtime_profile']}")
    print(f"  Hardware mode  : {runtime_options['hardware_mode']}")
    print(f"  Traffic signals: {'ON' if enable_traffic_signals else 'OFF'}")
    print(f"  Online RL      : {'ON (experimental)' if enable_online_rl else 'OFF'}")
    print(f"  Dry run        : {'ON' if dry_run else 'OFF'}")
    print("  Press Q in the window to quit cleanly")
    print("=" * 60)

    log_run_message(f"Runtime options: {runtime_options}")

    model.eval()
    if enable_online_rl:
        # Save a rollback point before any live learning begins.
        begin_rl_session(model)
    prev_steering = 0.0
    frame_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    signal_history = _build_signal_state(enable_traffic_signals)

    while not _safe_stop_triggered:
        t0 = time.time()

        # Read the newest camera frame from the Pi camera or test video.
        ret, frame = cap.read()
        if not ret:
            safe_stop(motor, arduino, "Camera feed lost")
            break

        # Run the neural network to get raw driving suggestions.
        try:
            input_tensor = preprocess(frame)
            with torch.no_grad():
                steer_mean, speed_mean, obs_logit, state_value = model(input_tensor)
            steer_mean = steer_mean.item()
            speed_mean = speed_mean.item()
            obs_prob = torch.sigmoid(obs_logit).item()
            state_value = state_value.item()
        except Exception as e:
            safe_stop(motor, arduino, f"Model crash: {e}")
            break

        # In experimental RL mode we sample actions from a policy distribution
        # instead of always taking the mean action deterministically.
        if enable_online_rl:
            steering, speed, old_log_prob = sample_actions(model, steer_mean, speed_mean)
        else:
            steering, speed = steer_mean, speed_mean
            old_log_prob = 0.0

        # Classical CV lane estimation runs alongside the network.
        lane_center, lane_conf = estimate_lane(frame)

        # Obstacle checking is optional because some tracks work better without it.
        collision = False
        if enable_collision_heuristic:
            collision = detect_collision_heuristic(frame, ctrl_speed=speed)
        if obs_prob > float(CFG["obstacle_prob_stop_thresh"]):
            collision = True

        # Traffic-light logic can be disabled entirely for simpler RC tracks.
        signal = TrafficSignal.UNKNOWN
        if enable_traffic_signals:
            raw_signal = detect_traffic_signal(frame)
            signal_history.append(raw_signal)
            signal = Counter(signal_history).most_common(1)[0][0]

        # Safety rules turn the raw model output into a safer final command.
        ctrl_steer, ctrl_speed = safe_control(steering, speed, lane_conf, collision, signal)
        safety_intervened = (
            abs(ctrl_steer - steering) > 1e-6
            or abs(ctrl_speed - speed) > 1e-6
        )

        # Send the final command to the Arduino bridge.
        # In dry-run mode the motor wrapper simply swallows the command.
        apply_controls(motor, ctrl_steer, ctrl_speed)

        # Store the frame outcome so experimental RL can learn from recent history.
        reward = compute_reward(
            lane_center,
            lane_conf,
            ctrl_steer,
            ctrl_speed,
            collision,
            signal,
            frame_width=frame_w,
            prev_steering=prev_steering,
        )

        memory.append(
            {
                "state": input_tensor,
                "steering": ctrl_steer,
                "speed": ctrl_speed,
                "reward": reward,
                "collision": collision,
                "policy_steer": steering,
                "policy_speed": speed,
                "old_log_prob": old_log_prob,
                "value": state_value,
                "rl_valid": not safety_intervened,
                "terminal": False,
            }
        )

        prev_steering = ctrl_steer
        _frame_count += 1

        # Only the experimental profile should update the model live.
        loss_val = None
        if enable_online_rl and _frame_count % CFG["train_every_n"] == 0:
            model.train()
            loss_val = maybe_train(model, optimizer)
            model.eval()

        # Draw a simple dashboard on top of the live camera feed.
        elapsed_ms = (time.time() - t0) * 1000
        hud_col = (0, 255, 0) if not collision else (0, 0, 255)

        signal_colors = {
            TrafficSignal.GREEN: (0, 220, 0),
            TrafficSignal.YELLOW: (0, 200, 200),
            TrafficSignal.RED: (0, 0, 220),
            TrafficSignal.STOP: (0, 0, 180),
            TrafficSignal.UNKNOWN: (160, 160, 160),
        }
        sig_col = signal_colors[signal]
        sig_name = signal.name

        hud_lines = [
            f"Steer  : {ctrl_steer:+.3f}",
            f"Speed  : {ctrl_speed:.3f}",
            f"Lane   : {lane_conf:.2f}",
            f"ObsP   : {obs_prob:.2f}",
            f"Signal : {sig_name}",
            f"Reward : {reward:+.2f}",
            f"Infer  : {elapsed_ms:.1f} ms",
        ]
        if loss_val is not None:
            hud_lines.append(f"Loss   : {loss_val:.4f}")
        if collision:
            hud_lines.append("!! COLLISION !!")
        if signal in (TrafficSignal.RED, TrafficSignal.STOP):
            hud_lines.append(f"STOPPED - {sig_name}")

        for i, txt in enumerate(hud_lines):
            col = sig_col if "Signal" in txt else hud_col
            cv2.putText(frame, txt, (10, 28 + i * 24), cv2.FONT_HERSHEY_SIMPLEX, 0.62, col, 2)

        cv2.imshow("DriverAgent - Autonomous", frame)

        status_line = (
            f"[{_frame_count:05d}] "
            f"steer={ctrl_steer:+.3f}  spd={ctrl_speed:.3f}  "
            f"conf={lane_conf:.2f}  sig={sig_name:<7}  "
            f"rwrd={reward:+.2f}  "
            f"{'COLLISION ' if collision else ''}"
            f"t={elapsed_ms:.0f}ms"
        )
        print(status_line)
        log_run_message(status_line)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            safe_stop(motor, arduino, "User quit")
            break

    # Save the latest weights so the last autonomous session is not lost.
    motor.stop()
    arduino.close()
    cap.release()
    cv2.destroyAllWindows()
    os.makedirs(os.path.dirname(LATEST_MODEL), exist_ok=True)
    torch.save(model.state_dict(), LATEST_MODEL)
    print(f"[INFO] Model saved to {LATEST_MODEL}")
    log_run_message(f"[INFO] Model saved to {LATEST_MODEL}")


def calibrate(motor, arduino, allow_camera_preview: bool = False, source: str = "0"):
    """Interactive hardware calibration mode for RC-car setup.

    The goal of this mode is to let a human safely tune steering trim, steering
    limits, and speed scaling before trusting autonomous driving.
    """
    if cv2 is None:
        raise RuntimeError("OpenCV is required for calibration mode.")

    preview_cap = None
    if allow_camera_preview:
        preview_cap = open_camera(source)
        if not preview_cap.isOpened():
            preview_cap = None

    steering = 0.0
    speed = 0.0

    print("=" * 60)
    print("  DriverAgent - Calibration Mode")
    print("  J/L steer left/right | I/K speed up/down")
    print("  A/D trim -/+         | Z/X steering limit -/+")
    print("  N/M speed scale -/+  | C centre | SPACE stop")
    print("  P save YAML          | Q quit")
    print("=" * 60)

    while True:
        if preview_cap is not None:
            ret, frame = preview_cap.read()
            if not ret:
                frame = None
        else:
            frame = None

        if frame is None:
            # Use a simple dark canvas when we are calibrating without a live preview.
            frame = np.zeros((360, 960, 3), dtype=np.uint8)

        hud_lines = [
            "Calibration mode",
            f"Steering cmd : {steering:+.2f}",
            f"Speed cmd    : {speed:.2f}",
            f"Trim         : {VEHICLE_CFG['steering_trim']:+.2f}",
            f"Steer limit  : {VEHICLE_CFG['steering_limit']:.2f}",
            f"Speed scale  : {VEHICLE_CFG['speed_limit_scale']:.2f}",
            "Keys: J/L steer, I/K speed, A/D trim, Z/X limit, N/M scale, P save, Q quit",
        ]

        for i, txt in enumerate(hud_lines):
            cv2.putText(frame, txt, (10, 28 + i * 26), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (0, 255, 255), 2)

        cv2.imshow("DriverAgent - Calibration", frame)
        motor.set_controls(steering, speed)

        key = cv2.waitKey(1) & 0xFF
        if key == ord("j"):
            steering = max(steering - float(CFG["calibration_steer_step"]), -1.0)
        elif key == ord("l"):
            steering = min(steering + float(CFG["calibration_steer_step"]), 1.0)
        elif key == ord("i"):
            speed = min(speed + float(CFG["calibration_speed_step"]), 1.0)
        elif key == ord("k"):
            speed = max(speed - float(CFG["calibration_speed_step"]), 0.0)
        elif key == ord("a"):
            VEHICLE_CFG["steering_trim"] = round(
                float(VEHICLE_CFG["steering_trim"]) - float(CFG["calibration_trim_step"]),
                4,
            )
        elif key == ord("d"):
            VEHICLE_CFG["steering_trim"] = round(
                float(VEHICLE_CFG["steering_trim"]) + float(CFG["calibration_trim_step"]),
                4,
            )
        elif key == ord("z"):
            VEHICLE_CFG["steering_limit"] = round(
                max(0.2, float(VEHICLE_CFG["steering_limit"]) - float(CFG["calibration_limit_step"])),
                4,
            )
        elif key == ord("x"):
            VEHICLE_CFG["steering_limit"] = round(
                min(1.5, float(VEHICLE_CFG["steering_limit"]) + float(CFG["calibration_limit_step"])),
                4,
            )
        elif key == ord("n"):
            VEHICLE_CFG["speed_limit_scale"] = round(
                max(0.1, float(VEHICLE_CFG["speed_limit_scale"]) - float(CFG["calibration_speed_scale_step"])),
                4,
            )
        elif key == ord("m"):
            VEHICLE_CFG["speed_limit_scale"] = round(
                min(1.5, float(VEHICLE_CFG["speed_limit_scale"]) + float(CFG["calibration_speed_scale_step"])),
                4,
            )
        elif key == ord("c"):
            steering = 0.0
        elif key == ord(" "):
            steering = 0.0
            speed = 0.0
        elif key == ord("p"):
            path = save_vehicle_config()
            print(f"[CALIBRATION] Saved updated settings to {path}")
            log_run_message(f"[CALIBRATION] Saved updated settings to {path}")
        elif key == ord("q"):
            break

    motor.stop()
    arduino.close()
    if preview_cap is not None:
        preview_cap.release()
    cv2.destroyAllWindows()


def start(args, model, optimizer):
    """Start whichever top-level mode the user asked for."""
    os.makedirs(os.path.join(DATA_DIR, "samples"), exist_ok=True)

    # Offline BC training does not need a live camera or Arduino connection.
    if args.mode == "train_bc":
        train_bc(model)
        return

    runtime_options = resolve_runtime_profile(args)

    # Strict mode is the correct choice for a real RC-car session.
    allow_sim_fallback = runtime_options["hardware_mode"] == "sim_ok"
    try:
        arduino = ArduinoSerial(
            CFG["serial_port"],
            CFG["serial_baud"],
            CFG["serial_timeout"],
            allow_sim_fallback=allow_sim_fallback,
        )
    except RuntimeError as exc:
        print(f"[ERROR] {exc}")
        sys.exit(1)

    motor = MotorController(arduino, dry_run=runtime_options["dry_run"])
    install_signal_handlers(lambda reason: safe_stop(motor, arduino, reason))

    if args.mode == "calibrate":
        calibrate(
            motor,
            arduino,
            allow_camera_preview=bool(CFG["camera_preview_in_calibration"] or args.camera_preview),
            source=args.source,
        )
        return

    if cv2 is None:
        print("[ERROR] OpenCV is required for collect and run modes.")
        sys.exit(1)

    cap = open_camera(args.source)
    if not cap.isOpened():
        print(f"[ERROR] Cannot open video source: {args.source}")
        sys.exit(1)

    if args.mode == "collect":
        collect_bc_data(cap, motor)
    elif args.mode == "run":
        run(cap, model, optimizer, motor, arduino, runtime_options=runtime_options)

    cap.release()
    cv2.destroyAllWindows()
