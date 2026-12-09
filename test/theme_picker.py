#!/usr/bin/env python3
"""Host checks for the native Theme picker; pass --font with built default.ttf."""
import argparse
import shutil
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import awtk_ui
import mod_icons as icons
import matte_assets as matte
import pod_i18n as I
import pod_pages as P
import pod_settings as ST
import pod_ui as U
import theme_preview as T
from mod_font import FONT
from stb_raster import StbFont


def box(w):
    return w.x, w.y, w.w, w.h


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font', required=True, type=Path)
    font = parser.parse_args().font
    face = StbFont(font)
    page = P.SURFACE_PAGE
    assert P.PAGE_ORDER[P.page_index(page.key)] == page.key
    assert [(r.label, r.action, r.arg) for r in page.rows] == [('Matte', P.ACT_SURFACESET, 0), ('Frosted', P.ACT_SURFACESET, 1)]
    assert all(P.row_kind(r) == 'check' for r in page.rows)
    assert [r.label for r in P.APPEARANCE_PAGE.rows] == ['Theme', 'Background', 'Accent', 'Control Center', 'Control Labels', 'Battery style']
    assert P.INFO_SFOLD - P.INFO_SF == 5 + len(P.SETTING_FILES) and P.INFO_DUR == P.INFO_SFOLD + 1
    assert 'appearance-surface' in P.SETTING_FILES
    for name in ('Matte', 'Frosted'):
        assert I.text_prop(name) == ('tr_text', name)
        assert all(I.TEXT[name][loc] == name for loc in I.LOCALES)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / icons.IMG).mkdir(parents=True)
        (root / FONT).parent.mkdir(parents=True)
        shutil.copyfile(font, root / FONT)
        (root / 'rootfs' / U.UI).mkdir(parents=True)
        for name in matte.LOCK_ICONS:
            shutil.copyfile(Path(icons.PNG) / (name + '.png'), root / icons.IMG / (name + '.png'))
        icons.add_matte_icons(root)
        U.write_assets(root / 'rootfs', [page, P.APPEARANCE_PAGE])
        data = (root / 'rootfs' / U.UI / (page.key + '.bin')).read_bytes()
        tree = awtk_ui.parse(data)
        assert awtk_ui.serialize(tree) == data
        assert tree.find('btn_return') and tree.find('btn_backtoplayer')
        for i, name in enumerate(T.NAMES):
            row = tree.find(f'pod_row{i}')
            thumb, label, check = row.children
            assert row.type == 'list_item' and row.get('sensitive') != 'false'
            assert box(row) == (0, 10 + i * 140, ST.LIST_W, ST.SURFACE_ROW_H)
            assert box(thumb) == ST.SURFACE_PREVIEW_BOX and thumb.get('image') == name
            assert box(label) == ST.SURFACE_LABEL_BOX and label.get('tr_text') == page.rows[i].label
            assert face.width(page.rows[i].label, 21) + 4 <= label.w
            assert box(check) == ST.accessory('check', ST.SURFACE_ROW_H)
            assert check.get('visible') == 'false'
            assert all(w.get('sensitive') == 'false' for w in row.children)
            for w in row.children:
                assert w.x >= 0 and w.y >= 0 and w.x + w.w <= row.w and w.y + w.h <= row.h
            assert thumb.x + thumb.w <= label.x and label.x + label.w <= check.x
            with Image.open(root / icons.IMG / (name + '.png')) as im:
                assert im.size == (thumb.w, thumb.h)
                assert im.tobytes() == T.assets(font)[name].tobytes()
            assert icons.added_rels().count(str((Path(icons.IMG) / (name + '.png')).relative_to('rootfs'))) == 1
        appearance = awtk_ui.parse((root / 'rootfs' / U.UI / 'm1plus_appearance.bin').read_bytes())
        assert appearance.find('pod_value0').get('tr_text') == 'Matte'
        assert appearance.find('pod_value1').get('tr_text') == 'Black'
        assert appearance.find('pod_value2').get('tr_text') == 'Neutral'
        assert appearance.find('pod_switch4')
        print(f'PASS: native Theme asset ({len(data)} bytes), navigation, row/child hit structure, geometry, font fit, resource registration and Appearance values')
    for p in P.PAGES:
        data = awtk_ui.serialize(U.build_page(p))
        assert awtk_ui.serialize(awtk_ui.parse(data)) == data, p.key
    print(f'PASS: all {len(P.PAGES)} UI pages serialize and round-trip; both theme keys in {len(I.LOCALES)} locales')


if __name__ == '__main__':
    main()
