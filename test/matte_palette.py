#!/usr/bin/env python3
"""Host C/Python parity for Matte colour transforms, cache names and progress ink."""
import ctypes as ct
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

from importlib.util import spec_from_file_location, module_from_spec

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'test'))
from theme_runtime import function
sys.path.insert(0, str(ROOT / 'tools'))
import matte_assets as matte
import palette as P

spec = spec_from_file_location("matte_checks", ROOT / "test/matte_assets.py")
checks = module_from_spec(spec)
spec.loader.exec_module(checks)
contrast = checks.contrast


def compile_model(tmp):
    p = (ROOT / 'patch/palette.c').read_text()
    offsets = (ROOT / 'patch/offsets.inc').read_text()
    constants = '\n'.join(re.findall(r'^#define (?:ACC_|LIGHT_|ROLE_|MATTE_|BITMAP_(?:FORMAT|FLAGS|PREMULTI|RGBA_AT)).*$', offsets, re.M))
    lists = dict(keep_names=P.KEEP, surface_names=P.TINT_SURFACE, whole_names=P.WHOLE,
                 fill_names=P.ACCENT_FILL, switch_names=P.ACCENT_SWITCH, press_names=P.ACCENT_PRESS,
                 disc_names=P.ACCENT_DISC, glyph_names=P.ACCENT_GLYPH, glyph_not=P.ACCENT_GLYPH_NOT,
                 shuf_names=P.ACCENT_SHUFDOWN, tile_names=P.ACCENT_TILE, glyph_stock=P.ACCENT_GLYPH_STOCK)
    names = '\n'.join(f'static const char {k}[] = "' + ''.join(n + r'\0' for n in v) + '";' for k, v in lists.items())
    starts = '\n'.join(f'#define ACCENT_{k.removesuffix("_names").upper()}_START {sum(1 << (ord(ch) - 97) for ch in {n[0] for n in v})}u'
                       for k, v in lists.items() if k not in ('keep_names', 'surface_names', 'whole_names', 'glyph_names', 'shuf_names'))
    starts += '\n#define ACCENT_SHUFDOWN_START ' + str(sum(1 << (ord(ch) - 97) for ch in {n[0] for n in P.ACCENT_SHUFDOWN})) + 'u'
    code = '#include <string.h>\n#include <assert.h>\n' + constants + '\n' + names + '\n' + starts + '\n'
    code += p[p.index('#define RGBW('):p.index('static void pal_load(void);')]
    code += """
static struct {int on, tint_on, acc_on;} pal;
static int pal_light(void) {return pal.on;}
static int pal_accent(void) {return pal.acc_on;}
static int pal_cover_page(void) {return 0;}
static unsigned char pixels[20];
static unsigned stride;
static int refuse, locks, unlocks;
static unsigned bitmap_get_line_length(void *p) {(void)p;return stride;}
static unsigned char *bitmap_lock_buffer_for_write(void *p) {(void)p;if(refuse)return 0;locks++;return pixels;}
static void bitmap_unlock_buffer(void *p) {(void)p;unlocks++;}
"""
    for sig in ('int light_is_neutral(', 'static unsigned flip_v(', 'unsigned light_flip(',
                'unsigned pal_accent_color(', 'static unsigned pal_mix(', 'static unsigned pal_tint(',
                'static int pal_dark(', 'static unsigned pal_wash(', 'static int pal_role(', 'unsigned pal_map(',
                'static int has_prefix(', 'static int has_slash_colon(', 'static unsigned flip_channel(',
                'static int matte_pane(', 'static void light_image(', 'static int in_names(',
                'static void accent_image(', 'static inline __attribute__((always_inline)) void tint_pixels(', 'static void tint_image(', 'static void pal_image(',
                'unsigned pal_matte_progress('):
        code += function(p, sig)
    code += """
void mode(int bg, int acc) {pal.on=bg==2;pal.tint_on=bg==1&&acc;pal.acc_on=acc;}
int pane(const char *n) {return matte_pane(n);}
unsigned progress(void) {return pal_matte_progress();}
void transform(const char *name, unsigned char *data, int fmt, int premul, int bad) {
    union {unsigned align[4]; unsigned char bytes[16];} b={0};
    b.align[0]=4;b.align[1]=1;
    *(unsigned short *)(b.bytes+BITMAP_FORMAT)=fmt;
    *(unsigned short *)(b.bytes+BITMAP_FLAGS)=premul?BITMAP_PREMULTI:0;
    stride=bad==1?12:20;refuse=bad==2;locks=unlocks=0;
    memcpy(pixels,data,16);memset(pixels+16,0x5a,4);
    pal_image(name,b.bytes);
    assert(locks==unlocks && pixels[16]==0x5a && pixels[19]==0x5a);
    memcpy(data,pixels,16);
}
"""
    c, so = Path(tmp)/'palette.c', Path(tmp)/'palette.so'
    c.write_text(code)
    subprocess.run([os.environ.get('CC','cc'), '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror',
                    '-fsanitize=undefined', '-fPIC', '-shared', str(c), '-o', str(so)], check=True)
    lib = ct.CDLL(str(so))
    lib.pane.argtypes = [ct.c_char_p]
    lib.progress.restype = ct.c_uint
    lib.transform.argtypes = [ct.c_char_p, ct.POINTER(ct.c_ubyte), ct.c_int, ct.c_int, ct.c_int]
    return lib


def main():
    formats = ((0,1,2,3),(3,2,1,0),(2,1,0,3),(1,2,3,0))
    names = matte.asset_names() + matte.lock_icon_names() + ['matte_sheet0', 'matte_sheet9', 'vs_matte8',
            'mb_matte_extra', 'matte_sheet1/cover', '/sd/mb_matte', 'https://x/mb_matte', 'theme_matte',
            'mb_glass', 'mb_glass_down', 'pc_sheet1', 'dm_disc', 'pod_sw1']
    count = 0
    with tempfile.TemporaryDirectory() as tmp:
        lib = compile_model(tmp)
        for name in names:
            assert bool(lib.pane(name.encode())) == P.matte_pane(name), name
        for bg_i, bg in enumerate(P.BACKGROUNDS):
            for ac_i, ac in enumerate(P.ACCENTS):
                lib.mode(bg_i, ac_i)
                assert lib.progress().to_bytes(4, 'little')[:3] == bytes(P.matte_progress(bg, ac))
                for name in names:
                    rgb = matte.PRESSED if name.endswith('_down') else matte.SURFACE
                    if name in matte.lock_icon_names(): rgb = (255,)*3
                    source = [rgb+(a,) for a in (0, 17, 127, 255)]
                    im = Image.new('RGBA',(4,1)); im.putdata(source)
                    expected = list(P.render_image(name, im, bg, ac).getdata())
                    for fmt, order in enumerate(formats,1):
                        for premul in (0,1):
                            # Premultiplied generic glyph heuristics have their own stock tests; the new panes
                            # are exact flat assets and can be verified pixel-for-pixel after quantisation.
                            if premul and not P.matte_pane(name): continue
                            encoded = [(tuple(v*a//255 for v in pix[:3])+(a,)) if premul else pix
                                       for pix in source for a in (pix[3],)]
                            want = expected
                            if premul and (bg == 'black' or (bg == 'tinted' and ac == 'neutral')):
                                want = encoded
                            elif premul:
                                straight = [tuple(v*255//a for v in pix[:3])+(a,) if a else pix
                                            for pix in encoded for a in (pix[3],)]
                                im.putdata(straight)
                                want = [tuple(v*a//255 for v in pix[:3])+(a,) if a else pix
                                        for pix in P.render_image(name, im, bg, ac).getdata() for a in (pix[3],)]
                            raw = bytearray(16)
                            for i,pix in enumerate(encoded):
                                for c,k in enumerate(order): raw[i*4+k]=pix[c]
                            buf = (ct.c_ubyte*16).from_buffer_copy(raw)
                            lib.transform(name.encode(),buf,fmt,premul,0)
                            got = [tuple(buf[i*4+k] for k in order) for i in range(4)]
                            assert got==want,(name,bg,ac,fmt,premul,got,want)
                            count+=1
                            if name=='mb_matte':
                                for bad in (1,2):
                                    buf = (ct.c_ubyte*16).from_buffer_copy(raw)
                                    lib.transform(name.encode(),buf,fmt,premul,bad)
                                    assert bytes(buf)==bytes(raw)
                for name in ('mb_matte','mb_matte_down'):
                    im=matte.assets()[name]
                    rendered=P.render_image(name,im,bg,ac)
                    surface=rendered.getpixel((152,28))[:3]
                    assert contrast(P.map_colour((255,)*3,bg,ac),surface)>=4.5
                    assert contrast(P.map_colour((208,)*3,bg,ac),surface)>=4.5
                    assert contrast(P.matte_progress(bg,ac),surface)>=3
                for name in ('lk_card_matte',*matte.lock_icon_names()):
                    assert not P.tint_surface(name) and name.startswith(P.KEEP)
    print(f'PASS: {count} C/Python image transform cases, all 24 palette combinations, 4 formats, alpha, lock names, rejected stride/lock, progress and player text contrast')


if __name__ == '__main__':
    main()
