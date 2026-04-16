"""Arduino serial bridge used by the Raspberry Pi side of the project."""

import struct
import time

import numpy as np
import serial

from src.config import VEHICLE_CFG


class ArduinoSerial:
    """
    Reliable serial bridge to Arduino motor controller.

    In strict mode:
      Missing Arduino -> raise an error and stop startup.

    In sim_ok mode:
      Missing Arduino -> keep running in a no-hardware simulation mode.
    """

    HEADER = 0x55
    FOOTER = 0xAA

    def __init__(self, port: str, baud: int, timeout: float, allow_sim_fallback: bool = False):
        # `_ser` is the actual serial object when hardware exists.
        self._ser = None
        # `_sim` tells the rest of the code whether we are only pretending to
        # send commands because hardware is unavailable.
        self._sim = False
        self._allow_sim_fallback = allow_sim_fallback
        try:
            self._ser = serial.Serial(port, baud, timeout=timeout)
            time.sleep(2.0)   # wait for Arduino reset
            print(f"[SERIAL] Connected to Arduino on {port} @ {baud} baud")
        except serial.SerialException as e:
            if allow_sim_fallback:
                print(f"[SERIAL] WARNING - Arduino not found ({e}). Running in SIM mode.")
                self._sim = True
            else:
                raise RuntimeError(
                    f"Arduino was not found on {port}. "
                    "Use hardware_mode=sim_ok only for non-driving development."
                ) from e

    def _encode(self, steering: float, speed: float) -> bytes:
        """Encode float controls into the 5-byte packet expected by the Arduino.

        The calibration YAML lets us trim steering and scale top speed without
        touching the model or the Arduino sketch.
        """
        steering_limit = max(float(VEHICLE_CFG["steering_limit"]), 1e-6)
        steering = float(np.clip(steering + float(VEHICLE_CFG["steering_trim"]), -steering_limit, steering_limit))
        steering = float(np.clip(steering / steering_limit, -1.0, 1.0))

        speed = float(np.clip(speed * float(VEHICLE_CFG["speed_limit_scale"]), 0.0, 1.0))

        s_byte = int(np.clip((steering + 1.0) / 2.0 * 255, 0, 255))
        v_byte = int(np.clip(speed * 255, 0, 255))
        chk = s_byte ^ v_byte
        return struct.pack("BBBBB", self.HEADER, s_byte, v_byte, chk, self.FOOTER)

    def send(self, steering: float, speed: float):
        """Send one steering/speed command to the Arduino if hardware is active."""
        if self._sim:
            return   # no-op in simulation
        try:
            self._ser.write(self._encode(steering, speed))
        except serial.SerialException as e:
            print(f"[SERIAL] Write error: {e}")

    def close(self):
        """Stop the car and close the serial connection cleanly."""
        if self._ser and self._ser.is_open:
            self.send(0.0, 0.0)
            self._ser.close()
