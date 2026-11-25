"""Overlay: placement maths and alpha blending of the garment on the photo."""
import numpy as np
from PIL import Image

from . import garment as garment_mod


def alpha_blend(background_rgb: np.ndarray, garment_rgba: np.ndarray, top_left) -> np.ndarray:
    """Composite an RGBA garment onto an RGB image with its top-left at (x, y).

    The garment may extend beyond the image; only the visible part is blended,
    so the output always has exactly the same size as the input.
    """
    out = background_rgb.copy()
    h, w = out.shape[:2]
    gh, gw = garment_rgba.shape[:2]
    x0, y0 = int(round(top_left[0])), int(round(top_left[1]))

    # Intersection of the garment rectangle with the image rectangle.
    cx0, cy0 = max(x0, 0), max(y0, 0)
    cx1, cy1 = min(x0 + gw, w), min(y0 + gh, h)
    if cx0 >= cx1 or cy0 >= cy1:
        return out  # garment completely outside the image

    fg = garment_rgba[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0].astype(np.float32)
    alpha = fg[..., 3:4] / 255.0
    roi = out[cy0:cy1, cx0:cx1].astype(np.float32)
    blended = alpha * fg[..., :3] + (1.0 - alpha) * roi
    out[cy0:cy1, cx0:cx1] = np.clip(blended + 0.5, 0, 255).astype(np.uint8)
    return out


def generate_tryon(image_rgb: np.ndarray, garment_img: Image.Image, pose,
                   scale: float = 1.0, y_offset_ratio: float = 0.0,
                   auto_rotate: bool = True) -> np.ndarray:
    """Resize, rotate, position and blend a garment according to the pose.

    pose           : pose_detection.PoseResult (pixel coordinates)
    scale          : user size multiplier (1.0 = fitted to the shoulders)
    y_offset_ratio : vertical nudge as a fraction of the shoulder width
    auto_rotate    : tilt the garment to follow the shoulder line
    """
    shoulder_w = pose.shoulder_width
    angle = pose.shoulder_angle_deg if auto_rotate else 0.0

    width = garment_mod.target_width_for_shoulders(shoulder_w, scale)
    fitted = garment_mod.resize_garment(garment_img, width)
    unrotated_height = fitted.height
    fitted = garment_mod.rotate_garment(fitted, angle)

    # Centre of the garment = shoulder-line midpoint + rotated anchor offset.
    mid_x, mid_y = pose.shoulder_center
    mid_y += y_offset_ratio * shoulder_w
    dx, dy = garment_mod.anchor_offset_to_center(unrotated_height, angle)
    centre_x, centre_y = mid_x + dx, mid_y + dy
    top_left = (centre_x - fitted.width / 2.0, centre_y - fitted.height / 2.0)

    return alpha_blend(image_rgb, np.array(fitted), top_left)
