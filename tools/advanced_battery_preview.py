"""Generate host-only comparison sheets from actual assets and picker widgets."""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import advanced_battery_art as A
import awtk_ui as W
import mod_icons as M
import pod_pages as P
import pod_ui as U
import palette

ROOT = Path(__file__).resolve().parents[1]
FONT = ROOT / "assets/fonts/Inter-m1plus.ttf"
LEVELS = (0, 1, 5, 10, 15, 19, 20, 25, 33, 34, 50, 66, 67, 75, 86, 99, 100)


def font(n):
    return ImageFont.truetype(str(FONT), n)


def sheet(out):
    art = A.assets()
    im = Image.new("RGBA", (560, 92 + len(LEVELS) * 28), "#17191e")
    d = ImageDraw.Draw(im)
    d.text((16, 12), "HOST RENDER / 28 x 14 native pixels", font=font(18), fill="white")
    for x, name in ((96, "Three-dot"), (208, "Charging"), (320, "Proportional"), (448, "Charging")):
        d.text((x, 54), name, font=font(13), fill="#aeb6c5")
    for i, p in enumerate(LEVELS):
        y = 81 + i * 28
        d.text((16, y + 7), f"{p}%", font=font(13), fill="#aeb6c5", anchor="lm")
        for x, s, c in ((122, 1, False), (234, 1, True), (352, 2, False), (474, 2, True)):
            im.alpha_composite(art[A.asset_name(s, p, c)], (x, y))
    im.convert("RGB").save(out / "advanced-battery-native.png")
    im.resize((im.width * 2, im.height * 2), Image.Resampling.NEAREST).convert("RGB").save(out / "advanced-battery-detail.png")


def picker(out):
    art = A.assets()
    tree = W.parse(W.serialize(U.build_page(P.BATSTYLE_PAGE)))
    check = Image.open(Path(M.PNG) / "pod_check.png").convert("RGBA")
    canvas = Image.new("RGBA", (660, 540), "#111318")
    d = ImageDraw.Draw(canvas)
    d.text((10, 8), "HOST RENDER / native AWTK row geometry / not device screenshot", font=font(16), fill="white")
    for x, name, bg, surface, accent in ((5, "Matte", "#17191e", "#262a31", "teal"), (335, "Frosted", "#111111", "#292929", "neutral")):
        d.text((x + 10, 32), name, font=font(14), fill="#aeb6c5")
        screen = Image.new("RGBA", (320, 480), bg)
        q = ImageDraw.Draw(screen)
        q.rectangle((0, 0, 319, 29), fill="#000000")
        q.text((143, 15), "12:59 PM", font=font(13), anchor="mm", fill="white")
        q.text((279, 15), "86%", font=font(12), anchor="rm", fill="#aeb6c5")
        screen.alpha_composite(art[A.preview_name(1)], (282, 8))
        q.text((15, 55), "‹", font=font(26), fill="white", anchor="lm")
        q.text((160, 55), "Battery style", font=font(19), fill="white", anchor="mm")
        for i in range(3):
            row = tree.find(f"pod_row{i}")
            label, pct, image, ck = row.children
            y = 80 + row.y
            q.rounded_rectangle((10, y, row.w - 10, y + row.h - 1), radius=12, fill=surface)
            q.text((label.x + 2, y + label.y + label.h / 2), label.get("tr_text"), font=font(19), fill="white", anchor="lm")
            q.text((pct.x + pct.w, y + pct.y + pct.h / 2), pct.get("text"), font=font(15), fill="#aeb6c5", anchor="rm")
            screen.alpha_composite(art[image.get("image")], (image.x, y + image.y))
            if i == 1:
                screen.alpha_composite(palette.render_image("pod_check", check, "black", accent), (ck.x, y + ck.y))
        canvas.alpha_composite(screen, (x, 55))
    canvas.convert("RGB").save(out / "advanced-battery-picker-host.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    sheet(args.output)
    picker(args.output)


if __name__ == "__main__":
    main()
