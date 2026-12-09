#!/usr/bin/env python3
"""The Settings pages' layout model (tools/pod_pages.py cards pages, docs/modules/settings.md "Cards"): iOS-style grouped cards in the stock list.

tools/pod_ui.py builds the widget trees from these numbers, tools/preview/preview_settings.py draws the design from them and test/pod/settings.py checks the built
trees against them (with demo's own layouter), so the mock, the tests and the device share one set of numbers.

The stock list_view layouter ignores a child's y: it stacks every visible child of the scroll_view in child order, from y 0, setting x (0) and the width and summing the heights
into virtual_h. So the page is a column of full-width items, each as high as the model says: a CM spacer, then rows (ROW_H), headers (HDR_H), notes (NOTE_H) and gaps (GAP_H) in
the order of the page's layout, then an END_H spacer. There are no card views: a card is drawn by its rows, each of which has a picture as its background (single / top / middle /
bottom piece, ROW_W x ROW_H, tools/mod_icons.py card_piece) with the card's x CM .. CM + CARD_W, its corners (CARD_R, only where the piece needs them) and its fill baked in and
transparent outside (the pressed pieces are lit). A hairline (CARD_HAIR_RGB) is a child of the row from the label to the card's right edge, on every row but a card's last. Coordinates
below are row relative (x 0 is the list's left edge, so a card starts at CM). The 20 px glyph (GLYPH_PX in a 24 px image) is centred in a 20 px column PAD from the card's edge, the label
starts LABEL_GAP after the column (a picker row has no glyph: PAD). On the right, the ink of the chevron, the switch and the check ends PAD from the card's edge; a value is grey, 8 px
left of the chevron. A header is secondary grey and a note smaller grey text; their label boxes start at HDR_X so that the text ink starts at the glyph column's ink (HDR_INK to the right of the box).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pod_pages
from pod_roles import SUB_RGB, SURFACE_RGB, LINE_RGB, RAISED_RGB, CAPTION_PX, CAPTION_H, CAPTION_LABEL_Y, CAPTION_LABEL_H

ROW_H = 52                   # tools/pod_ui.py ROW_H
CM, CARD_W, CARD_R = 10, 300, 12
CARD_RGB, CARD_HAIR_RGB, PRESSED_RGB = SURFACE_RGB, LINE_RGB, RAISED_RGB   # PRESSED_RGB: a tapped row (the Songs sort card's pressed grey)
PAD, GLYPH_PX, ICON_PX, LABEL_GAP = 14, 20, 24, 14
HDR_H, HDR_PX, HDR_LABEL_Y, HDR_LABEL_H = CAPTION_H, CAPTION_PX, CAPTION_LABEL_Y, CAPTION_LABEL_H   # the group caption (pod_roles)
NOTE_H, NOTE_PX, NOTE_LABEL_Y, NOTE_LABEL_H = 34, 15, 6, 22
WRAP_LINE = 21               # a wrapping note (Note.lines > 1, a plain label): each further line adds this
CENTRE_INSET = 20   # a Hero's description and a centred note: the label is the card column less this on each side, so two rows are about as long
CNOTE_PX, CNOTE_PITCH, CNOTE_END = NOTE_PX, NOTE_PX + 2, 10   # a centred note (Note.center): the note size, wrapped rows 17 px apart (a wrapped label's pitch is the font size + the style's spacer 2), 10 px under it
HERO_TILE, HERO_TILE_Y, HERO_TILE_R, HERO_GLYPH = 64, 2, 16, 36   # a Hero's tile (a RAISED_RGB rounded square centred on the page, its top 2 px under the first item's) and its white glyph
HERO_TITLE_Y, HERO_TITLE_H, HERO_TITLE_PX = 76, 30, 22          # its title: 22 px white, centred, 10 px under the tile
HERO_DESC_Y, HERO_DESC_PX, HERO_DESC_PITCH, HERO_END = 108, 14, 16, 14   # its description: grey, 14 px (a step under the notes: at 15 px the Ukrainian text needs a third row), wrapped rows 16 px apart (font + spacer 2), 14 px between its last row and the next card
QR_MOD, QR_QUIET, QR_R = 4, 4, 12   # a QrCard's code (tools/qr.py, patch/netservice.c wt_qr_paint): 4 px a module, the 4-module light border inside its rounded card (radius 12), so 33 modules = QR_SIDE px
QR_SIDE = (25 + 2 * QR_QUIET) * QR_MOD
QR_RGB, QR_DARK_RGB = '#E5E5EA', '#000000'   # its paper (near white, softer than #FFFFFF on the black page) and modules; painted raw, so Light Mode keeps them (only the corners take the page's colour)
PILL_Y, PILL_H, PILL_R, PILL_PX, PILL_GLYPH, PILL_GAP, PILL_PAD = 6, 32, 16, 14, 14, 5, 14   # a QrPill: 6 px under the item above, 32 high, the 14 px glyph and the 14 px grey label 5 px apart (about half the 10 px caps), 14 px each side (the payload sizes it, patch/netservice.c wt_pill_fit)
PILL_ITEM_H = PILL_Y + PILL_H
PILL_DROP = 1   # the label sits this far below the pill's centre, so its 10 px caps (no descenders) centre on the pill and the glyph: margin_top 2 + PILL_DROP, margin_bottom 2 - PILL_DROP, and the glyph PNG carries 2 x PILL_DROP clear rows under it to stay put (tools/mod_icons.py WT_QR_DROP)
BIG_H, BIG_CARD_H, BIG_PX, BIG_FACE = 66, 60, 22, 'lyrics'   # a BigCard: the item, its card (the tall single piece, 60 px) and the text size; the text is in the bold face (mod_font lyric_face; digits and Latin only: the payload writes the address)
VOLUME_CARD_H = 3 * ROW_H + 12   # the Volume page's card (pod_pages.VolumeCard): a top, a mid and a bottom card piece stacked (and a second mid piece for the 12 px over three rows: 12 px top and bottom padding), the number and its info line over the first two, the 52 px bar in the last (patch/volume.c)
VOLUME_GAP = 10             # the space under it, before the second card (Gain, Equalizer, Volume & Sound): part of the item, so the item is VOLUME_ITEM_H high
VOLUME_ITEM_H = VOLUME_CARD_H + VOLUME_GAP
COVER_T, COVER_PITCH_X, COVER_PITCH_Y, COVER_LAB_Y, COVER_LAB_H, COVER_PX = 88, 101, 124, 98, 18, 14   # the Cover page's thumbnails (pod_pages.CoverCard, patch/offsets.inc PLP_*): COVER_T px squares from x CM, COVER_PITCH_X / COVER_PITCH_Y apart, each name in a COVER_LAB_H high label COVER_LAB_Y under its row's top (the thumbnail starts 4 px in, for the ring; COVER_PX px)
COVER_ITEM_H = COVER_PITCH_Y + COVER_LAB_Y + COVER_LAB_H + 16   # the item: two rows and 16 px under the second row's names, before the switch row's card
XFADE_CARD_H, XFADE_H = 96, 96 + 20   # the Crossfade page's duration card (pod_pages.XfadeCard) and its item (the card and the 20 px gap under it): a top and a bottom card piece overlapping (the card is 96 high, a piece 52), the text, the slider and the dots over them (patch/xfadeset.c)
GAP_H, END_H = 20, 10      # the space between two cards without a header or note; the list's bottom padding
REGION_H = 30               # the 10-Band editor's region line box (pod_regionbox): the 18 px line centred, 6 px clear above and below it, between the graph and the slider card
GRAPH_H = 170                # the preset page's graph card (patch/offsets.inc PG_H): a view the width of the list, the card (x CM, CARD_W wide, rounded) baked into the bitmap the payload paints
SEG_H, HSL_H = 58, 150       # the band page's Peak / Low shelf / High shelf control (a 40 px control with 10 px above it and 8 below: patch/offsets.inc BD_SEG_*) and its card of three 50 px slider rows (BD_HSL_*)
SLIDERS_H = 170              # the 10-Band editor's slider card (patch/offsets.inc TB_H): a view the width of the list, its card (x CM, CARD_W wide, rounded) baked into the bitmap the payload paints
HIST_LEVEL_H, HIST_ACT_H, HIST_SUMMARY_H, HIST_SUMMARY_CARD = 150, 150, 302, 292   # Battery History's items (patch/offsets.inc BHL_H, BHA_H, BHS_H, BHS_CARD): the level chart, the activity chart with its legend, the Since Last Charge card (its bitmap 292 px and 10 px under it)
LIB_ROW_H = 60               # a Presets page row (a preset file: two lines and a chevron, the mockup's 60 px); its card pieces are the tall pod_cdl_* images
PREAMP_W = 150               # the preset page's preamp row: the value's box (the longest text, "Auto - 6.0 dB", in 18 px), right aligned at RIGHT
BAND_TITLE_PX, BAND_SUB_PX = 20, 16   # a two-line row's text sizes: the Podcasts cells' title and grey line (label_ps_ctitle 20, label_ps_cdesc 16); the library rows' 21 / 18 are for 64 px rows
BAND_TITLE_Y, BAND_TITLE_H, BAND_SUB_Y, BAND_SUB_H = 5, 22, 28, 19   # a band row's two lines in the 52 px row: 5 px above the title box, 5 px below the grey line's
LIB_TITLE_Y, LIB_TITLE_H, LIB_SUB_Y, LIB_SUB_H = 8, 22, 32, 19   # a Presets page row's (LIB_ROW_H 60): the same boxes, 8 above and 9 below
BAND_GAIN_W, BAND_GAIN_GAP = 76, 4   # the gain's box (a value: VALUE_PX grey, right aligned at band_right(), centred on the row like every value row's and the chevron) and the gap before it
GREY = SUB_RGB             # headers, notes and values
VALUE_PX, VALUE_GAP, VALUE_W, VALUE_MAX, VALUE_LABEL_GAP = 18, 8, 100, 140, 6   # a value: its size, the gap to the chevron, its box at rest (right aligned), the most the payload gives it (it takes the room its text needs: patch/m1plus.c value_fit), the gap to the label
INFO_PX, INFO_W, INFO_MAX = 16, 100, 190   # an About row's value: 16 px grey, its box at rest (right aligned, ink at RIGHT), the most the payload gives it (it takes the room its text needs; the label gets the rest)
SWITCH_W, SWITCH_H = 57, 28  # the stock switch images sset_on / sset_off (their ink fills the image)
CHEV_W, CHEV_H, CHEV_RGB = 10, 16, (0x8A,) * 3   # the chevron image pod_chev: the shared list chevron (patch/common.c m1_make_chevron, mod_icons.pod_chevron)
CHEV_INSET = 12   # the chevron's left edge is this far from the card's right edge (x 288 in the 320 px row); a link's label box and a value end VALUE_GAP before it (x 280: the hscroll_label insets its text 2 px, so the text ends at 278)
CHECK_PX = 20                # the picker's check image pod_check
CURVE_W, CURVE_GAP = 112, 8   # the 10-Band EQ picker row's curve name: its box (18 px grey, right aligned: Классическая fits) and the gap to the check's ink
LIST_W = 310                 # the items' width in the asset (the scroll_view's; the layouter sets it)
ROW_W = 320                  # the pieces' width: the list_view's (the layouter gives a child that width, or the scroll_view's 310: the piece is drawn from the left edge either way)
ICON_X = CM + PAD + GLYPH_PX // 2 - ICON_PX // 2      # the 24 px image of a row's glyph: row relative
ICON_Y = (ROW_H - ICON_PX) // 2
TEXT_X = CM + PAD + GLYPH_PX + LABEL_GAP              # a row's label with a glyph; CM + PAD without
RIGHT = CM + CARD_W - PAD                             # the right ink edge of the chevron, the switch and the check, row relative
HDR_INK = 3                                           # a label box's x to its text ink: the hscroll_label insets the text 2 px, the glyph's left side bearing is about 1 px more
HDR_X = CM + PAD - HDR_INK                            # a header's and a note's label box: its text ink (box + HDR_INK) is flush with the row glyphs' ink (ICON_X + 2 = CM + PAD)
HDR_W = CARD_W - PAD - 4 + HDR_INK   # the box runs to 4 px short of the scroll bar strip (right end CM + CARD_W - 4; the hscroll_label insets its text 2 px each side)


TOP, END = 'top', 'end'      # the spacers the page starts and ends with (CM and END_H high)


SURFACE_ROW_H = 120
SURFACE_PREVIEW_BOX = (18, 10, 128, 100)
SURFACE_LABEL_BOX = (158, 0, 112, SURFACE_ROW_H)
BATSTYLE_ROW_H = 72
BATSTYLE_LABEL_BOX = (24, 5, 245, 32)
BATSTYLE_PCT_BOX = (24, 39, 38, 22)
BATSTYLE_PREVIEW_BOX = (64, 43, 28, 14)


def row_h(row):
    """A row's height: regular, Presets, or full-size theme thumbnail."""
    if row.action == pod_pages.ACT_SURFACESET:
        return SURFACE_ROW_H
    if row.action == pod_pages.ACT_BATSTYLESET:
        return BATSTYLE_ROW_H
    return LIB_ROW_H if row.action == pod_pages.ACT_PEQ_LIB else ROW_H


def hero_desc_h(lines):
    """A Hero's description label: `lines` wrapped rows and the label's 2 px margins."""
    return lines * HERO_DESC_PITCH + 4


def hero_h(hero):
    """A Hero item: the tile, the title, the description (its first row 2 px inside its label) and HERO_END under its last row."""
    return HERO_DESC_Y + 2 + hero.lines * HERO_DESC_PITCH + HERO_END


def cnote_label_h(note):
    return note.lines * CNOTE_PITCH + 4


def cnote_h(note):
    """A centred note item: NOTE_LABEL_Y above the label, CNOTE_END under it."""
    return NOTE_LABEL_Y + cnote_label_h(note) + CNOTE_END


def item_h(item):
    """The height of a layout item: Hdr, Note, GAP, Row or TOP / END."""
    return (HDR_H if isinstance(item, pod_pages.Hdr) else cnote_h(item) if isinstance(item, pod_pages.Note) and item.center else NOTE_H + (item.lines - 1) * WRAP_LINE if isinstance(item, pod_pages.Note)
            else hero_h(item) if isinstance(item, pod_pages.Hero) else hero_h(item.hero) if isinstance(item, pod_pages.QrCard) else PILL_ITEM_H if isinstance(item, pod_pages.QrPill) else BIG_H if isinstance(item, pod_pages.BigCard) else GAP_H if item is pod_pages.GAP
            else REGION_H if item is pod_pages.REGION else GRAPH_H if isinstance(item, pod_pages.Graph) else (HIST_LEVEL_H if item.kind == 'level' else HIST_ACT_H) if isinstance(item, pod_pages.HistChart) else HIST_SUMMARY_H if isinstance(item, pod_pages.HistSummary) else VOLUME_ITEM_H if isinstance(item, pod_pages.VolumeCard) else COVER_ITEM_H if isinstance(item, pod_pages.CoverCard) else SLIDERS_H if isinstance(item, pod_pages.Sliders) else SEG_H if isinstance(item, pod_pages.Segment) else ROW_H if isinstance(item, (pod_pages.Brightness, pod_pages.VolCard)) else XFADE_H if isinstance(item, pod_pages.XfadeCard) else HSL_H if isinstance(item, pod_pages.HSliders) else CM if item == TOP else END_H if item == END else row_h(item))


def layout(items):
    """(placed, end): placed = [(item, y)] for [TOP] + items + [END], the stacked column the list_view layouter makes; end = virtual_h."""
    y, placed = 0, []
    for it in [TOP] + list(items) + [END]:
        if isinstance(it, pod_pages.QrCard):   # in its Hero's place: the payload shows one of the two, and the layouter stacks only the visible one
            placed.append((it, placed[-1][1])); continue
        placed.append((it, y))
        y += item_h(it)
    return placed, y


def pieces(items):
    """The background piece of each row, in row order: 'single', 'top', 'mid' or 'bot' (a card is a run of rows between the other items)."""
    kinds = [isinstance(it, pod_pages.Row) for it in items]
    rows = [i for i, k in enumerate(kinds) if k]
    out = []
    for i in rows:
        up = i > 0 and kinds[i - 1]
        down = i + 1 < len(kinds) and kinds[i + 1]
        out.append('mid' if up and down else 'bot' if up else 'top' if down else 'single')
    return out


def peq_pieces(n):
    """The card pieces of the Equalizer page's picker card (10-Band EQ, then n presets), in row order: what patch/peq_ui.c sets."""
    return pieces(pod_pages.peq_items(n))[1:-2]   # (the first row is the switch's card, the last two the bottom card's: 10-Band EQ and Presets links)


def peqp_pieces(n):
    """The card pieces of the preset page's band card (n bands), in row order: what patch/peqpage.c sets (the preamp row is a single card of its own, the Rename / Delete card two rows under the bands)."""
    return pieces(pod_pages.peqp_items(n))[1:-2]


def piece_images(piece, tall=False):
    """(normal, pressed) image names of a piece: pod_cd_<piece>, pod_cd_<piece>_down; tall (a LIB_ROW_H row): pod_cdl_<piece>[_down]."""
    base = 'pod_cdl_' if tall else 'pod_cd_'
    return f'{base}{piece}', f'{base}{piece}_down'


_ink = {}


def ink(name):
    """(left, top, right, bottom) of the ink of an image of ours inside its canvas: the chevron and the check, drawn by tools/mod_icons.py."""
    if name not in _ink:
        import mod_icons as M
        im = {'chev': lambda: M.pod_chevron(CHEV_RGB), 'check': lambda: M.glyph_fit('check', CHECK_PX, CHECK_PX)}[name]()
        _ink[name] = im.getchannel('A').getbbox()
    return _ink[name]


def accessory(kind, row_h=ROW_H):
    """(x, y, w, h) of a row's right accessory, card relative, so that its ink ends at RIGHT and is centred in a row of row_h: 'chevron', 'check' (a preset's too) or 'switch'."""
    if kind == 'switch': return RIGHT - SWITCH_W, (row_h - SWITCH_H) // 2, SWITCH_W, SWITCH_H
    if kind == 'chevron': return chevron_left(), (row_h - 1 - CHEV_H) // 2, CHEV_W, CHEV_H
    name, w, h = 'check', CHECK_PX, CHECK_PX
    b = ink(name)
    return RIGHT - b[2], (row_h - (b[3] - b[1])) // 2 - b[1], w, h


def chevron_left():
    """The left edge of the chevron's image (row relative; x 288 in the 320 px row)."""
    return CM + CARD_W - CHEV_INSET - CHEV_W


def curve_box():
    """(x, w) of the Equalizer page's 10-Band EQ picker row's grey curve name (right aligned, before the check): it ends CURVE_GAP before the check's ink."""
    right = accessory('check')[0] + ink('check')[0] - CURVE_GAP
    return right - CURVE_W, CURVE_W


def label_box(kind, has_icon):
    """(x, w) of a row's label, card relative: from TEXT_X (PAD without a glyph) to the accessory, the value's box or the right ink edge."""
    x = TEXT_X if has_icon else CM + PAD
    if kind == 'info': return x, info_box()[0] - VALUE_LABEL_GAP - x
    if kind == 'preamp': return x, band_right() - PREAMP_W - VALUE_LABEL_GAP - x
    if kind == 'band': return x, band_right() - BAND_GAIN_W - BAND_GAIN_GAP - x
    if kind == 'preset': return x, accessory('check')[0] - 8 - x
    if kind == 'lib': return x, chevron_left() - 8 - x
    if kind == 'wvalue': return x, wvalue_box()[0] - VALUE_LABEL_GAP - x
    if kind in ('link', 'value'): right = chevron_left() - VALUE_GAP
    elif kind == 'switch': right = accessory('switch')[0] - 8
    elif kind == 'check': right = accessory('check')[0] - 8
    else: right = RIGHT
    if kind == 'value': right = value_box()[0] - VALUE_LABEL_GAP
    return x, right - x


def wvalue_box():
    """(x, w) of the editor's Curve and Preamp rows' grey value (right aligned, before the chevron): PREAMP_W wide, so that "Auto · −12.0 dB" and the longest curve name fit."""
    right = chevron_left() - VALUE_GAP
    return right - PREAMP_W, PREAMP_W


STAT_PX = 17   # Battery History's Since Last Charge card: the bold white percent's size
STAT_TITLE_PX, STAT_SUB_PX = 18, 15   # the card's kind rows: the name and the grey duration, a step under a two-line row's 20 / 16
STAT_MARK, STAT_MARK_R = 10, 4   # the legend mark (a 10 px square, radius 4 as the charts' BHS_MARK_R)


def band_right():
    """The right edge of the preset page's value column (a band's gain, the Preamp's value): VALUE_GAP before the chevron, as every value row's."""
    return chevron_left() - VALUE_GAP


def band_sub_box():
    """(x, w) of a band row's grey line: as its title, from the text edge to the gain's box (the gain is centred on the row, beside both lines)."""
    return CM + PAD, band_right() - BAND_GAIN_W - BAND_GAIN_GAP - (CM + PAD)


def info_box():
    """(x, w) of an About row's value box (right aligned text, no chevron): it ends at the right ink edge."""
    return RIGHT - INFO_W, INFO_W


def value_box():
    """(x, w) of a value's box (right aligned text), card relative: it ends VALUE_GAP before the chevron's ink."""
    right = chevron_left() - VALUE_GAP
    return right - VALUE_W, VALUE_W
