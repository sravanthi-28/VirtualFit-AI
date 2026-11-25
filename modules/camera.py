"""Image acquisition: webcam capture (OpenCV) and uploaded-image validation."""
import io
import os
from typing import Optional

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_SIDE = 1280                 # larger images are shrunk to keep things fast
MAX_UPLOAD_BYTES = 15 * 1024 * 1024
ALLOWED_FORMATS = {"JPEG", "PNG"}


class ImageInputError(Exception):
    """Invalid upload or camera failure. The message is safe to show to the user."""


def decode_image_bytes(data: bytes, max_side: int = MAX_SIDE) -> np.ndarray:
    """Validate JPG/PNG bytes and return an RGB uint8 array (EXIF-rotated, size-capped)."""
    if not data:
        raise ImageInputError("The file is empty.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise ImageInputError("The file is too large (limit 15 MB).")
    try:
        with Image.open(io.BytesIO(data)) as img:
            fmt = img.format
            img.load()
            if fmt not in ALLOWED_FORMATS:
                raise ImageInputError("Unsupported file type. Please use a JPG, JPEG or PNG image.")
            img = ImageOps.exif_transpose(img)  # fix phone-photo rotation
            if img.mode in ("RGBA", "LA", "P"):
                img = img.convert("RGBA")
                background = Image.new("RGBA", img.size, (255, 255, 255, 255))
                img = Image.alpha_composite(background, img)
            img = img.convert("RGB")
    except ImageInputError:
        raise
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        raise ImageInputError("This file is not a valid image or is corrupted.") from exc

    if max(img.size) > max_side:
        img.thumbnail((max_side, max_side), Image.LANCZOS)
    return np.array(img)


def open_camera(index: int = 0, width: int = 1280, height: int = 720) -> cv2.VideoCapture:
    """Open the webcam. Raises ImageInputError if it cannot be opened."""
    backend = cv2.CAP_DSHOW if os.name == "nt" else cv2.CAP_ANY  # DirectShow is more reliable on Windows
    cap = cv2.VideoCapture(index, backend)
    if not cap.isOpened():
        cap.release()
        raise ImageInputError(
            "Could not open the webcam. Close other apps that use the camera, "
            "check permissions, or upload a photo instead.")
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    return cap


def capture_frame(index: int = 0, warmup_frames: int = 5) -> np.ndarray:
    """Grab one still from the local webcam as an RGB array; always releases the camera."""
    cap = open_camera(index)
    try:
        frame: Optional[np.ndarray] = None
        for _ in range(max(1, warmup_frames)):  # let auto-exposure settle
            ok, frame = cap.read()
            if not ok:
                frame = None
        if frame is None:
            raise ImageInputError("The webcam opened but returned no image. Please try again.")
        return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)  # OpenCV is BGR; everything else uses RGB
    finally:
        cap.release()
