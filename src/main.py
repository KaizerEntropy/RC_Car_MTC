import argparse


def build_parser():
    """Build the command-line interface for the RC-car software."""
    parser = argparse.ArgumentParser(description="DriverAgent - Autonomous Car")
    parser.add_argument(
        "--mode",
        default="run",
        choices=["run", "collect", "train_bc", "calibrate"],
        help="Choose run for autonomy, collect for manual data recording, or train_bc for offline training",
    )
    parser.add_argument(
        "--online_rl",
        action="store_true",
        help="Turn on experimental online reinforcement learning during run mode",
    )
    parser.add_argument(
        "--source",
        default="0",
        help="Camera index or video file path (default: 0)",
    )
    parser.add_argument(
        "--runtime_profile",
        choices=["safe", "experimental"],
        default=None,
        help="Override the YAML profile. Safe disables experimental live learning.",
    )
    parser.add_argument(
        "--traffic_signals",
        choices=["auto", "on", "off"],
        default="auto",
        help="Choose whether traffic-light and stop-sign logic should run",
    )
    parser.add_argument(
        "--hardware_mode",
        choices=["strict", "sim_ok"],
        default=None,
        help="Strict fails if the Arduino is missing. sim_ok falls back to software-only mode.",
    )
    parser.add_argument(
        "--dry_run",
        action="store_true",
        help="Run the software logic without sending live steering or throttle commands",
    )
    parser.add_argument(
        "--camera_preview",
        action="store_true",
        help="Show a live camera preview during calibration mode",
    )
    return parser


def main():
    """Parse user options, build the model, and hand control to the runtime."""
    parser = build_parser()
    args = parser.parse_args()
    from .runtime import start

    # Calibration mode does not need the neural network, so we skip model
    # construction there to keep the flow lighter and easier to run.
    model = None
    optimizer = None
    if args.mode in {"run", "train_bc"}:
        from .models.drivernet import build_model

        model, optimizer = build_model()
    start(args, model, optimizer)
