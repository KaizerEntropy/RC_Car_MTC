"""Tests for the Raspberry Pi <-> Arduino packet format."""

import unittest

from src.hardware.arduino_serial import ArduinoSerial
from src.config import VEHICLE_CFG


class TestSerialProtocol(unittest.TestCase):
    def test_packet_shape_and_framing(self):
        """The encoded command must match the 5-byte protocol expected by the Uno."""
        bridge = ArduinoSerial.__new__(ArduinoSerial)
        packet = bridge._encode(0.0, 0.5)

        self.assertEqual(len(packet), 5)
        self.assertEqual(packet[0], ArduinoSerial.HEADER)
        self.assertEqual(packet[-1], ArduinoSerial.FOOTER)
        self.assertEqual(packet[3], packet[1] ^ packet[2])

    def test_trim_and_speed_scale_affect_encoding(self):
        """Vehicle calibration settings should change the outgoing bytes."""
        bridge = ArduinoSerial.__new__(ArduinoSerial)
        old_trim = VEHICLE_CFG["steering_trim"]
        old_scale = VEHICLE_CFG["speed_limit_scale"]
        try:
            VEHICLE_CFG["steering_trim"] = 0.2
            VEHICLE_CFG["speed_limit_scale"] = 0.5
            packet = bridge._encode(0.0, 1.0)
            self.assertGreater(packet[1], 127)
            self.assertLess(packet[2], 255)
        finally:
            VEHICLE_CFG["steering_trim"] = old_trim
            VEHICLE_CFG["speed_limit_scale"] = old_scale


if __name__ == "__main__":
    unittest.main()
