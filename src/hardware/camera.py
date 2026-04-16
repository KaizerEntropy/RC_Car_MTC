try:
    import cv2
except ModuleNotFoundError:
    cv2 = None

from src.config import CAMERA_CFG


def open_camera(source):
    """Open a camera or video file and apply the camera YAML settings when possible."""
    if cv2 is None:
        raise RuntimeError("OpenCV is required to open a camera source.")

    src = int(source) if str(source).isdigit() else source
    cap = cv2.VideoCapture(src)

    # These properties help the Pi camera behave more predictably on the RC car.
    if isinstance(src, int):
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_CFG["frame_width"])
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_CFG["frame_height"])
        cap.set(cv2.CAP_PROP_FPS, CAMERA_CFG["fps"])

    return cap
