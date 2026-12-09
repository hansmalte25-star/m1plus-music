"""Native 28x14 battery faces for HWT-3; no runtime rasterization.

Three-dot geometry follows Lucide v0.456.0 battery-full (ISC license;
see assets/icons/lucide/LICENSE).
The proportional face follows the approved issue #2 geometry. Both are
uniformly scaled, with only transparent viewBox margins cropped.
"""
from functools import lru_cache
from math import hypot
from PIL import Image, ImageDraw, ImageFilter
import battery_art

SIZE = battery_art.STATUS.canvas
SS = 8
NORMAL, LOW, CHARGE = (174, 182, 197), (239, 133, 133), (166, 221, 200)
LABELS = ("Solid Battery", "Three-dot Battery", "Proportional Fill Battery")


def check(pct):
    if type(pct) is not int or not 0 <= pct <= 100:
        raise ValueError("battery capacity must be an integer in 0..100")


def dots(pct):
    check(pct)
    return (pct > 0) + (pct > 33) + (pct > 66)


def color(pct, charging):
    check(pct)
    return CHARGE if charging else LOW if pct < 20 else NORMAL


def fill_width(pct):
    check(pct)
    return 29 * pct / 100


def asset_name(style, pct, charging=False):
    check(pct)
    if style not in (1, 2):
        raise ValueError("not an advanced battery style")
    state = "c" if charging else "l" if pct < 20 else "n"
    return f"ab_{style}_{state}_{dots(pct) if style == 1 else pct}"


def _rounded(x, y, bx, by, w, h, r):
    # Signed distance to a rounded rectangle. Clamp the radius for tiny fills.
    r = min(r, w / 2, h / 2)
    dx, dy = abs(x - bx - w / 2) - w / 2 + r, abs(y - by - h / 2) - h / 2 + r
    return hypot(max(dx, 0), max(dy, 0)) + min(max(dx, dy), 0) - r


def _mark(x, y, at):
    return hypot(x - at, y - min(13, max(11, y))) <= 1


def _sample(style, predicate):
    w, h = SIZE
    vw, vh = (24, 12) if style == 1 else (42, 22)
    scale = min(w / vw, h / vh)
    # Three-dot ink spans y=6..18; keep the original 24x24 coordinates.
    cx, cy = (12, 12) if style == 1 else (21, 11)
    mask = Image.new("L", SIZE)
    vals = []
    for py in range(h):
        for px in range(w):
            hits = sum(predicate(cx + (px + (sx + .5) / SS - w / 2) / scale,
                                 cy + (py + (sy + .5) / SS - h / 2) / scale)
                       for sy in range(SS) for sx in range(SS))
            vals.append((hits * 255 + SS * SS // 2) // (SS * SS))
    mask.putdata(vals)
    return mask


@lru_cache(maxsize=4)
def _dot_mask(count):
    return _sample(1, lambda x, y: abs(_rounded(x, y, 2, 7, 16, 10, 2)) <= 1
                   or _mark(x, y, 22) or any(_mark(x, y, a) for a in (6, 10, 14)[:count]))


@lru_cache(maxsize=1)
def _fill_rim():
    return _sample(2, lambda x, y: abs(_rounded(x, y, 1, 3, 35, 16, 4)) <= .85
                   or _rounded(x, y, 38, 8, 3, 6, 1) <= 0)


@lru_cache(maxsize=101)
def _fill_mask(pct):
    width = fill_width(pct)
    # Intersect two fixed-radius ends so the first few pixels grow monotonically.
    # For widths >= 3 viewBox units this is the exact rounded rectangle.
    return (_sample(2, lambda x, y: max(_rounded(x, y, 4, 6, 29, 10, 1.5),
                                         _rounded(x, y, -25, 6, 29 + width, 10, 1.5)) <= 0)
            if width else Image.new("L", SIZE))


def _paint(mask, rgb):
    im = Image.new("RGBA", SIZE, rgb + (0,))
    im.putalpha(mask)
    return im


@lru_cache(maxsize=1)
def _bolt():
    w, h = SIZE
    core = Image.new("L", (w * SS, h * SS))
    # The approved fill interior is 29x10 viewBox units. Use a 7x7 px bolt
    # centred over the body, with a thin dark keyline for white-on-mint.
    ImageDraw.Draw(core).polygon([(round((9 + 7 * x) * SS), round((3.5 + 7 * y) * SS))
                                  for x, y in battery_art.BOLT], fill=255)
    im = _paint(core.filter(ImageFilter.MaxFilter(5)).reduce(SS), (38, 42, 49))
    im.alpha_composite(_paint(core.reduce(SS), battery_art.WHITE))
    return im


def render(style, pct, charging=False):
    """Return a fresh RGBA face. Invalid input is rejected, never invented."""
    check(pct)
    rgb = color(pct, charging)
    if style == 1:
        return _paint(_dot_mask(dots(pct)), rgb)
    if style != 2:
        raise ValueError("not an advanced battery style")
    im = _paint(_fill_rim(), rgb)
    im.alpha_composite(_paint(_fill_mask(pct), rgb))
    if charging:
        # Shared bolt silhouette, scaled to stay entirely inside the outline.
        im.alpha_composite(_bolt())
    return im


def legacy_preview(pct=86):
    """Compose the existing rim, grey interior and white progress at 1:1."""
    check(pct)
    im = Image.new("RGBA", SIZE)
    x, y, w, h = battery_art.STATUS.fill
    d = ImageDraw.Draw(im)
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=battery_art.GREY)
    n = round(w * pct / 100)
    if n:
        d.rectangle((x, y, x + n - 1, y + h - 1), fill=battery_art.WHITE)
    im.alpha_composite(battery_art.render(battery_art.STATUS, "normal"))
    return im


def assets():
    """Only unique faces: the dot masks are shared across capacity buckets."""
    result = {"ab_legacy_preview": legacy_preview()}
    for style in (1, 2):
        for charging in (False, True):
            for pct in range(101):
                name = asset_name(style, pct, charging)
                if name not in result:
                    result[name] = render(style, pct, charging)
    return result


def asset_names():
    return sorted({"ab_legacy_preview"} | {asset_name(s, p, c) for s in (1, 2)
                  for p in range(101) for c in (False, True)})


def preview_name(style):
    return "ab_legacy_preview" if style == 0 else asset_name(style, 86)
