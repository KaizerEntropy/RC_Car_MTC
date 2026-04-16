"""Tests for the model features used by the optional RL path."""

import unittest

from src.config import torch

if torch is not None:
    from src.models.drivernet import DriverNet


@unittest.skipIf(torch is None, "torch is not installed in this environment")
class TestModelRl(unittest.TestCase):
    def test_model_returns_value_head(self):
        """DriverNet should return steering, speed, obstacle logit, and value."""
        model = DriverNet()
        x = torch.zeros((1, 3, 112, 112), dtype=torch.float32)
        steer, speed, obs_logit, value = model(x)

        self.assertEqual(tuple(steer.shape), (1,))
        self.assertEqual(tuple(speed.shape), (1,))
        self.assertEqual(tuple(obs_logit.shape), (1,))
        self.assertEqual(tuple(value.shape), (1,))

    def test_action_stds_respect_minimum(self):
        """The policy standard deviations should never collapse below the configured floor."""
        model = DriverNet()
        model.steer_log_std.data.fill_(-20.0)
        model.speed_log_std.data.fill_(-20.0)
        steer_std, speed_std = model.action_stds(2)

        self.assertTrue(torch.all(steer_std > 0.0))
        self.assertTrue(torch.all(speed_std > 0.0))


if __name__ == "__main__":
    unittest.main()
