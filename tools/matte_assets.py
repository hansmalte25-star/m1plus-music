#!/usr/bin/env python3
"""Matte 2.0 surface assets, separate from the existing Frosted assets.

Generate reviewable native-size PNGs with:
    uv run python -I tools/matte_assets.py out/preview/matte
No firmware assets are replaced by this command.
"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw

BACKGROUND = (23, 25, 30)
SURFACE = (38, 42, 49)
PRESSED = (53, 58, 68)  # keep destructive text above 4.5:1 on the pressed surface
PRIMARY = (255, 255, 255)
SECONDARY = (174, 182, 197)
ACCENT = (166, 221, 200)
DESTRUCTIVE = (239, 133, 133)


def pane(width, height, radius, *, pressed=False, top_only=False):
    """Opaque flat interior with antialiased corners; no blur or sheen."""
    if min(width, height) <= 0 or not 0 <= radius <= min(width, height) // 2:
        raise ValueError("invalid pane geometry")
    scale = 8
    mask = Image.new("L", (width * scale, height * scale))
    bottom = (height + (radius if top_only else 0)) * scale - 1
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, width * scale - 1, bottom), radius=radius * scale, fill=255
    )
    result = Image.new("RGBA", (width, height), PRESSED if pressed else SURFACE)
    result.putalpha(mask.resize(result.size, Image.Resampling.BOX))
    return result


# Separate cache names for the lock screen; the existing LIGHT_KEEP prefix lk_card keeps them dark/white.
LOCK_ICONS = tuple('mb_' + name for name in ('play', 'play_down', 'pause', 'pause_down', 'stop', 'stop_down',
                                              'next', 'next_down', 'next_off'))


def lock_icon_names():
    return ['lk_card_' + name for name in LOCK_ICONS]


def asset_names():
    return (['mb_matte', 'mb_matte_down']
            + [f'matte_sheet{rows}' for rows in range(1, 9)]
            + [f'vs_matte{rows}' for rows in range(1, 8)] + ['lk_card_matte'])


def assets():
    """Native dimensions match the existing mini-player and sheet widgets."""
    result = {
        "mb_matte": pane(304, 56, 18),
        "mb_matte_down": pane(304, 56, 18, pressed=True),
    }
    for rows in range(1, 9):
        result[f"matte_sheet{rows}"] = pane(320, rows * 50, 18, top_only=True)
    for rows in range(1, 8):
        result[f"vs_matte{rows}"] = pane(72, rows * 50, 14)
    result["lk_card_matte"] = result["mb_matte"].copy()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for name, image in assets().items():
        image.save(args.output / (name + ".png"))


if __name__ == "__main__":
    main()
