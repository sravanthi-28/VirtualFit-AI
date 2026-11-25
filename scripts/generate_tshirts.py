"""Generate the four transparent T-shirt PNGs used by VirtualFit AI.

Run from the project root:  python scripts/generate_tshirts.py

The shirts are drawn with Pillow so the project has no external image
dependencies. Geometry (see modules/garment.py for the matching constants):
  * canvas is 1000 x 1000 px, background fully transparent
  * shoulder seams sit at x = 230 and x = 770  -> width ratio 0.54
  * shoulder line sits at y = 130              -> anchor ratio 0.13
You can replace the PNGs with your own designs; just keep them transparent.
"""
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

SIZE = 1000
SS = 2  # supersampling factor for smooth edges
OUT_DIR = Path(__file__).resolve().parent.parent / "assets" / "tshirts"

SHIRTS = {
    "black": (32, 32, 36),
    "white": (242, 242, 242),
    "red": (204, 32, 44),
    "blue": (32, 84, 204),
}

# Outline of the shirt body + sleeves (1000 x 1000 units), clockwise.
OUTLINE = [
    (390, 60), (230, 130), (60, 270), (150, 375), (250, 325),
    (250, 960), (750, 960), (750, 325), (850, 375), (940, 270),
    (770, 130), (610, 60),
]


def _scale(points):
    return [(x * SS, y * SS) for x, y in points]


def _shade(color, factor):
    return tuple(max(0, min(255, int(c * factor))) for c in color)


def make_shirt(color):
    big = SIZE * SS
    mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(mask).polygon(_scale(OUTLINE), fill=255)

    # Cut out the neck opening so the person's neck stays visible.
    neck_cut = Image.new("L", (big, big), 0)
    ImageDraw.Draw(neck_cut).ellipse(
        [400 * SS, -90 * SS, 600 * SS, 190 * SS], fill=255)
    mask = ImageChops.subtract(mask, neck_cut)

    shirt = Image.new("RGBA", (big, big), color + (255,))
    draw = ImageDraw.Draw(shirt)

    # Collar ribbing: a darker band following the neck opening.
    collar = Image.new("L", (big, big), 0)
    cd = ImageDraw.Draw(collar)
    cd.ellipse([384 * SS, -106 * SS, 616 * SS, 206 * SS], fill=255)
    cd.ellipse([404 * SS, -86 * SS, 596 * SS, 186 * SS], fill=0)
    shirt.paste(Image.new("RGBA", (big, big), _shade(color, 0.72) + (255,)),
                (0, 0), collar)

    # Soft folds / seams for a little depth.
    fold = _shade(color, 0.86) + (255,)
    seam = _shade(color, 0.7) + (255,)
    draw.line([(250 * SS, 325 * SS), (150 * SS, 375 * SS)], fill=seam, width=5 * SS)
    draw.line([(750 * SS, 325 * SS), (850 * SS, 375 * SS)], fill=seam, width=5 * SS)
    for x in (400, 520, 640):
        draw.line([(x * SS, 480 * SS), ((x - 15) * SS, 950 * SS)],
                  fill=fold, width=4 * SS)
    draw.line([(250 * SS, 940 * SS), (750 * SS, 940 * SS)],
              fill=_shade(color, 0.78) + (255,), width=6 * SS)

    # Alpha comes only from the outline mask, so folds never leak outside.
    shirt.putalpha(mask)
    shirt = shirt.filter(ImageFilter.GaussianBlur(0.6 * SS))
    return shirt.resize((SIZE, SIZE), Image.LANCZOS)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, color in SHIRTS.items():
        path = OUT_DIR / f"tshirt_{name}.png"
        make_shirt(color).save(path)
        print("saved", path)


if __name__ == "__main__":
    main()
