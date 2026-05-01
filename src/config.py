"""Central configuration loader for the RC-car project.

This module does three jobs:

1. It stores sensible built-in defaults so the project still has a fallback
   configuration even when a YAML file is missing.
2. It reads the YAML files inside `configs/` and overlays those values onto the
   in-code defaults.
3. It exposes the merged settings to the rest of the codebase through simple
   dictionaries like `CFG`, `CAMERA_CFG`, and `VEHICLE_CFG`.

The YAML reader here is intentionally tiny. It supports the simple
`key: value` format used by this project so we do not need an extra dependency
just to load a few small configuration files.
"""

import os
from datetime import datetime

try:
    # Torch is optional at import time so commands like `--help` still work
    # even on machines where the ML stack is not installed yet.
    import torch
except ModuleNotFoundError:
    torch = None

try:
    # PyYAML gives us proper YAML parsing when available.
    import yaml
except ModuleNotFoundError:
    yaml = None


# These paths are shared across the whole project so every module talks about
# the same files and folders in a consistent way.
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CONFIG_DIR = os.path.join(ROOT_DIR, "configs")
DATA_DIR = os.path.join(ROOT_DIR, "data")
CHECKPOINT_DIR = os.path.join(ROOT_DIR, "checkpoints")
LOG_DIR = os.path.join(ROOT_DIR, "logs")

CHECKPOINT = os.path.join(CHECKPOINT_DIR, "driver_bc.pth")
LATEST_MODEL = os.path.join(CHECKPOINT_DIR, "driver_latest.pth")
BC_DATA_PATH = os.path.join(DATA_DIR, "samples", "bc_data.pth")


DEFAULT_CFG = {
    # Input
    "img_size": 112,

    # Training
    "lr": 3e-4,
    "batch_size": 8,
    "memory_maxlen": 500,
    "train_every_n": 8,
    "bc_epochs": 20,
    "bc_lr": 1e-3,
    "reward_baseline_alpha": 0.05,
    "rl_lr": 1e-4,
    "rl_gamma": 0.97,
    "rl_gae_lambda": 0.95,
    "rl_update_epochs": 3,
    "rl_clip_eps": 0.2,
    "rl_value_coef": 0.5,
    "rl_entropy_coef": 0.01,
    "rl_bc_coef": 0.1,
    "rl_max_grad_norm": 1.0,
    "rl_advantage_clip": 5.0,
    "rl_reward_scale": 1.0,
    "rl_steer_std_init": 0.15,
    "rl_speed_std_init": 0.1,
    "rl_min_std": 0.02,
    "rl_valid_min_fraction": 0.5,
    "rl_freeze_backbone": True,
    "rl_reward_window": 20,
    "rl_reward_floor": -4.0,

    # Manual data collection
    "collect_start_speed": 0.2,
    "collect_steer_step": 0.1,
    "collect_speed_step": 0.05,
    "collect_autocenter_decay": 0.85,

    # Reward weights
    "w_lane_center": 1.2,
    "w_speed": 0.3,
    "w_lane_conf": 0.5,
    "w_steer_smooth": 0.2,
    "penalty_lane_lost": 2.0,
    "penalty_collision": 15.0,
    "penalty_boundary": 10.0,
    "penalty_red_light": 20.0,

    # Safety
    "lane_conf_stop_thresh": 0.15,
    "max_speed": 0.55,
    "collision_pixel_thresh": 0.35,
    "yellow_speed_factor": 0.5,
    "red_stop_frames": 30,

    # Lane estimation
    "lane_min_slope": 0.35,
    "lane_max_slope": 3.5,
    "lane_horizon_frac": 0.35,
    "nominal_lane_width_px": 140,
    "lane_canny_lo": 50,
    "lane_canny_hi": 150,
    "lane_dilate_kernel": 3,
    "lane_hough_threshold": 40,
    "lane_min_line_length": 30,
    "lane_max_line_gap": 20,
    "lane_min_segment_length": 25,
    "lane_left_region_max_frac": 0.65,
    "lane_right_region_min_frac": 0.35,
    "lane_width_min_frac": 0.25,
    "lane_width_max_frac": 0.95,
    "lane_support_target": 12.0,
    "lane_single_side_support_target": 10.0,
    "lane_single_side_confidence_scale": 0.55,
    "lane_bad_width_confidence_scale": 0.4,

    # Traffic signal detection
    "enable_traffic_signals": False,
    "enable_stop_sign_detection": False,
    "traffic_signal_vote_window": 5,
    "red_hsv_lo1": (0, 80, 80),
    "red_hsv_hi1": (10, 255, 255),
    "red_hsv_lo2": (160, 80, 80),
    "red_hsv_hi2": (180, 255, 255),
    "green_hsv_lo": (40, 60, 60),
    "green_hsv_hi": (90, 255, 255),
    "yellow_hsv_lo": (18, 80, 80),
    "yellow_hsv_hi": (38, 255, 255),
    "signal_min_px": 30,
    "signal_roi_top_frac": 0.0,
    "signal_roi_bot_frac": 0.55,
    "signal_open_kernel": 5,
    "signal_circularity_min": 0.4,
    "stop_open_kernel": 7,
    "stop_min_area": 200,
    "stop_poly_epsilon": 0.04,
    "stop_min_vertices": 6,
    "stop_max_vertices": 10,

    # Runtime features
    "enable_collision_heuristic": True,
    "enable_online_rl": False,
    "runtime_profile": "safe",
    "hardware_mode": "strict",
    "dry_run": False,
    "camera_preview_in_calibration": False,
    "obstacle_prob_stop_thresh": 0.7,
    "capture_failure_frames": False,
    "failure_frame_dir": "logs/diagnostics/failure_frames",

    # Collision heuristic
    "collision_flow_size": 64,
    "collision_speed_gate": 0.1,
    "collision_flow_scale": 0.5,
    "collision_flow_levels": 3,
    "collision_flow_winsize": 15,
    "collision_flow_iters": 3,
    "collision_flow_poly_n": 5,
    "collision_flow_poly_sigma": 1.2,
    "collision_flow_flags": 0,
    "collision_flow_mean_thresh": 0.4,

    # Calibration mode
    "calibration_steer_step": 0.1,
    "calibration_speed_step": 0.05,
    "calibration_trim_step": 0.02,
    "calibration_limit_step": 0.05,
    "calibration_speed_scale_step": 0.05,

    # Inference
    "device": "cpu",

    # Arduino serial
    "serial_port": "/dev/ttyACM0",
    "serial_baud": 115200,
    "serial_timeout": 0.05,
}

DEFAULT_CAMERA_CFG = {
    "camera_source": 0,
    "frame_width": 320,
    "frame_height": 240,
    "fps": 30,
}

DEFAULT_VEHICLE_CFG = {
    # These values are used by Python before a command is sent to the Arduino.
    "steering_trim": 0.0,
    "steering_limit": 1.0,
    "speed_limit_scale": 1.0,

    # These are reference values for the Arduino sketch and documentation.
    "steering_center_us": 1500,
    "steering_left_us": 1000,
    "steering_right_us": 2000,
    "throttle_stop_us": 1500,
    "throttle_min_us": 1520,
    "throttle_max_us": 1700,
}


def _parse_yaml_scalar(raw_value: str):
    """Convert a tiny YAML scalar into a Python value.

    The loader is intentionally small because our config files are simple.
    It supports booleans, integers, floats, and plain strings.
    """
    value = raw_value.strip()
    if not value:
        return ""

    lower = value.lower()
    if lower == "true":
        return True
    if lower == "false":
        return False
    if lower == "null":
        return None

    if value.startswith(("'", '"')) and value.endswith(("'", '"')):
        return value[1:-1]

    try:
        if "." in value:
            return float(value)
        return int(value)
    except ValueError:
        return value


def _load_simple_yaml(path: str) -> dict:
    """Read a very small YAML file written as `key: value` pairs.

    This is the fallback reader used only when PyYAML is not installed.
    """
    if not os.path.exists(path):
        return {}

    parsed = {}
    with open(path, "r", encoding="utf-8") as fh:
        for raw_line in fh:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue

            if ":" not in line:
                continue

            key, value = line.split(":", 1)
            parsed[key.strip()] = _parse_yaml_scalar(value)

    return parsed


def _load_yaml(path: str) -> dict:
    """Load YAML using PyYAML when available, otherwise use the tiny fallback."""
    if not os.path.exists(path):
        return {}

    if yaml is not None:
        with open(path, "r", encoding="utf-8") as fh:
            loaded = yaml.safe_load(fh) or {}
        if not isinstance(loaded, dict):
            raise ValueError(f"YAML file must contain a top-level mapping: {path}")
        return loaded

    return _load_simple_yaml(path)


def _overlay(base: dict, override: dict) -> dict:
    """Return a new dictionary where YAML values override defaults."""
    merged = dict(base)
    merged.update({k: v for k, v in override.items() if v is not None})
    return merged


# Each public config dictionary is the merge of code defaults plus YAML values.
CFG = _overlay(DEFAULT_CFG, _load_yaml(os.path.join(CONFIG_DIR, "default.yaml")))
CAMERA_CFG = _overlay(
    DEFAULT_CAMERA_CFG,
    _load_yaml(os.path.join(CONFIG_DIR, "pi_camera.yaml")),
)
VEHICLE_CFG = _overlay(
    DEFAULT_VEHICLE_CFG,
    _load_yaml(os.path.join(CONFIG_DIR, "vehicle_calibration.yaml")),
)

device = torch.device(CFG["device"]) if torch is not None else CFG["device"]


def checkpoint_exists() -> bool:
    """Tell the model loader whether a behavioural-cloning checkpoint exists."""
    return os.path.exists(CHECKPOINT)


def save_vehicle_config():
    """Write the current in-memory vehicle calibration back to YAML.

    This is mainly used by calibration mode so a tuned steering trim or
    speed scale can be saved for future runs.
    """
    os.makedirs(CONFIG_DIR, exist_ok=True)
    path = os.path.join(CONFIG_DIR, "vehicle_calibration.yaml")
    if os.path.exists(path):
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = os.path.join(CONFIG_DIR, f"vehicle_calibration.backup_{stamp}.yaml")
        with open(path, "r", encoding="utf-8") as src, open(backup_path, "w", encoding="utf-8") as dst:
            dst.write(src.read())

    if yaml is not None:
        with open(path, "w", encoding="utf-8") as fh:
            yaml.safe_dump(dict(VEHICLE_CFG), fh, sort_keys=False)
        return path

    # The fallback writer keeps the file human-readable even without PyYAML.
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("# Auto-saved vehicle calibration values\n")
        for key, value in VEHICLE_CFG.items():
            fh.write(f"{key}: {value}\n")
    return path


def validate_config_values():
    """Fail early when an impossible or unsafe config value is detected."""
    checks = [
        (CFG["img_size"] > 0, "img_size must be positive"),
        (CFG["batch_size"] > 0, "batch_size must be positive"),
        (0.0 < CFG["max_speed"] <= 1.0, "max_speed must be in (0, 1]"),
        (0.0 <= CFG["lane_conf_stop_thresh"] <= 1.0, "lane_conf_stop_thresh must be in [0, 1]"),
        (0.0 < CFG["yellow_speed_factor"] <= 1.0, "yellow_speed_factor must be in (0, 1]"),
        (CFG["train_every_n"] > 0, "train_every_n must be positive"),
        (CFG["traffic_signal_vote_window"] >= 1, "traffic_signal_vote_window must be at least 1"),
        (CFG["serial_baud"] > 0, "serial_baud must be positive"),
        (CFG["serial_timeout"] >= 0.0, "serial_timeout must be non-negative"),
        (CFG["runtime_profile"] in {"safe", "experimental"}, "runtime_profile must be safe or experimental"),
        (CFG["hardware_mode"] in {"strict", "sim_ok"}, "hardware_mode must be strict or sim_ok"),
        (0.0 < CFG["rl_min_std"], "rl_min_std must be positive"),
        (CFG["rl_reward_window"] > 0, "rl_reward_window must be positive"),
        (VEHICLE_CFG["steering_limit"] > 0.0, "steering_limit must be positive"),
        (VEHICLE_CFG["speed_limit_scale"] > 0.0, "speed_limit_scale must be positive"),
        (CAMERA_CFG["frame_width"] > 0, "frame_width must be positive"),
        (CAMERA_CFG["frame_height"] > 0, "frame_height must be positive"),
        (CAMERA_CFG["fps"] > 0, "fps must be positive"),
    ]

    for ok, message in checks:
        if not ok:
            raise ValueError(message)
