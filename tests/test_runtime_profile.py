"""Tests for safe vs experimental runtime option resolution."""

import unittest
from argparse import Namespace

from src.utils.runtime_options import resolve_runtime_profile


class TestRuntimeProfile(unittest.TestCase):
    def test_safe_profile_rejects_online_rl(self):
        args = Namespace(
            runtime_profile="safe",
            hardware_mode=None,
            traffic_signals="auto",
            online_rl=True,
            dry_run=False,
        )
        with self.assertRaises(RuntimeError):
            resolve_runtime_profile(args)

    def test_dry_run_forces_sim_ok(self):
        args = Namespace(
            runtime_profile="experimental",
            hardware_mode="strict",
            traffic_signals="off",
            online_rl=False,
            dry_run=True,
        )
        opts = resolve_runtime_profile(args)
        self.assertTrue(opts["dry_run"])
        self.assertEqual(opts["hardware_mode"], "sim_ok")
        self.assertFalse(opts["enable_traffic_signals"])


if __name__ == "__main__":
    unittest.main()
