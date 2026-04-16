"""High-level wrapper around the Arduino bridge.

This file exists so the rest of the code can say "set controls" instead of
talking directly to serial packets.
"""


class MotorController:
    """
    High-level motor interface.
    All physical PWM generation happens on the Arduino Uno.
    Pi just sends steering + speed commands over serial.
    """

    def __init__(self, arduino, dry_run: bool = False):
        """Store the serial bridge so the rest of the code can stay hardware-agnostic."""
        self._arduino = arduino
        self._dry_run = dry_run

    def set_controls(self, steering: float, speed: float):
        """Send the latest steering and speed request to the hardware layer."""
        if self._dry_run:
            return
        self._arduino.send(steering, speed)

    def stop(self):
        """Convenience helper used by safety code to stop the RC car."""
        self.set_controls(0.0, 0.0)
