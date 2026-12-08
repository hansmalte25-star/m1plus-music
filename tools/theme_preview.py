from PIL import Image, ImageDraw, ImageFont


def preview(pane, frosted=False):
    """Native 128 x 100 opaque thumbnail; pane is the firmware renderer."""
    bg = (18, 18, 20) if frosted else (23, 25, 30)
    ink = (255, 255, 255)
    muted = (174, 182, 197)
    accent = ink if frosted else (166, 221, 200)
    im = Image.new('RGBA', (128, 100), bg + (255,))
    d = ImageDraw.Draw(im)
    d.text((8, 4), 'Library', fill=ink, font=ImageFont.load_default())
    for x in (8, 68):
        im.alpha_composite(pane(52, 48, 8), (x, 20))
        d.rounded_rectangle((x+5, 25, x+46, 46), 4, fill=(76, 101, 100) if x==8 else (112, 88, 110))
        d.line((x+6, 53, x+35, 53), fill=ink, width=2)
        d.line((x+6, 59, x+25, 59), fill=muted, width=1)
    im.alpha_composite(pane(112, 22, 8), (8, 73))
    d.rounded_rectangle((13, 77, 26, 90), 3, fill=(76, 101, 100))
    d.line((32, 80, 72, 80), fill=ink, width=2)
    d.line((32, 87, 62, 87), fill=accent, width=2)
    d.polygon([(100, 79), (100, 89), (108, 84)], fill=ink)
    return im
