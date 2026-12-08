#!/usr/bin/env python3
"""The release sheet (out/preview/release-preview.png, gitignored): PIL mock-up of the release's screens (docs/ui.md), drawn by the look
previews from one finished tree. Approximate, not AWTK; sample data.

  Home pages 1 and 3 (Tabler icons, the M1+ Music icon) + status bar     preview_icons.home
  M1+ Music menu as Home (no top bar), Settings page, Shuffle page       preview_icons.pod_page (the tree's own ui files)
  artist Cover Flow, and the landscape Cover Flow (480 x 320, as the user sees it)   preview_cover
  Albums: the grid and the list mode of ui/m1plus_albums.bin, with the mode toggle    preview_icons.albums_grid / albums_list
  lock screen over the default wallpaper, unified battery (playing, idle + charging)   preview_lockscreen
  pull-down (the tree's dropdown_dialog.bin, real captions) and the toggle / slider art   controls()
  status bar / lock screen battery at 8x         preview_battery
  and beside it in out/preview/: the Settings sheets, accent, Navidrome, Battery History, split, lock and recent-album panels (main() runs each preview_*.py)

Usage: uv run python -I tools/preview/preview.py WORKDIR [OUT.png]     (default out/preview/release-preview.png, gitignored)
       uv run python -I tools/preview/preview.py --build latest|DIR   (a dev build's tree, sheet in its previews/; `make preview`)
"""
import argparse, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import build, workflow, preview_icons as PI, preview_settings as PS
import pod_pages
P = pod_pages

from awtk_ui import RAW

def run(script, *args):
    subprocess.run([sys.executable, '-I', os.path.join(HERE, script), *args], check=True, stdout=subprocess.DEVNULL)

def controls(s, work, bg=(0, 0, 0, 255), ink=lambda c: c, page=0, kind=0, sample=None):
    """The pull-down (page 2: the cards instead of the tiles and the brightness card; the page dots on both) laid out from the tree's ui/dialog/dropdown_dialog.bin (tile images in a sample state,
    captions word-wrapped with mod_pulldown's model), then the toggle and slider images at 1:1. kind (page 2): 0 music, 1 a podcast episode, 2 an audiobook part (Now Playing's spoken-audio controls), 3 a radio station (LIVE divider, one Stop button, no star). sample (page 2): {'texts': (title, artist), 'clock': (elapsed, remaining, fraction played), 'cover': (top rgb, bottom rgb), 'art': a cover image} instead of the built-in ones."""
    import awtk_ui, mod_pulldown as MP
    from awtk_text import Ttf
    raw = os.path.join(work, RAW)
    root = awtk_ui.parse(open(os.path.join(raw, 'ui/dialog/dropdown_dialog.bin'), 'rb').read())
    ttf = Ttf(os.path.join(work, MP.FONT)); en = MP.strings(os.path.join(raw, 'strings/en_US.bin'), MP.TILE_KEYS)
    im = Image.new('RGBA', (320, 640), bg); d = ImageDraw.Draw(im)   # (bg, ink: tools/preview/preview_accent.py draws it through the palette model)
    PI.asset_bar(s, root.find('view_sysbar'), im)
    tiles = {'img_wifiswitch': ('drop_wifiopen', 'label_wifi', 'wifiset_wifi'), 'img_btswitch': ('drop_bt', 'label_bt', 'wifiset_bt'),
             'img_keylockswitch': ('drop_keylock', 'label_lock', 'system_keylock'), 'img_gainswitch': ('drop_highgain', 'label_gain', 'gain_high'),
             'img_usbmode': ('drop_usbaudio', 'label_usbmode', 'usbmode_audio'), 'img_outputswitch': ('drop_po', 'label_outputway', 'sset_outputway'),
             'img_playset': ('drop_playset', 'label_playset', 'playset'), 'img_sysset': ('drop_sysset', 'label_sysset', 'sysset')}
    sw = root.find('view_switchs')
    grab = root.find('pod_grabber')   # (the panel itself is black at 92 %, drawn here as black; the discs sit on it)
    if page:   # page 2: the container's placeholder cards, and the Now Playing card (sample data: a track at 1:47 of 3:13, a favourite, playing)
        box = root.find('pod_cc2')
        kids = {c.name: c for c in box.children}
        for c in box.children:
            if c.type in ('view', 'button'):
                ImageDraw.Draw(im).rounded_rectangle((box.x + c.x, box.y + c.y, box.x + c.x + c.w - 1, box.y + c.y + c.h - 1), int(c.get('style:normal:round_radius')), fill=ink((0x1C, 0x1C, 0x1E)))
        cover_tones = (sample or {}).get('cover', ((70, 110, 190), (20, 30, 70)))
        cover = Image.new('RGBA', (96, 96))
        for yy in range(96):
            k = yy / 95; cover.paste(tuple(int(a + (b - a) * k) for a, b in zip(*cover_tones)) + (255,), (0, yy, 96, yy + 1))
        if (sample or {}).get('art'): cover = sample['art'].convert('RGBA').resize((96, 96), Image.LANCZOS)
        mask = Image.new('L', (96 * 4, 96 * 4), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, 96 * 4 - 1, 96 * 4 - 1), 8 * 4, fill=255); cover.putalpha(mask.resize((96, 96), Image.LANCZOS))
        im.alpha_composite(cover, (box.x + 12, box.y + 12))
        sample = sample or {}
        texts = sample.get('texts') or (('Blue in Green', 'Miles Davis'), ('The Long Game, Part 2', 'Hardcore History'), ('Moby-Dick', 'Chapter 3: The Spouter-Inn'), ('Radio Paradise', 'Mellow Mix'))[kind]
        elapsed, remain, frac = sample.get('clock', ('1:47', '-1:26', 107 / 193))
        for n, text in (('pod_cc2_title', texts[0]), ('pod_cc2_artist', texts[1])) + (() if kind == 3 else (('pod_cc2_elapsed', elapsed), ('pod_cc2_remain', remain))):
            c = kids[n]; px = int(c.get('style:normal:font_size')); rgb = tuple(int(c.get('style:normal:text_color')[i:i + 2], 16) for i in (1, 3, 5)); text = s.clip(text, px, c.w)
            s.text(im, box.x + c.x + (c.w if c.get('style:normal:text_align_h') == 'right' else 0), box.y + c.y + c.h / 2, text, px, ink(rgb), anchor='r' if c.get('style:normal:text_align_h') == 'right' else 'l')
        fav = (('pod_cc2_fav', 'drop_cc_fav_on'),) if not kind else ()   # an episode, a part and a station have no star
        skips = () if kind == 3 else (('pod_cc2_prev', ('drop_cc_prev', 'drop_cc_back15', 'drop_cc_back15')[kind]), ('pod_cc2_next', ('drop_cc_next', 'drop_cc_fwd30', 'drop_cc_fwd30')[kind]))
        for n, image in fav + skips + (('pod_cc2_play', 'drop_cc_stop' if kind == 3 else 'drop_cc_pause'),):
            im.alpha_composite(s.img(image), (box.x + kids[n].x, box.y + kids[n].y))
        lower = (('drop_cc_pm_shuffle', 'drop_cc_upnext', 'drop_cc_artist', 'drop_cc_album', 'drop_cc_eq_on'), ('drop_cc_podhome', 'drop_cc_queue', 'drop_cc_notes', 'drop_cc_nextep', 'drop_cc_speed_on'),
                 ('drop_cc_bkhome', 'drop_cc_queue', 'drop_cc_notes', 'drop_cc_nextep', 'drop_cc_speed'),
                 ('drop_cc_rd_my', 'drop_cc_rd_recent', 'drop_cc_rd_info', 'drop_cc_rd_search', 'drop_cc_station_on'))[kind]
        for n, image in tuple(zip(('pod_cc2_playmode', 'pod_cc2_upnext', 'pod_cc2_artistgo', 'pod_cc2_albumgo', 'pod_cc2_eqdisc'), lower)) + (('pod_cc2_sleepdisc', 'drop_cc_sleep_on'),):
            im.alpha_composite(s.img(image), (box.x + kids[n].x, box.y + kids[n].y))   # the lower cards: Shuffle on, the Equalizer (an episode's Speed 1.5x lit, a part's 1x) and a sleep timer lit (sample data)
        for n, text in (('pod_cc2_eqtitle', ('Equalizer', 'Speed', 'Speed', 'Station')[kind]), ('pod_cc2_eqsub', ('AutoEq', '1.5\u00d7', '1\u00d7', 'Saved')[kind]), ('pod_cc2_sleeptitle', 'Sleep'), ('pod_cc2_sleepsub', '25m left')):
            c = kids[n]; px = int(c.get('style:normal:font_size')); rgb = tuple(int(c.get('style:normal:text_color')[i:i + 2], 16) for i in (1, 3, 5))
            s.text(im, box.x + c.x, box.y + c.y + c.h / 2, s.clip(text, px, c.w), px, ink(rgb), anchor='l')
        if kind == 3:   # LIVE in the bar's place: the two capsules and the word
            for n in ('pod_cc2_live_l', 'pod_cc2_live_r'): im.alpha_composite(s.img(kids[n].get('image')), (box.x + kids[n].x, box.y + kids[n].y))
            c = kids['pod_cc2_live']; px = int(c.get('style:normal:font_size')); s.text(im, box.x + c.x + c.w / 2, box.y + c.y + c.h / 2, 'LIVE', px, ink((255, 255, 255)), anchor='m')
        else:
            d.rounded_rectangle((130, 134, 297, 138), 2, fill=ink((0x48, 0x48, 0x4A))); d.rounded_rectangle((130, 134, 130 + int(168 * frac) - 1, 138), 2, fill=ink((0xF2, 0xF2, 0xF2)))
        im.alpha_composite(s.img(grab.get('image')), (grab.x, grab.y))
    else:
        for name, (img, label, key) in tiles.items():
            w, lb = root.find(name), root.find(label)
            im.alpha_composite(s.img(img), (w.x, sw.y + w.y))
            px = int(lb.get('style:normal:font_size'))
            for i, line in enumerate(MP.wrap(ttf, en[key], px, lb.w)):   # top aligned: from the top margin, rows font + spacer apart (left and right margins 0)
                s.text(im, lb.x + lb.w / 2, sw.y + lb.y + MP.CAP_MT + i * (px + MP.CAP_SPACER) + px / 2, line, px, ink((0xB0, 0xB0, 0xB0)), anchor='m')
        im.alpha_composite(s.img(grab.get('image')), (grab.x, grab.y))
        bl = root.find('view_backlight')   # the brightness card (flat, radius 26) with the stock widgets in it, the slider at 60 %
        ImageDraw.Draw(im).rounded_rectangle((bl.x, bl.y, bl.x + bl.w - 1, bl.y + bl.h - 1), int(bl.get('style:normal:round_radius')), fill=ink((0x1C, 0x1C, 0x1E)))
        PS.draw_brightness(im, bl, bl.y, s.img, 60, card=False)
    for i in range(2):   # the page dots
        dw = root.find(f'pod_cc2_dot{i}')
        im.alpha_composite(s.img('drop_dot_on' if i == page else 'drop_dot_off'), (dw.x, dw.y))
    y = 340 + 18
    # toggles: on / off / the two-state words
    x = 14
    for n in ('sset_on', 'sset_off', 'pset_dual', 'pset_high'):
        im.alpha_composite(s.img(n), (x, y)); x += 74
    y += 40
    # Now Playing's progress line for comparison, the volume bar, the waveform volume, brightness and balance
    d.rectangle((12, y + 6, 12 + 295, y + 9), fill=ink((0x1C, 0x1C, 0x1E))); d.rectangle((12, y + 6, 12 + 170, y + 9), fill=ink((0xEE, 0xEE, 0xEC)))
    y += 22
    im.alpha_composite(s.img('volume_bg'), (40, y)); im.alpha_composite(s.img('volume_fg').crop((0, 0, 150, 8)), (40, y)); y += 20
    wb, wf = s.img('vol_progressbak'), s.img('vol_progress')
    im.alpha_composite(wb.crop((0, 0, 281, 60)), (20, y)); im.alpha_composite(wf.crop((0, 0, 170, 60)), (20, y)); y += 66
    im.alpha_composite(s.img('other_progressback'), (40, y)); im.alpha_composite(s.img('other_progress').crop((0, 0, 150, 36)), (40, y))
    im.alpha_composite(s.img('light_dot'), (40 + 150 - 29, y - 11)); im.alpha_composite(s.img('balance_dot'), (250, y - 10))
    return im.crop((0, 0, 320, y + 62))

AR_SAMPLE = {   # the page's sample rows in display order: name -> (the section letters follow the payload's rule: a leading "The " dropped, a digit or symbol "#")
    'artists': ['10cc', 'ABBA', 'Adele', 'Arctic Monkeys', 'The Beatles', 'Bill Withers', 'Björk', 'Bob Dylan', 'Carole King', 'Coldplay', 'Daft Punk', 'David Bowie', 'Eagles',
                'Fleetwood Mac', 'Frank Sinatra', 'Kate Bush', 'Miles Davis', 'Nina Simone', 'Pink Floyd', 'Queen', 'Radiohead', 'The Rolling Stones', 'Steely Dan', 'Talking Heads',
                'Unknown Artist'],
    'album': ['Adele', 'Miles Davis', 'Nina Simone', 'Pink Floyd', 'Various Artists'],
    'Genres': ['Alternative', 'Blues', 'Classical', 'Electronic', 'Jazz', 'Pop', 'Rock', 'Unknown Genre'],
    'Composers': ['Bach', 'Beethoven', 'Chopin', 'Mozart', 'Unknown Composer'],
}


def artists_page(s, album_artist=False, other=None, scroll=0, touched=None, to=None, rev=False, card=False):
    """The Artists page as patch/artists.c paints it (docs/modules/artists.md, the Songs page's manner: tools/preview/preview_songs.py's headers, pinned header, rail and bubble): the
    large title (collapsing into the navbar's small one), the sections' letters, 52 px rows (the name 21 px white at x 24, the chevron, a hairline from the text), the rail.
    The navbar is the asset's (the "..." and Now Playing) with the title the payload sets for artist_type. other: 'Genres' or 'Composers', the same
    page on that class: its title, the stock order's sections. rev: the Name order Z-A (the sorted rows and sections mirrored, "#" last, the Unknown row last). card: the "..." card open
    (Search Artists, the Show group and Name on Artists; Name alone on the others), Name's direction line from rev."""
    import preview_songs as PS
    O_ = PS.O
    names = AR_SAMPLE[other or ('album' if album_artist else 'artists')]
    if rev: names = [n for n in names if not n.startswith('Unknown')][::-1] + [n for n in names if n.startswith('Unknown')]
    title = other or ('Album Artists' if album_artist else 'Artists')
    top, row, hdr = O_['SG_TITLE_H'], 52, O_['SG_HDR_H']
    def letter(n):
        n = n[4:] if n[:4].lower() == 'the ' and n[4:] else n
        return n[0].upper() if n[0].isascii() and n[0].isalpha() else '#'
    rows, secs, y, last = [], [], top, None   # the Unknown row stays with the section before it (patch/artists.c ar_sections)
    for i, n in enumerate(names):
        c = last if n.startswith('Unknown') and last else letter(n)
        if c != last: secs.append((c, y)); y += hdr; last = c
        rows.append((n, y)); y += row
    end = y + 12
    tall = Image.new('RGBA', (320, end), (0, 0, 0, 255)); d = ImageDraw.Draw(tall)
    s.text(tall, O_['SG_TITLE_X'], O_['SG_TITLE_H'] / 2, PS.fit(s, PS.tr(s, title), 32, O_['SG_TITLE_W']), 32)
    for c, hy in secs: PS.header(s, tall, c, hy)
    chev = Image.new('RGBA', (10, 16), (0, 0, 0, 0))   # the payload's chevron (ar_make_chevron): a 2 px stroke, 4 x 4 samples a pixel, #8A8A8A
    def seg2(px, py, ax, ay, bx, by):
        dx, dy = bx - ax, by - ay; n = (px - ax) * dx + (py - ay) * dy; dd = dx * dx + dy * dy
        if n <= 0: return (px - ax) ** 2 + (py - ay) ** 2
        if n >= dd: return (px - bx) ** 2 + (py - by) ** 2
        cr = (px - ax) * dy - (py - ay) * dx
        return cr * cr // dd
    for yy in range(16):
        for xx in range(10):
            hit = sum(1 for i in range(4) for j in range(4)
                      if min(seg2(xx * 8 + 2 * j + 1, yy * 8 + 2 * i + 1, 14, 14, 68, 64), seg2(xx * 8 + 2 * j + 1, yy * 8 + 2 * i + 1, 68, 64, 14, 114)) <= 64)
            chev.putpixel((xx, yy), (0x8A, 0x8A, 0x8A, hit * 255 // 16))
    for n, ry in rows:
        d.rectangle((24, ry + row - 1, O_['LIST_HAIR_END'] - O_['SG_RAIL_INSET'] - 1, ry + row - 1), fill=PS.HAIR)   # the rail is shown: everything moves left by SG_RAIL_INSET (patch/azlist.c az_inset)
        s.text(tall, 24, ry + row / 2, s.clip(n, 20, O_['LIST_TEXT_X'] + O_['LIST_TEXT_W_CHEV'] - O_['SG_RAIL_INSET'] - 24), 20)
        tall.alpha_composite(chev, (O_['LIST_CHEV_X'] - O_['SG_RAIL_INSET'], ry + (row - 16) // 2))
    scroll = max(0, min(dict(secs)[to] if to else scroll, end - 400))   # to: the rail's jump, section `to`'s header at the window's top
    full = Image.new('RGBA', (320, 450), (0, 0, 0, 255))
    full.alpha_composite(tall.crop((0, scroll, 320, min(end, scroll + 400))), (0, 50))
    # the glass navbar (Back, then Search | "..." | Now Playing on Artists; "..." | Now Playing on Genres and Composers, whose card has no Search),
    # the small title once the large one has scrolled away
    PS.navbar(s, full, scroll, None, PS.tr(s, title), False, search=other is None)
    hs = [(hy, c) for c, hy in secs]
    cur = max((h for h in hs if h[0] <= scroll), default=None)   # the pinned header, pushed up by the next
    if cur:
        nxt = next((h for h in hs if h[0] > cur[0]), None)
        push = min(0, nxt[0] - scroll - hdr) if nxt else 0
        band = Image.new('RGBA', (320, hdr), (0, 0, 0, 255)); PS.header(s, band, cur[1], 0)
        if push < 0: ImageDraw.Draw(band).rectangle((0, 0, 60, hdr - 1), fill=(0, 0, 0))
        full.alpha_composite(band.crop((0, -push, 320, hdr)), (0, 50))
    # the toolbar of the page over the list: the glass fade is hidden at rest (patch/artists.c ar_title_update)
    PS.rail(s, full, [c for c, _ in secs], touched, 400)
    if touched:
        x, y0, r = (320 - PS.BUBBLE) // 2, 50 + (400 - PS.BUBBLE) // 2, 4
        mask = Image.new('L', (PS.BUBBLE * r, PS.BUBBLE * r), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, PS.BUBBLE * r - 1, PS.BUBBLE * r - 1), radius=14 * r, fill=255)
        inner = Image.new('L', (PS.BUBBLE * r, PS.BUBBLE * r), 0); ImageDraw.Draw(inner).rounded_rectangle((r, r, PS.BUBBLE * r - 1 - r, PS.BUBBLE * r - 1 - r), radius=13 * r, fill=255)
        full.paste(Image.new('RGBA', (PS.BUBBLE, PS.BUBBLE), (0x3A, 0x3A, 0x3A, 255)), (x, y0), mask.resize((PS.BUBBLE, PS.BUBBLE), Image.LANCZOS))
        full.paste(Image.new('RGBA', (PS.BUBBLE, PS.BUBBLE), (0x26, 0x26, 0x26, 255)), (x, y0), inner.resize((PS.BUBBLE, PS.BUBBLE), Image.LANCZOS))
        s.text(full, x + PS.BUBBLE / 2, y0 + PS.BUBBLE / 2, touched, 56, anchor='m')
    if card:   # the "..." card over the dimmed page (patch/viewsort.c, patch/artists.c): the sort row's direction line under Name
        full.alpha_composite(Image.new('RGBA', full.size, (0, 0, 0, 0x82)))
        name = ('Name', None, True, PS.tr(s, 'Z–A' if rev else 'A–Z'))
        if other: PI.view_card(s, full, [name], 'vs_glass1', ())
        else: PI.view_card(s, full, [('Search Artists', 'pod_ic_vssearch', False, None), ('Artists', 'pod_ic_vsartist', not album_artist, None),
                                     ('Album Artists', 'pod_ic_vsalbumartist', album_artist, None), name], 'vs_glass4', (1, 3))
    return full


def menu_page(s, data, home=False):
    """The menu as patch/menu.c arranges it for the saved list `data` (None: no file), 400 px under the navbar or the Home instance."""
    ids, _ = P.parse_menu_full(data)
    names = [f'pod_row{i}' for i in ids] + [f'pod_row{len(P.ITEMS)}']   # the shown items, then Extras (always shown, always last)
    return PI.pod_page(s, 'm1plus_menu', 9, home=home, order=names).convert('RGB')


def shelf_image(s, albums):
    """The Recently Played shelf of ui/m1plus_menu.bin (patch/recent.c) as it shows: the section header (the label pod_sh_head, 20 px white, its text 2 px in from the label),
    then up to SH_TILES cells of the Albums grid (patch/grid.c; geometry from offsets.inc GRID_*) row by row, 2 columns: the cover (rgb, None: the placeholder)
    GRID_COVER px square with GRID_R px rounded corners (drawn 4x and reduced), the album (18 px white) and the artist (15 px #AAAAAA) under it, cut with an ellipsis to the
    cover's width. ceil(albums / 2) rows of covers. tools/pod_ui.py's numbers."""
    import pod_ui as U
    k = 4
    rows = (len(albums[:U.SH_TILES]) + U.GRID_COLS - 1) // U.GRID_COLS
    im = Image.new('RGBA', (U.SH_W, U.SH_H(rows)), (0, 0, 0, 255))
    s.text(im, U.SH_HEAD_X + 2, U.SH_HEAD_TOP + U.SH_HEAD_H / 2, s.clip('Recently Played', U.SH_HEAD_PX, U.SH_HEAD_W - 4), U.SH_HEAD_PX)
    grey = tuple(int(U.SH_SUB_RGB[i:i + 2], 16) for i in (1, 3, 5))
    for i, (album, artist, rgb) in enumerate(albums[:U.SH_TILES]):
        x = U.GRID_MARGIN + i % U.GRID_COLS * (U.GRID_COVER + U.GRID_GAP)
        y = U.SH_TOP + i // U.GRID_COLS * U.GRID_PITCH
        art = PI.sample_cover(rgb, U.GRID_COVER)
        mask = Image.new('L', (U.GRID_COVER * k, U.GRID_COVER * k), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, U.GRID_COVER * k - 1, U.GRID_COVER * k - 1), radius=U.GRID_R * k, fill=255)
        art.putalpha(mask.resize((U.GRID_COVER, U.GRID_COVER), Image.LANCZOS))
        im.alpha_composite(art, (x, y))
        ty = y + U.GRID_COVER + U.GRID_TITLE_GAP
        s.text(im, x, ty + U.GRID_TITLE_H / 2, s.clip(album, U.SH_TITLE_PX, U.GRID_COVER), U.SH_TITLE_PX)
        s.text(im, x, ty + U.GRID_TITLE_H + U.GRID_SUB_H / 2, s.clip(artist, U.SH_SUB_PX, U.GRID_COVER), U.SH_SUB_PX, grey)
    return im

SHELF_ALBUMS = [('Kind of Blue', 'Miles Davis', (70, 110, 190)), ('Music Has the Right to Children', 'Boards of Canada', None), ('Homogenic', 'Björk', (190, 90, 120)),
                ('Dummy', 'Portishead', (150, 120, 70)), ('Kid A', 'Radiohead', (60, 140, 150)), ('Mezzanine', 'Massive Attack', (110, 90, 130))]

def shelf_scroll(s, shelf=None, daily=None):
    """minibar_page's scroll at the end of the Home list with these sections (the content less the 430 px view)."""
    import pod_ui as U
    parts = ([daily.height] if daily is not None else []) + ([shelf_image(s, *shelf).height] if shelf is not None else [])
    return (len(P.DEFAULT_MENU) + 1) * U.ROW_H + sum(parts) + U.MB_PAD - 430


def minibar_page(s, title, artist, rgb, playing=True, scroll=0, blur=True, shelf=None, daily=None, matte=False):
    """The menu as the Home instance with the mini player bar (patch/minibar.c) for a playing track: the list runs to the window bottom,
    scrolled by `scroll` px (the default menu is 6 rows and MB_PAD of padding: shorter than the 430 px, nothing to scroll), under the translucent glass pill
    (the tree's own mb_glass.png composited as the device blends it), the cover (rgb: its colour, None: the placeholder) with rounded
    corners, the title and artist cut to their boxes, the white bar glyphs. tools/pod_ui.py's numbers."""
    import pod_ui as U
    nrows = len(P.DEFAULT_MENU) + 1   # the default menu's rows and Extras
    base = menu_page(s, None, home=True).convert('RGBA')
    im = Image.new('RGBA', base.size, (0, 0, 0, 255))
    if shelf is None and daily is None:
        im.paste(base.crop((0, 10 + scroll, 320, 440)), (0, 10))
    else:   # the Recently Played shelf (shelf: (albums,)) follows the last row (Settings) in the list's content and scrolls with it; scroll=None: to the end.
        # daily: the Daily Mix section (tools/preview/preview_dailymix.py section_image, docs/modules/dailymix.md) between the rows and the shelf
        parts = ([daily] if daily is not None else []) + ([shelf_image(s, *shelf)] if shelf is not None else [])
        bottom = Image.new('RGBA', (320, sum(p.height for p in parts)), (0, 0, 0, 255))
        py = 0
        for p in parts: bottom.paste(p, (0, py)); py += p.height
        content = Image.new('RGBA', (320, nrows * U.ROW_H + bottom.height + U.MB_PAD + 430), (0, 0, 0, 255))
        content.paste(base.crop((0, 10, 320, 10 + nrows * U.ROW_H)), (0, 0)); content.paste(bottom, (0, nrows * U.ROW_H))
        if scroll is None: scroll = shelf_scroll(s, shelf, daily)
        im.paste(content.crop((0, scroll, 320, scroll + 430)), (0, 10))
    import preview_minibar
    art = PI.sample_cover(rgb, U.MB_ART)
    preview_minibar.draw(im, U.MB_X, U.MB_Y, s.img, lambda im_, x, cy, t, px, col=None: s.text(im_, x, cy, t, px, col) if col else s.text(im_, x, cy, t, px), s.clip, title, artist, art, playing, blur, matte=matte)   # shared with the lock screen's mini layout
    return im.convert('RGB')

def extras_page(s, data):
    """Extras: the items the saved list does not show, in the fixed grouped order (pod_pages.EXTRAS_ORDER)."""
    ids, off = P.parse_menu_full(data)
    return PI.pod_page(s, 'm1plus_extras', 9, order=extras_names(P.extras_display(ids, off)[0])).convert('RGB')

def extras_names(shown):
    """The widget names of pod_pages.extras_display's shown children (the section headers pod_hdr<group> and the rows), the shared model of patch/menu.c."""
    return [f'pod_hdr{key}' if kind == 'hdr' else f'pod_row{key}' for kind, key in shown]

def extrascfg_page(s, data):
    """Settings > Extras: the items the menu does not show, in the Extras order, a switch on when Extras lists the item."""
    ids, off = P.parse_menu_full(data)
    shown = P.extras_display(ids, off, cfg=True)[0]
    return PI.pod_page(s, 'm1plus_extrascfg', 9, order=extras_names(shown),
                       switches={f'pod_switch{key}': key not in off for kind, key in shown if kind == 'row'}).convert('RGB')

def mainmenu_page(s, data, first=0):
    """The Main Menu page: the shown items in order (an arrow on each but the first), then the hidden ones, switches as saved;
    first: the row the list is scrolled to (10: the last nine rows)."""
    ids, _ = P.parse_menu_full(data)
    order = ids + [i for i in range(len(P.ITEMS)) if i not in ids]
    return PI.pod_page(s, 'm1plus_mainmenu', 9, first=first, order=[f'pod_row{i}' for i in order],
                       switches={f'pod_switch{i}': i in ids for i in range(len(P.ITEMS))},
                       arrows={f'pod_up{i}' for i in ids[1:]}).convert('RGB')

def pulldown_page(s, data):
    """Settings > Appearance > Control Center: the shown tiles in order (an arrow on each but the first), then the hidden ones, switches as saved."""
    ids = P.parse_pulldown(data)
    order = ids + [i for i in range(len(P.PULLDOWN_TILES)) if i not in ids]
    return PI.pod_page(s, 'm1plus_pulldown', 8, order=[f'pod_row{i}' for i in order],
                       switches={f'pod_switch{i}': i in ids for i in range(len(P.PULLDOWN_TILES))},
                       arrows={f'pod_up{i}' for i in ids[1:]}).convert('RGB')

def shot_bars(work):
    """The status bar while a Screenshot is pending (the camera shown, Wi-Fi and a connected Bluetooth lit), with the 12 h and the 24 h
    clock, then the same bar as it is for the capture (the camera hidden), then with Battery Percentage on (100%, 87%, 5%, 87% with the
    camera too, and 87% with the Sleep Timer's moon), drawn from the tree's own system_bar.bin; 3x."""
    import preview_theme as PT
    t = PT.Tree(work)
    rows = []
    P, C, L = 'bar_power', 'bar_charge', 'bar_lowpower'
    # (clock, camera, percentage text (None: the setting off), fill level, battery picture, SyncLink lit); the last row also shows the Sleep Timer's moon
    cases = (('12:59 PM', True, None, 86, P, False), ('12:59', True, None, 86, P, False), ('12:59 PM', False, None, 86, P, False),
                                                ('12:59 PM', False, 100, 100, P, False), ('12:59', False, 87, 87, P, False), ('12:59 PM', False, 5, 5, P, False),
                                                ('12:59 PM', False, 63, 63, C, False), ('12:59 PM', False, 0, 0, L, False), ('12:59 PM', False, 100, 100, P, True),
                                                ('12:59 PM', True, 87, 87, P, True), ('12:59 PM', False, 87, 87, P, False))
    for i, (clock, shot, pct, fill, state, sync) in enumerate(cases):
        im = Image.new('RGBA', (320, PT.BAR), (0, 0, 0, 255))
        PT.status_bar(im, t, pct=fill, shot=shot, clock=clock, label=None if pct is None else f'{pct}%', state=state, synclink=sync, sleep=i == len(cases) - 1); rows.append(im)
    sheet = Image.new('RGB', (320, len(rows) * PT.BAR + 6 * (len(rows) - 1)), (0x2A, 0x2A, 0x2A))
    for i, im in enumerate(rows): sheet.paste(im.convert('RGB'), (0, i * (PT.BAR + 6)))
    return sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('work', nargs='?'); ap.add_argument('out', nargs='?')
    ap.add_argument('--build', help='dev artifact directory or latest')
    a = ap.parse_args()
    if bool(a.work) == bool(a.build): ap.error('give a tree path or --build, not both')
    if a.build:
        directory = workflow.build_dir(a.build)
        work = str(directory / 'tree'); record = workflow.validate_tree(work, current=False)
        out = a.out or str(directory / 'previews/sheet.png')
    else:
        work = a.work; record = workflow.validate_tree(work, current=False)
        out = a.out or os.path.join(build.ROOT, 'out/preview/release-preview.png')
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    raw = os.path.join(work, RAW)
    s = PI.Side(work, True); s.mark = lambda *a: None   # no C/K markers here
    PI.eq_bars(s).save(os.path.join(os.path.dirname(os.path.abspath(out)), 'eqmark.png'))   # the EQ mark: off, on, on with Line Out, the pull-down's bar
    PI.sleep_bars(s).save(os.path.join(os.path.dirname(os.path.abspath(out)), 'sleepbar.png'))   # the Sleep Timer icon: off, on, on with EQ and Line Out, the pull-down's bar
    PI.lineout_bars(s).save(os.path.join(os.path.dirname(os.path.abspath(out)), 'lineout.png'))   # the Line Out pill: bar off / on, then the pull-down's bar copies on
    run('preview_recent_albums.py', work, os.path.dirname(os.path.abspath(out)))   # recent-songs-view.png, recent-album-view.png: Recently Added's two views (docs/modules/recent-albums.md)
    run('preview_ndserver.py', work, os.path.dirname(os.path.abspath(out)))   # nd-server.png, nd-signin-*.png: the Navidrome Server page and its Sign In page (docs/modules/subsonic.md)
    run('preview_ndroot.py', work, os.path.dirname(os.path.abspath(out)))   # nd-root-*.png: the Subsonic root page (status glyphs, footer, collapse, the Search + "..." capsule and its card)
    run('preview_ndfolders.py', work, os.path.dirname(os.path.abspath(out)))   # nd-folders-*.png: the Subsonic Folders browser (docs/modules/subsonic.md)
    run('preview_batthist.py', work, os.path.join(os.path.dirname(os.path.abspath(out)), 'batthist.png'))   # batthist.png: Settings > Battery with Battery History off, empty and with a day of data (docs/modules/batthist.md)
    run('preview_split.py', work, os.path.dirname(os.path.abspath(out)))   # split-*.png: Settings > Library > Split Artists (the row, the page off and on; docs/modules/settings.md)
    run('preview_accent.py', work, os.path.dirname(os.path.abspath(out)))   # accent-black/picker/tinted/tints.png and uic2/: the Accent + Background palette (docs/modules/accent.md)
    with tempfile.TemporaryDirectory() as t:
        p = lambda n: os.path.join(t, n)
        run('preview_lockscreen.py', raw, p('lock.png'), f'release={raw}/ui/screensaver_page.bin',
            f'release={raw}/ui/screensaver_page.bin,idle,charging,pct=40', '--wallpaper', 'stock')
        outdir = os.path.dirname(os.path.abspath(out))   # lock-mini.png: the Lock Screen "Mini Player" layout (setting lockscreen-layout = 1): playing over the stock and a busy wallpaper, nothing queued
        run('preview_lockscreen.py', raw, os.path.join(outdir, 'lock-mini.png'), f'large={raw}/ui/screensaver_page.bin', f'mini={raw}/ui/screensaver_page.bin,mini',
            f'mini idle={raw}/ui/screensaver_page.bin,mini,idle', '--wallpaper', 'stock')
        run('preview_lockscreen.py', raw, os.path.join(outdir, 'lock-mini-busy.png'), f'mini={raw}/ui/screensaver_page.bin,mini', '--wallpaper', 'busy')
        run('preview_cover.py', work, p('cf.png'), p('land.png'))
        run('preview_battery.py', work, p('bat.png'))
        lock, cf, bat, land = (Image.open(p(n + '.png')).convert('RGB') for n in ('lock', 'cf', 'bat', 'land'))
    panel = lambda im, i, n: im.crop((i * im.width // n, 0, (i + 1) * im.width // n, im.height))
    home, home3 = PI.home(s, 0).convert('RGB'), PI.home(s, 2).convert('RGB')
    menu = menu_page(s, None, home=True)
    bar1 = minibar_page(s, 'Blue in Green (Remastered, Mono Version)', 'Miles Davis', (70, 110, 190), scroll=0)
    bar3 = minibar_page(s, 'Blue in Green (Remastered, Mono Version)', 'Miles Davis', (70, 110, 190), scroll=0, blur=False)
    bar2 = minibar_page(s, 'Gloomy Sunday', 'Billie Holiday', None, playing=False, scroll=0)
    bar_args = ('Blue in Green (Remastered, Mono Version)', 'Miles Davis', (70, 110, 190))
    sh6top = minibar_page(s, *bar_args, shelf=(SHELF_ALBUMS,), scroll=0)
    sh6 = minibar_page(s, *bar_args, shelf=(SHELF_ALBUMS,), scroll=None)
    sh5 = minibar_page(s, *bar_args, shelf=(SHELF_ALBUMS[:5],), scroll=None)
    sh3 = minibar_page(s, *bar_args, shelf=(SHELF_ALBUMS[:3],), scroll=None)
    sh1 = minibar_page(s, *bar_args, shelf=(SHELF_ALBUMS[:1],), scroll=None)
    for name, panel_im in (('shelf-home-top', sh6top), ('shelf-6-albums-end', sh6), ('shelf-5-albums-end', sh5), ('shelf-3-albums-end', sh3), ('shelf-1-album-end', sh1)):   # the panels alone, for tools/peek.py crops
        panel_im.save(os.path.join(os.path.dirname(os.path.abspath(out)), name + '.png'))
    sett = PS.draw_page(s, 'm1plus_settings').convert('RGB')
    homeset = PS.draw_page(s, 'm1plus_homeset').convert('RGB')
    cfset = PS.draw_page(s, 'm1plus_library').convert('RGB')
    shuf = PI.pod_page(s, 'm1plus_shuffle', 3).convert('RGB')
    ctl = controls(s, work).convert('RGB')
    bars, bars_same = PI.bars_compare(s); bars = bars.convert('RGB')
    custom = b'2301458j-6a\n'   # Albums, Artists, Now Playing, Cover Flow, Songs, Playlists, Folders, Settings: Shuffle and Genres are hidden; Shuffle and Favorites are turned off Extras
    mm_def, mm_cust = mainmenu_page(s, None), mainmenu_page(s, custom)
    pd_def, pd_cust = pulldown_page(s, None), pulldown_page(s, b'2063-1457\n')
    xc_def, xc_cust = extrascfg_page(s, None), extrascfg_page(s, custom)
    menu_cust = menu_page(s, custom)
    extras = extras_page(s, None)
    extras_cust = extras_page(s, custom)
    art0, art1 = artists_page(s).convert('RGB'), artists_page(s, True).convert('RGB')
    art2 = artists_page(s, to='K', touched='K').convert('RGB')
    gen, comp = artists_page(s, other='Genres').convert('RGB'), artists_page(s, other='Composers').convert('RGB')
    art_card, art_card_z, gen_card = artists_page(s, card=True).convert('RGB'), artists_page(s, rev=True, card=True).convert('RGB'), artists_page(s, other='Genres', card=True).convert('RGB')
    art_z, art_z_k = artists_page(s, rev=True).convert('RGB'), artists_page(s, rev=True, to='K', touched='K').convert('RGB')
    for name, panel_im in (('artists-top', art0), ('artists-jump-K', art2), ('artists-album', art1), ('artists-genres', gen), ('artists-card', art_card), ('artists-card-za', art_card_z), ('genres-card', gen_card), ('artists-za', art_z)):   # the panels alone, for tools/peek.py crops
        panel_im.save(os.path.join(os.path.dirname(os.path.abspath(out)), name + '.png'))
    import preview_songs as PSG   # the Songs page's Sort card (patch/viewsort.c): Title A-Z, Recently Added Oldest First, Title Z-A over the reversed list
    keep = PSG.SONGS
    songs_cards = [('songs-top', PSG.page(s)), ('songs-card', PSG.page(s, menu=True)), ('songs-card-recent', PSG.page(s, menu=True, order=(3, True))),
                   ('songs-recent-card', PSG.page(s, title=PSG.tr(s, 'Recently Added'), menu='recent')), ('songs-recent-albums-card', PSG.page(s, title=PSG.tr(s, 'Recently Added'), menu='albums')),
                   ('songs-list-card', PSG.page(s, title=PSG.tr(s, 'Favorites'), menu='list')), ('songs-genre-card', PSG.page(s, scroll=200, title='Alternative & Punk', menu='select', search=False)),
                   ('songs-artist', PSG.page(s, scroll=200, title='Miles Davis', artist=True))]
    PSG.SONGS = keep[::-1]
    songs_cards.append(('songs-card-za', PSG.page(s, menu=True, order=(0, True))))
    songs_cards.append(('songs-za', PSG.page(s)))
    PSG.SONGS = keep
    for name, panel_im in songs_cards:
        panel_im.convert('RGB').save(os.path.join(os.path.dirname(os.path.abspath(out)), name + '.png'))
    for name, panel_im in (('albums-artist-grid', PI.albums_grid(s, artist=True)), ('albums-artist-list', PI.albums_list(s, pressed=-1, artist=True))):   # the panels alone, for tools/peek.py crops
        panel_im.convert('RGB').save(os.path.join(os.path.dirname(os.path.abspath(out)), name + '.png'))
    pad, lab = 12, 20
    cols = [('Home page 1', home), ('Home page 3: the M1+ Music icon', home3), ('M1+ Music menu as Home (no top bar)', menu),
            ('Mini player bar: playing, long title', bar1), ('Mini player bar: paused, no cover', bar2), ('Mini player bar: backdrop blur off', bar3),
            ('Home menu with the Recently Played shelf below the rows (list at the top)', sh6top), ('Scrolled to the end: the shelf above the bar, 6 albums (one with no cache file)', sh6), ('Scrolled to the end: 5 albums', sh5), ('Scrolled to the end: 3 albums', sh3),
            ('Scrolled to the end: 1 album', sh1),
            ('Settings page', sett), ('Settings > Library', cfset), ('Settings > Home Screen', homeset),('Shuffle page', shuf),
            ('Settings > Main Menu (default: Cover Flow ... Playlists shown, the rest hidden)', mm_def), ('Main Menu after customising (Shuffle, Genres hidden)', mm_cust),
            ('Settings > Appearance > Control Center (default: all eight tiles)', pd_def), ('Control Center: Button Lock, Wi-Fi, Playback, Gain shown; the rest hidden', pd_cust),
            ('Settings > Extras (default: every hidden item listed, under the headers)', xc_def), ('Settings > Extras: Shuffle and Favorites turned off', xc_cust),
            ('The menu with that list', menu_cust), ('Extras (default menu: Play, Library, Collections, Tools under their headers)', extras),
            ('Extras with Shuffle, Genres hidden, Shuffle and Favorites off', extras_cust), ('Artists: Artist mode (navbar: "..." | Now Playing)', art0), ('Artists: the "..." card (Search Artists, Show: Artists ticked, Name A–Z)', art_card), ('Artists: the card with Name Z–A', art_card_z), ('Artists: Name Z–A (sections Z to A, # last)', art_z), ('Artists: Z–A, the rail jumps to K', art_z_k), ('Genres: the card (Name alone)', gen_card), ('Artists: the rail jumps to K (bubble, pinned header, the small title)', art2), ('Artists: Album Artist mode', art1), ('Genres (the Artists page on class 0xf006: no toggle)', gen), ('Composers (class 0xf005)', comp),
            ('Artist Cover Flow', panel(cf, 2, 3)),
            ('Albums: grid view (navbar: Cover Flow, "...", Now Playing)', PI.albums_grid(s).convert('RGB')),
            ('Albums: list mode (row 2 pressed)', PI.albums_list(s).convert('RGB')),
            ("An artist's albums: grid, Play / Shuffle under the large title, the year under each album", PI.albums_grid(s, artist=True).convert('RGB')),
            ("An artist's albums: list mode", PI.albums_list(s, pressed=-1, artist=True).convert('RGB')),
            ('Albums: grid scrolled past the large title (the small title in the navbar)', PI.albums_grid(s, scroll=120).convert('RGB')),
            ('Albums: list scrolled past the large title (the small title in the navbar)', PI.albums_list(s, scroll=120).convert('RGB')),
            ('Albums: the "..." card (Search Albums first; Grid and Artist ticked, A–Z)', PI.albums_card(s).convert('RGB')),
            ('Albums: the "..." card over the list (List and Recently Added ticked, Oldest First)', PI.albums_card(s, list_mode=True, current=2, rev=True).convert('RGB')),
            ('Albums, one artist: the "..." card (no Artist row, 288 px; Title ticked)', PI.albums_card(s, current=0, scoped=True).convert('RGB')),
            ('Playlists: a 2x2 mosaic of each playlist\'s albums (4, 2, 3, 1, 0 and 7 albums)', PI.playlists_grid(s).convert('RGB')),
            ('Playlists: the list-plus button\'s card (New Playlist, Import, Export, Delete Playlists)', PI.playlists_grid(s, menu='actions').convert('RGB')),
            ('Playlists: the "..." card (Grid, List, Name)', PI.playlists_grid(s, menu='more', pressed=-1).convert('RGB')),
            ('Playlists: list mode (row 2 pressed)', PI.playlists_grid(s, list_mode=True).convert('RGB')),
            ('Pull-down, toggles and sliders', ctl),
            ('Status bar: real (top), pull-down; below, their difference x16 (' + ('identical' if bars_same else 'DIFFER') + ')', bars),
            ('Lock screen over the default wallpaper (playing, idle + charging)', lock),
            ('Cover Flow landscape (Settings > Library > Landscape; player held turned counter-clockwise)', land)]
    # rows of panels, packed left to right
    rows = [cols[i:i + 3] for i in range(0, len(cols), 3)]
    wid = max(sum(i.width for _, i in r) + pad * (len(r) + 1) for r in rows)
    wid = max(wid, bat.width + 2 * pad)
    hei = sum(max(i.height for _, i in r) + lab + pad for r in rows) + bat.height + 2 * pad + 40
    sh = Image.new('RGB', (wid, hei), (0x2A, 0x2A, 0x2A)); d = ImageDraw.Draw(sh)
    d.text((pad, 6), f'{record["tag"]} {record["mode"]} (approximate; 1:1 device pixels)',
           fill=(255, 255, 255), font=PI.ANN)
    y = 30
    for r in rows:
        x = pad
        for title, im in r:
            d.text((x, y), title, fill=(0xAA,) * 3, font=PI.ANN); sh.paste(im, (x, y + lab)); x += im.width + pad
        y += max(i.height for _, i in r) + lab + pad
    d.text((pad, y), 'Battery, status bar and lock screen, 8x', fill=(0xAA,) * 3, font=PI.ANN)
    sh.paste(bat, (pad, y + lab))
    sb = shot_bars(work)
    sh2 = Image.new('RGB', (wid, sh.height + sb.height + lab + pad), (0x2A, 0x2A, 0x2A))
    sh2.paste(sh.crop((0, 0, wid, y + lab + bat.height + pad)), (0, 0))
    y2 = y + lab + bat.height + pad
    ImageDraw.Draw(sh2).text((pad, y2), 'Status bar while a Screenshot is pending: 12 h clock, 24 h clock, then as captured (camera hidden); then Battery Percentage on: 100%, 87%, 5%, with the camera too; 3x', fill=(0xAA,) * 3, font=PI.ANN)
    sh2.paste(sb, (pad, y2 + lab))
    PI.save_compact(sh2.crop((0, 0, wid, y2 + lab + sb.height + pad)), out); print('wrote', out, sh2.size)

if __name__ == '__main__':
    main()
