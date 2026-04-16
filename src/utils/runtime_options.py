"""Helpers for turning CLI flags plus YAML settings into runtime behavior."""

from src.config import CFG


def resolve_runtime_profile(args):
    """Combine YAML settings and CLI flags into one clear runtime policy."""
    runtime_profile = args.runtime_profile or CFG["runtime_profile"]
    hardware_mode = args.hardware_mode or CFG["hardware_mode"]
    dry_run = bool(CFG["dry_run"] or args.dry_run)

    if args.traffic_signals == "on":
        enable_traffic_signals = True
    elif args.traffic_signals == "off":
        enable_traffic_signals = False
    else:
        enable_traffic_signals = bool(CFG["enable_traffic_signals"])

    enable_online_rl = bool(CFG["enable_online_rl"] or args.online_rl)
    if runtime_profile == "safe" and enable_online_rl:
        raise RuntimeError(
            "Online RL was requested while runtime_profile is set to safe. "
            "Use --runtime_profile experimental if you intentionally want live training."
        )

    if dry_run:
        hardware_mode = "sim_ok"

    return {
        "runtime_profile": runtime_profile,
        "hardware_mode": hardware_mode,
        "enable_traffic_signals": enable_traffic_signals,
        "enable_collision_heuristic": bool(CFG["enable_collision_heuristic"]),
        "enable_online_rl": enable_online_rl,
        "dry_run": dry_run,
    }
