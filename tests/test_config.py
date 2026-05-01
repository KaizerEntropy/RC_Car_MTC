"""Tests for YAML-backed configuration helpers."""

import os
import unittest

from src.config import CONFIG_DIR, VEHICLE_CFG, save_vehicle_config, validate_config_values


class TestConfigHelpers(unittest.TestCase):
    def test_validate_config_accepts_current_values(self):
        """The checked-in YAML and defaults should pass startup validation."""
        validate_config_values()

    def test_save_vehicle_config_writes_yaml_file(self):
        old_trim = VEHICLE_CFG["steering_trim"]
        try:
            VEHICLE_CFG["steering_trim"] = 0.1234
            path = save_vehicle_config()
            second_path = save_vehicle_config()
            self.assertTrue(os.path.exists(path))
            self.assertEqual(path, second_path)
            with open(path, "r", encoding="utf-8") as fh:
                content = fh.read()
            self.assertIn("steering_trim", content)
            backups = [
                name for name in os.listdir(CONFIG_DIR)
                if name.startswith("vehicle_calibration.backup_")
            ]
            self.assertTrue(backups)
        finally:
            VEHICLE_CFG["steering_trim"] = old_trim
            save_vehicle_config()


if __name__ == "__main__":
    unittest.main()
