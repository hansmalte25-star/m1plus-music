#!/usr/bin/env python3
"""Host regression of the actual Matte progress helpers (no emulator required)."""
import pathlib
import re
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
source = (ROOT / "patch/minibar.c").read_text()
start = source.index("static int mb_progress_width(")
end = source.index("/* The card's own EVT_AFTER_PAINT", start)
helpers = source[start:end]
offsets = (ROOT / "patch/offsets.inc").read_text()
width = int(re.search(r"^#define MB_TEXT_W (\d+)", offsets, re.M)[1])
prefix = r'''
#include <assert.h>
#include <limits.h>
#include <stdio.h>
static struct { int surface, radio, progress_px; void *card; } mb;
static int reads, paints, available=1, cur, duration=100;
static int get_playtimeandlength(int *a,int *b){reads++;*a=cur;*b=duration;return available;}
static void widget_invalidate_force(void *a,void *b){(void)a;(void)b;paints++;}
'''
checks = r'''
int main(void) {
    assert(mb_progress_width(-1,100)==0);
    assert(mb_progress_width(2,0)==0);
    assert(mb_progress_width(2,-1)==0);
    assert(mb_progress_width(INT_MAX,INT_MAX)==0);
    assert(mb_progress_width(0,100)==0);
    assert(mb_progress_width(50,100)==MB_TEXT_W/2);
    assert(mb_progress_width(100,100)==MB_TEXT_W);
    assert(mb_progress_width(101,100)==MB_TEXT_W);
    assert(mb_progress_width(INT_MAX/MB_TEXT_W-1,INT_MAX/MB_TEXT_W)==MB_TEXT_W-1);
    assert(mb_progress_width(1,INT_MAX/MB_TEXT_W+1)==0);
    for(int n=1;n<1000;n++)
        for(int i=0;i<=n;i++) assert(mb_progress_width(i,n)==i*MB_TEXT_W/n);
    mb.surface=1; cur=50; mb_progress_update();
    assert(reads==0 && paints==0);
    mb.surface=2; mb_progress_update();
    assert(reads==1 && paints==1 && mb.progress_px==MB_TEXT_W/2);
    for(int i=0;i<1000;i++) mb_progress_update();
    assert(reads==1001 && paints==1);
    cur=20; mb_progress_update();
    assert(mb.progress_px==MB_TEXT_W/5 && paints==2);
    available=0; mb_progress_update();
    assert(mb.progress_px==0 && paints==3);
    available=1; mb.radio=1; int old=reads; mb_progress_update();
    assert(reads==old && paints==3);
    mb.radio=0; mb_progress_update();
    assert(mb.progress_px==MB_TEXT_W/5);
    available=-1; mb_progress_update();
    assert(mb.progress_px==0);
    available=2; old=paints; mb_progress_update();
    assert(mb.progress_px==0 && paints==old);
    available=1; mb_progress_update();
    assert(mb.progress_px==MB_TEXT_W/5);
    mb.radio=1; old=reads; int before=paints; mb_progress_update();
    assert(mb.progress_px==0 && reads==old && paints==before+1);
    mb_progress_update();
    assert(reads==old && paints==before+1);
    mb.radio=0; cur=100; mb_progress_update();
    assert(mb.progress_px==MB_TEXT_W);
    old=reads; before=paints;
    for(int i=0;i<100;i++) {
        mb.surface=1; mb_progress_update();
        assert(mb.progress_px==0);
        mb.surface=2; mb_progress_update();
        assert(mb.progress_px==MB_TEXT_W);
    }
    assert(reads==old+100 && paints==before+200);
    printf("PASS: 500499 duration/position pairs; unchanged ticks; invalid status; radio; 100 helper surface cycles; reads=%d paints=%d\n", reads, paints);
}
'''
with tempfile.TemporaryDirectory() as td:
    c = pathlib.Path(td) / "progress.c"
    exe = pathlib.Path(td) / "progress"
    c.write_text(f"#define MB_TEXT_W {width}\n" + prefix + helpers + checks)
    subprocess.run(["cc", "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror",
                    "-fsanitize=undefined", str(c), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
