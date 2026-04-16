"""Final actuation handoff layer.

This tiny wrapper exists mostly for readability and future flexibility.
"""


def apply_controls(motor, steering: float, speed: float):
    """Push the final safe steering and speed values to the motor layer."""
    motor.set_controls(steering, speed)
