"""Tests for the last-step safety overrides."""

import unittest

from src.constants import TrafficSignal
from src.control import safety


class TestSafety(unittest.TestCase):
    def setUp(self):
        """Reset sticky module state before each test."""
        safety._red_hold_counter = 0

    def test_red_signal_forces_stop(self):
        steer, speed = safety.safe_control(0.4, 0.5, 0.9, False, TrafficSignal.RED)
        self.assertEqual((steer, speed), (0.0, 0.0))

    def test_low_lane_conf_forces_stop(self):
        steer, speed = safety.safe_control(0.2, 0.3, 0.0, False, TrafficSignal.UNKNOWN)
        self.assertEqual((steer, speed), (0.0, 0.0))

    def test_yellow_signal_reduces_speed(self):
        steer, speed = safety.safe_control(0.0, 0.9, 1.0, False, TrafficSignal.YELLOW)
        self.assertLess(speed, 0.9)


if __name__ == "__main__":
    unittest.main()
