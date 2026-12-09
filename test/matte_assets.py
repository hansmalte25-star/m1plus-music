#!/usr/bin/env python3
"""Standalone checks: uv run --locked python test/matte_assets.py."""
from io import BytesIO
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import matte_assets as m
import palette


def luminance(rgb):
    def linear(channel):
        v = channel / 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return sum(w * linear(c) for w, c in zip((0.2126, 0.7152, 0.0722), rgb))


def contrast(a, b):
    lo, hi = sorted((luminance(a), luminance(b)))
    return (hi + 0.05) / (lo + 0.05)


def main():
    images = m.assets()
    assert len(images) == 18
    assert tuple(images) == tuple(m.asset_names())
    for name, image in images.items():
        w, h = image.size
        assert image.mode == "RGBA"
        assert image.getpixel((w // 2, h // 2)) == (
            *(m.PRESSED if name.endswith("_down") else m.SURFACE), 255
        )
        assert image.getpixel((0, 0))[3] == 0
        assert image.getpixel((0, h - 1))[3] == (255 if name.startswith("matte_sheet") else 0)
        top_only = name.startswith("matte_sheet")
        radius = 14 if name.startswith("vs_matte") else 18
        alpha = image.getchannel("A")
        assert alpha.tobytes() == alpha.transpose(Image.Transpose.FLIP_LEFT_RIGHT).tobytes(), name
        if not top_only:
            assert alpha.tobytes() == alpha.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes(), name
        assert alpha.crop((radius, 0, w - radius, h)).getextrema() == (255, 255), name
        assert alpha.crop((0, radius, w, h if top_only else h - radius)).getextrema() == (255, 255), name
        assert len(alpha.getcolors(256)) > 2, name
        # Even partially transparent pixels have the exact fill RGB (no colour halo).
        fill = m.PRESSED if name.endswith("_down") else m.SURFACE
        for channel, expected in zip(image.split()[:3], fill):
            assert channel.getextrema() == (expected, expected), name
        png = BytesIO()
        image.save(png, format="PNG", optimize=True)
        png.seek(0)
        with Image.open(png) as decoded:
            assert decoded.mode == image.mode and decoded.size == image.size, name
            assert decoded.tobytes() == image.tobytes(), name
        if top_only:
            assert (w, h) == (320, int(name.removeprefix("matte_sheet")) * 50)
        elif name.startswith("vs_matte"):
            assert (w, h) == (72, int(name.removeprefix("vs_matte")) * 50)
        else:
            assert (w, h) == (304, 56)
    assert images["mb_matte"].getchannel("A").tobytes() == images["mb_matte_down"].getchannel("A").tobytes()
    assert images["lk_card_matte"].tobytes() == images["mb_matte"].tobytes()
    assert len(set(m.lock_icon_names())) == 9
    assert m.pane(7, 9, 0).getchannel("A").getextrema() == (255, 255)
    for geometry in ((0, 56, 18), (304, 0, 18), (304, 56, -1), (304, 56, 29)):
        try:
            m.pane(*geometry)
        except ValueError:
            pass
        else:
            raise AssertionError(geometry)
    for surface in (m.BACKGROUND, m.SURFACE, m.PRESSED):
        for ink in (m.PRIMARY, m.SECONDARY, m.ACCENT, m.DESTRUCTIVE):
            assert contrast(ink, surface) >= 4.5, (ink, surface)
    assert contrast(m.BACKGROUND, m.ACCENT) >= 4.5
    for name in ('mb_matte', 'mb_matte_down', 'matte_sheet1', 'vs_matte1'):
        im = images[name]
        center = (im.width // 2, im.height // 2)
        for bg in ('black', 'tinted', 'light'):
            for ac in palette.ACCENTS:
                mapped = palette.render_image(name, im, bg, ac)
                plate = mapped.getpixel(center)
                assert plate[3] == 255 and mapped.getchannel('A').tobytes() == im.getchannel('A').tobytes()
                inks = ((22, 22, 22), (66, 66, 71)) if bg == 'light' else (m.PRIMARY, m.SECONDARY)
                assert all(contrast(ink, plate[:3]) >= 4.5 for ink in inks), (name, bg, ac, plate)
                progress = palette.matte_progress_ink(bg, ac)
                assert contrast(progress[:3], plate[:3]) >= 3, (name, bg, ac, progress, plate)
    print("PASS: 18 Matte panes, exact alpha masks, RGB edges, PNG round trips and palette contrast")


if __name__ == "__main__":
    main()
