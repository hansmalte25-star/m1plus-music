#!/usr/bin/env python3
"""Render the 128 x 100 Theme thumbnails with the firmware surface generators.

Use the built default.ttf for a faithful typeface. The thumbnails illustrate
surface styles, not full screenshots or the runtime Frosted backdrop blur.
"""
import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import matte_assets as matte

SIZE = (128, 100)
NAMES = ("theme_matte", "theme_frosted")


def preview(pane, frosted=False, *, font_path):
    """Compose the same thumbnail layout using the selected surface renderer."""
    bg = (18, 18, 20) if frosted else matte.BACKGROUND
    ink = matte.PRIMARY
    muted = (208, 208, 208) if frosted else matte.SECONDARY
    accent = ink if frosted else matte.ACCENT
    im = Image.new("RGBA", SIZE, bg + (255,))
    d = ImageDraw.Draw(im)
    d.text((8, 4), "Library", fill=ink, font=ImageFont.truetype(str(font_path), 12))
    for x in (8, 68):
        im.alpha_composite(pane(52, 48, 8), (x, 20))
        d.rounded_rectangle((x + 5, 25, x + 46, 46), 4, fill=(76, 101, 100) if x == 8 else (112, 88, 110))
        d.line((x + 6, 53, x + 35, 53), fill=ink, width=2)
        d.line((x + 6, 59, x + 25, 59), fill=muted, width=1)
    # Frosted retains the original half-height pill radius at thumbnail scale.
    im.alpha_composite(pane(112, 22, 11 if frosted else 8), (8, 73))
    d.rounded_rectangle((13, 77, 26, 90), 3, fill=(76, 101, 100))
    d.line((32, 80, 72, 80), fill=ink, width=2)
    d.line((32, 87, 62, 87), fill=accent, width=2)
    d.polygon([(100, 79), (100, 89), (108, 84)], fill=ink)
    return im


def assets(font_path, *, glass_renderer=None):
    """Both thumbnails; use mod_icons.glass_image, never a simulated gradient."""
    if glass_renderer is None:
        from mod_icons import glass_image
        glass_renderer = glass_image
    return {
        NAMES[0]: preview(matte.pane, font_path=font_path),
        NAMES[1]: preview(glass_renderer, frosted=True, font_path=font_path),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--font", required=True, type=Path, help="built firmware default.ttf")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for name, image in assets(args.font).items():
        image.save(args.output / (name + ".png"), optimize=True)


if __name__ == "__main__":
    main()
