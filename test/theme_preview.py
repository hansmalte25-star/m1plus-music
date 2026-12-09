#!/usr/bin/env python3
"""Thumbnail and asset registration checks; pass --font with built default.ttf."""
import argparse
import shutil
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import matte_assets as matte
import mod_icons as icons
from mod_font import FONT
import theme_preview as theme


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", required=True, type=Path)
    font = parser.parse_args().font
    calls = []

    def glass(w, h, r):
        calls.append((w, h, r))
        return icons.glass_image(w, h, r)

    images = theme.assets(font, glass_renderer=glass)
    assert tuple(images) == theme.NAMES
    assert calls == [(52, 48, 8), (52, 48, 8), (112, 22, 11)]
    again = theme.assets(font)
    for name, image in images.items():
        assert image.mode == "RGBA" and image.size == (128, 100)
        assert image.getchannel("A").getextrema() == (255, 255)
        assert image.tobytes() == again[name].tobytes()
        assert any(lo != hi for lo, hi in image.crop((8, 4, 60, 19)).getextrema()[:3])
    m, f = (images[name] for name in theme.NAMES)
    assert m.tobytes() != f.tobytes()
    assert m.getpixel((0, 0)) == matte.BACKGROUND + (255,)
    assert m.getpixel((32, 48)) == matte.SURFACE + (255,)
    assert m.getpixel((85, 84)) == matte.SURFACE + (255,)
    assert m.getpixel((45, 87)) == matte.ACCENT + (255,)
    assert m.getpixel((23, 59)) == matte.SECONDARY + (255,)
    assert f.getpixel((0, 0)) == (18, 18, 20, 255)
    for w, h, radius, origin, sample in (
        (52, 48, 8, (8, 20), (32, 48)),
        (112, 22, 11, (8, 73), (85, 84)),
    ):
        glass_pane = icons.glass_image(w, h, radius)
        expected = Image.alpha_composite(Image.new("RGBA", (w, h), (18, 18, 20, 255)), glass_pane)
        assert f.getpixel(sample) == expected.getpixel((sample[0] - origin[0], sample[1] - origin[1]))
    assert f.getpixel((45, 87)) == matte.PRIMARY + (255,)
    print("PASS: both native thumbnails, palette, font ink, deterministic pixels and original glass renderer")

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        dest = root / icons.IMG
        dest.mkdir(parents=True)
        font_dest = root / FONT
        font_dest.parent.mkdir(parents=True)
        shutil.copyfile(font, font_dest)
        legacy = Path(icons.PNG) / "mb_glass.png"
        shutil.copyfile(legacy, dest / legacy.name)
        for name in matte.LOCK_ICONS:
            shutil.copyfile(Path(icons.PNG) / (name + ".png"), dest / (name + ".png"))
        icons.add_matte_icons(root)
        names = matte.asset_names() + matte.lock_icon_names() + list(theme.NAMES)
        assert len(names) == len(set(names)) == 29
        assert {p.stem for p in dest.glob("*.png")} == set(names) | {"mb_glass", *matte.LOCK_ICONS}
        for original, alias in zip(matte.LOCK_ICONS, matte.lock_icon_names()):
            assert (dest / (alias + ".png")).read_bytes() == (Path(icons.PNG) / (original + ".png")).read_bytes()
            assert (dest / (original + ".png")).read_bytes() == (Path(icons.PNG) / (original + ".png")).read_bytes()
        allowed = icons.added_rels()
        for name in names:
            path = dest / (name + ".png")
            assert allowed.count(str(path.relative_to(root / "rootfs"))) == 1
            assert path.stat().st_mode & 0o777 == icons.IMG_MODE
            assert int(path.stat().st_mtime) == icons.IMG_MTIME
            with Image.open(path) as im:
                im.verify()
        for name, expected in images.items():
            with Image.open(dest / (name + ".png")) as im:
                assert im.tobytes() == expected.tobytes()
        assert (dest / legacy.name).read_bytes() == legacy.read_bytes()
        try:
            icons.add_matte_icons(root)
        except AssertionError as exc:
            assert "already in the tree" in str(exc)
        else:
            raise AssertionError("existing assets must not be overwritten")
    print("PASS: 29 packaged resources (including nine exact lock glyph aliases), unique allow-list paths, PNG decode, mode/mtime, collision guard and unchanged Frosted asset")


if __name__ == "__main__":
    main()
