import unittest

from src.constants import TrafficSignal
from src.control.reward import compute_reward


class TestReward(unittest.TestCase):
    def test_reward_penalises_red_light_motion(self):
        moving_reward = compute_reward(
            lane_center=160.0,
            lane_conf=1.0,
            steering=0.0,
            speed=0.4,
            collision=False,
            signal=TrafficSignal.RED,
            frame_width=320,
            prev_steering=0.0,
        )
        stopped_reward = compute_reward(
            lane_center=160.0,
            lane_conf=1.0,
            steering=0.0,
            speed=0.0,
            collision=False,
            signal=TrafficSignal.RED,
            frame_width=320,
            prev_steering=0.0,
        )

        self.assertLess(moving_reward, stopped_reward)


if __name__ == "__main__":
    unittest.main()
