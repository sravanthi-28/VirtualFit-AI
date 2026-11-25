"""Garment handling: load T-shirt PNGs, resize and rotate them.

The bundled shirts (see scripts/generate_tshirts.py) are 1000 x 1000 px with
the shoulder seams 54% of the image width apart and the shoulder line 13% of
the way down. If you add your own PNGs with a different layout, adjust the two
constants below.
"""
import math
from pathlib import Path
from typing import Dict

from PIL import Image

GARMENT_DIR = Path(__file__).resolve().parent.parent / "assets" / "tshirts"

# Shoulder-seam-to-seam distance as a fraction of the garment image width.
SHOULDER_WIDTH_RATIO = 0.54
# Height of the shoulder line as a fraction of the garment image height.
ANCHOR_Y_RATIO = 0.13
# Pose landmarks sit on the shoulder joints, slightly inside the visible
# shoulder edge, so the shirt is made a little wider than the raw distance.
SHOULDER_PADDING = 1.15


class GarmentError(Exception):
    """Raised when a garment image cannot be loaded or processed."""


def list_garments(directory: Path = GARMENT_DIR) -> Dict[str, Path]:
    """Return {label: path} for every tshirt_*.png in the folder."""
    garments = {}
    for path in sorted(Path(directory).glob("tshirt_*.png")):
        label = path.stem.replace("tshirt_", "").replace("_", " ").title()
        garments[label] = path
    return garments


def load_garment(path) -> Image.Image:
    """Load a garment as an RGBA image. Raises GarmentError on problems."""
    try:
        with Image.open(path) as img:
            return img.convert("RGBA")
    except FileNotFoundError as exc:
        raise GarmentError(f"Garment file not found: {path}") from exc
    except Exception as exc:  # corrupt / unsupported file
        raise GarmentError(f"Could not read garment image: {path}") from exc


def target_width_for_shoulders(shoulder_px: float, scale: float = 1.0) -> int:
    """Garment image width (px) that makes the shirt's shoulders match the person's."""
    width = shoulder_px * SHOULDER_PADDING / SHOULDER_WIDTH_RATIO * scale
    return max(1, int(round(width)))


def resize_garment(garment: Image.Image, target_width: int) -> Image.Image:
    """Resize to target_width, preserving the aspect ratio."""
    target_width = max(1, int(target_width))
    target_height = max(1, int(round(garment.height * target_width / garment.width)))
    # Premultiplied alpha avoids dark fringes around the transparent edges.
    resized = garment.convert("RGBa").resize((target_width, target_height), Image.LANCZOS)
    return resized.convert("RGBA")


def rotate_garment(garment: Image.Image, angle_deg: float) -> Image.Image:
    """Rotate clockwise (in image terms) by angle_deg, growing the canvas to fit."""
    if abs(angle_deg) < 0.01:
        return garment
    # PIL rotates counter-clockwise, so negate to rotate clockwise.
    rotated = garment.convert("RGBa").rotate(
        -angle_deg, resample=Image.BICUBIC, expand=True)
    return rotated.convert("RGBA")


def anchor_offset_to_center(garment_height: float, angle_deg: float = 0.0):
    """Vector from the shoulder-line midpoint to the garment centre, after rotation."""
    d = (0.5 - ANCHOR_Y_RATIO) * garment_height
    theta = math.radians(angle_deg)
    return (-d * math.sin(theta), d * math.cos(theta))
