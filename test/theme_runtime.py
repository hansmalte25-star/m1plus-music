#!/usr/bin/env python3
"""Compile the actual surface lifecycle functions on a host C compiler.

AWTK events and widget operations are stubs; file persistence, cached selection,
blur allocation and the lifecycle code are real. No firmware is executed.
Run: python test/theme_runtime.py (CC may name another host C compiler).
"""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def source(name):
    return (ROOT / 'patch' / name).read_text()


def function(src, signature):
    start = src.index(signature)
    opening = src.index('{', start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (src[end] == '{') - (src[end] == '}')
        end += 1
    return src[start:end] + '\n'


def main():
    sys.path.insert(0, str(ROOT / 'tools'))
    import matte_assets as matte
    import palette
    from importlib.util import spec_from_file_location, module_from_spec
    spec = spec_from_file_location('matte_checks', ROOT / 'test' / 'matte_assets.py')
    checks = module_from_spec(spec)
    spec.loader.exec_module(checks)
    for name in matte.asset_names():
        assert palette.accent_kind(name) is None, name
    for name, rgb in [('neutral', palette.NEUTRAL_FILL), *palette.ACCENT_RGB.items()]:
        for surface in (matte.SURFACE, matte.PRESSED):
            assert checks.contrast(rgb, surface) >= 3, (name, surface)
        print(f'{name}: surface {checks.contrast(rgb, matte.SURFACE):.3f}:1, pressed {checks.contrast(rgb, matte.PRESSED):.3f}:1', flush=True)
    p, h, m, l, c, v = map(source, ('palette.c', 'home.c', 'minibar.c', 'lockscreen.c', 'common.c', 'viewsort.c'))
    offsets = source('offsets.inc')
    constants = '\n'.join(re.search(r'^#define ' + name + r'\s+.*$', offsets, re.M).group()
                          for name in ('MB_HW', 'MB_HH', 'MB_R', 'EVT_BEFORE_PAINT', 'EVT_SCROLL', 'EVT_POINTER_DOWN', 'EVT_POINTER_UP', 'EVT_POINTER_ABORT', 'VS_GLASS_FMT', 'ACC_COUNT', 'RET_OK', 'RET_REPEAT')) + '\n'
    blur_type = re.search(r'typedef struct \{\n    unsigned \*pl;.*?\} mb_blur_t;', source('minibar.h'), re.S).group() + '\n'
    with tempfile.TemporaryDirectory() as tmp:
        src = '''#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/stat.h>
'''+constants+blur_type+f'''#define DATA_DIR "{tmp}"
#define SET_DIR DATA_DIR "/m1plus"
#define SURFACE_FILE SET_DIR "/appearance-surface"
#define BG_FILE SET_DIR "/appearance-background"
#define ACCENT_FILE SET_DIR "/appearance-accent"
#define KILL_SD DATA_DIR "/kill-sd"
#define KILL_DATA DATA_DIR "/kill-data"
#define BAD_NOTE DATA_DIR "/bad"
#define MB_BLUR_OFF DATA_DIR "/noblur"
#define HOME_TMP_MAX 416
'''+'''
static int reads, allocs, frees, bindings, invalidations, fail_registration, fail_alloc;
static int count_open(const char *path, int flags, int mode) {
    if (!strcmp(path, SURFACE_FILE) && flags == O_RDONLY) reads++;
    return open(path, flags, mode);
}
static void *count_calloc(size_t n, size_t s) {
    if (fail_alloc) return NULL;
    void *p = calloc(n, s); if (p) allocs++; return p;
}
static void count_free(void *p) { if (p) frees++; free(p); }
#define open count_open
#define calloc count_calloc
#define free count_free
'''+h[h.index('static int hm_exists'):h.index('/* Opt-in log')]+function(h,'int home_set_digit(')+function(h,'int home_off(')+'''
enum {PAL_BLACK, PAL_LIGHT, PAL_TINTED};
static struct {int read,mode,day,on,tint_on,acc,acc_on;} pal={.read=1};
static int day, applications;
static void pal_load(void) {pal.read=1;}
static int pal_day(void) {return day;}
static void pal_apply(void) {applications++;}
static void pal_arm(void) {}
#define RGBW(x) (x)
#define ROLE_PROGRESS 0
#define ACC_NEUTRAL_WORD 0
#define MATTE_LIGHT_ACC 55
static unsigned pal_accent_color(int x) {return (unsigned)x;}
static int pal_accent(void) {return pal.acc_on;}
static unsigned pal_map(unsigned x) {return x;}
static unsigned pal_mix(unsigned b,unsigned a,unsigned p) {(void)b;(void)p;return a;}
void minibar_surface_refresh(void);
void lockscreen_surface_refresh(void);
int pal_surface_saved(void);
int pal_matte(void);
int pal_matte_player(void);
void pal_surface_style(void *, const char *, const char *);
static void pal_surface_windows(void);
'''+''.join(function(p, sig) for sig in ('int pal_light(', 'int pal_background(', 'static int pal_refresh(',
            'static int pal_tick(', 'int pal_bg_set(', 'int pal_accent_set('))+p[p.index('static struct {\n    int loaded, saved;'):]+'''
'''
        # Insert widget stubs before the extracted style function.
        stubs = '''struct card {char images[6][24], icons[3][32];int sensitive;};
static const char *const keys[6] = {"style:normal:bg_image", "style:pressed:bg_image", "style:over:bg_image", "style:focused:bg_image", "style:disable:bg_image", "style:selected:bg_image"};
static int widget_set_prop_str(void *w,const char *key,const char *image) {
    struct card *c = w;
    for (int i=0;i<6;i++) if (!strcmp(key,keys[i])) {strcpy(c->images[i],image);return 0;}
    static const char *const ikeys[] = {"style:normal:icon", "style:over:icon", "style:pressed:icon"};
    for (int i=0;i<3;i++) if (!strcmp(key,ikeys[i])) {strcpy(c->icons[i],image);return 0;}
    assert(0);return -1;
}
static void widget_set_sensitive(void *w,int live) {((struct card *)w)->sensitive=live;}
static int widget_invalidate_force(void *w,void *r) {(void)w;(void)r;invalidations++;return 0;}
static int widget_on(void *w,int event,int (*fn)(void*,void*),void *ctx) {
    (void)w;(void)event;(void)fn;(void)ctx;bindings++;return !fail_registration;
}
static struct {void *win,*card,*play,*pause,*next,*sv; int surface,blur_bound,progress_px;unsigned progress_color;mb_blur_t bl;} mb;
static struct {void *win,*card,*play,*next;int mini,surface,blur_bound,playing,radio;mb_blur_t bl;} lk;
static int mb_on_before_paint(void *a,void *b) {(void)a;(void)b;return 0;}
static int mb_on_scroll(void *a,void *b) {(void)a;(void)b;return 0;}
static int mb_on_touch(void *a,void *b) {(void)a;(void)b;return 0;}
static int lk_on_before_paint(void *a,void *b) {(void)a;(void)b;return 0;}
static int lk_on_touch(void *a,void *b) {(void)a;(void)b;return 0;}

'''
        src=src.replace('void pal_surface_style(void *card, const char *normal, const char *pressed) {',stubs+'\nvoid pal_surface_style(void *card, const char *normal, const char *pressed) {')
        src += function(c,'unsigned m1_isqrt(')
        for signature in ('static unsigned mb_inset(', 'static void mb_blur_init(', 'int mb_blur_alloc(', 'void mb_blur_enable(', 'void mb_blur_free(', 'static void mb_blur_setup(', 'void minibar_surface_refresh('):
            src += function(m, signature)
        for signature in ('static const char *lk_matte_icon(', 'static void lk_play_look(', 'static void lk_next_icons(', 'static void lk_next_radio(', 'static void lk_blur_setup(', 'void lockscreen_surface_refresh('):
            src += function(l, signature)
        src += '''typedef struct {int rows;void *card;} vs_t;
'''+function(v,'static void vs_surface(')+'''
#undef open
#undef calloc
#undef free
static void file(const char *p,const char *text) {
    int fd=open(p,O_WRONLY|O_CREAT|O_TRUNC,0644);assert(fd>=0);
    assert(write(fd,text,strlen(text))==(ssize_t)strlen(text));assert(close(fd)==0);
}
static void style_is(struct card *c,const char *normal,const char *pressed) {
    for(int i=0;i<6;i++)assert(!strcmp(c->images[i],i==1?pressed:normal));
}
int main(int argc, char **argv) {
    if(argc==3) {
        int wanted=argv[2][0]-'0';
        if(!strcmp(argv[1],"save")) {
            assert(pal_surface_set(wanted)==wanted);
        } else {
            assert(!strcmp(argv[1],"read")&&reads==0);
            assert(pal_surface_saved()==wanted&&reads==1);
            for(int mode=0;mode<4;mode++) {
                pal.mode=mode; pal_refresh();
                assert(pal_matte_player()==!wanted);
                assert(pal_matte()==(!wanted&&mode!=2));
            }
            assert(reads==1&&allocs==0&&frees==0);
        }
        return 0;
    }
    struct card a={0},b={0},play={0},next={0},menu={0};
    vs_t v={5,&menu};
    assert(pal_surface_saved()==0 && reads==1);
    for(int i=0;i<1000;i++)assert(pal_surface_saved()==0);
    assert(reads==1);
    assert(pal_matte());
    for(int mode=0;mode<4;mode++) {
        pal.mode=mode; pal_refresh(); assert(pal_matte_player() && pal_matte()==(mode!=2));
    }
    pal.mode=0; pal_refresh();
    file(KILL_SD,"");assert(!pal_matte());unlink(KILL_SD);
    file(KILL_DATA,"");assert(!pal_matte());unlink(KILL_DATA);
    file(BAD_NOTE,"");assert(!pal_matte());unlink(BAD_NOTE);
    assert(pal_matte());
    mb.win=mb.card=&a;mb.play=mb.pause=mb.next=mb.sv=&a;
    lk.win=lk.card=&b;lk.play=&play;lk.next=&next;lk.mini=1;lk.playing=0;next.sensitive=1;
    minibar_surface_refresh();lockscreen_surface_refresh();
    style_is(&a,"mb_matte","mb_matte_down");style_is(&b,"lk_card_matte","lk_card_matte");
    assert(!mb.bl.on&&!lk.bl.on&&allocs==0&&bindings==0);
    assert(!strcmp(play.icons[0],"lk_card_mb_play")&&!strcmp(play.icons[2],"lk_card_mb_play_down"));
    assert(!strcmp(next.icons[0],"lk_card_mb_next")&&next.sensitive==1);
    lk.playing=1;lk_play_look(1);assert(!strcmp(play.icons[0],"lk_card_mb_pause"));
    lk.radio=1;lk_play_look(1);lk_next_radio(0);
    assert(!strcmp(play.icons[0],"lk_card_mb_stop")&&!strcmp(next.icons[0],"lk_card_mb_next_off")&&!next.sensitive);
    lk.radio=0;lk.playing=0;lk_play_look(0);lk_next_radio(1);
    vs_surface(&v);style_is(&menu,"vs_matte5","vs_matte5");
    assert(pal_surface_set(1)==1&&pal_surface_saved()==1);
    style_is(&a,"mb_glass","mb_glass_down");style_is(&b,"mb_glass","mb_glass");
    assert(mb.bl.on&&lk.bl.on&&allocs==2&&bindings==21);
    assert(!strcmp(play.icons[0],"mb_play")&&!strcmp(next.icons[0],"mb_next")&&next.sensitive);
    vs_surface(&v);style_is(&menu,"vs_glass5","vs_glass5");
    int first_bindings=bindings,first_reads=reads;
    for(int i=0;i<100;i++) {
        assert(pal_surface_set(0)==0);assert(!mb.bl.pl&&!lk.bl.pl&&!mb.bl.on&&!lk.bl.on);
        assert(pal_surface_set(1)==1);assert(mb.bl.pl&&lk.bl.pl&&mb.bl.on&&lk.bl.on);
    }
    assert(bindings==first_bindings&&reads==first_reads&&allocs-frees==2);
    int paints=invalidations;
    assert(mkdir(SURFACE_FILE ".tmp",0700)==0);
    assert(pal_surface_set(0)==-1&&pal_surface_saved()==1&&invalidations==paints);
    assert(rmdir(SURFACE_FILE ".tmp")==0);
    assert(pal_surface_set(-1)==-1&&pal_surface_set(2)==-1);
    assert(pal_surface_set(0)==0&&allocs==frees);
    assert(pal_bg_set(1)==1&&!mb.bl.on&&!lk.bl.on); /* Tinted + Neutral is effective Black. */
    mb.progress_px=65;
    int color_paints=invalidations;
    assert(pal_accent_set(1)==1&&!mb.bl.on&&!lk.bl.on&&pal_matte());
    assert(mb.progress_px==65&&mb.progress_color==1&&invalidations==color_paints+1);
    assert(pal_accent_set(0)==0&&!mb.bl.on&&!lk.bl.on);
    assert(pal_bg_set(3)==3&&!mb.bl.on&&!lk.bl.on); /* Auto at night. */
    day=1; int applied=applications; pal_tick(NULL);
    assert(applications==applied+1&&!mb.bl.on&&!lk.bl.on&&!pal_matte()&&pal_matte_player());
    pal_tick(NULL); assert(applications==applied+1);
    vs_surface(&v);style_is(&menu,"vs_glass5","vs_glass5");
    style_is(&a,"mb_matte","mb_matte_down");style_is(&b,"lk_card_matte","lk_card_matte");
    day=0; pal_tick(NULL);
    assert(applications==applied+2&&!mb.bl.on&&!lk.bl.on);
    assert(pal_bg_set(2)==2&&!mb.bl.on&&!lk.bl.on&&!pal_matte()&&pal_matte_player());
    assert(pal_bg_set(0)==0&&!mb.bl.on&&!lk.bl.on);
    assert(bindings==first_bindings&&allocs==frees);
    file(MB_BLUR_OFF,"");assert(pal_surface_set(1)==1&&!mb.bl.on&&!lk.bl.on);unlink(MB_BLUR_OFF);
    assert(pal_surface_set(0)==0);
    fail_alloc=1;assert(pal_surface_set(1)==1&&!mb.bl.on&&!lk.bl.on);fail_alloc=0;
    assert(pal_surface_set(0)==0);
    /* A new window whose first blur registration fails never registers again. */
    mb.blur_bound=0;lk.blur_bound=0;fail_registration=1;
    assert(pal_surface_set(1)==1&&!mb.bl.pl&&!lk.bl.pl&&mb.blur_bound==-1&&lk.blur_bound==-1);
    fail_registration=0;first_bindings=bindings;
    assert(pal_surface_set(0)==0&&pal_surface_set(1)==1&&bindings==first_bindings&&allocs==frees);
    assert(unlink(SURFACE_FILE)==0);pal_surface_reload();assert(pal_surface_saved()==0);
    file(SURFACE_FILE,"11");pal_surface_reload();assert(pal_surface_saved()==0);
    file(SURFACE_FILE,"1");pal_surface_reload();assert(pal_surface_saved()==1);
    /* Detached windows must not be touched. */
    mb_blur_free(&mb.bl);mb_blur_free(&lk.bl);mb.win=lk.win=NULL;
    paints=invalidations;assert(pal_surface_set(0)==0&&invalidations==paints&&allocs==frees);
    puts("PASS: cached selection (1000 reads, one file open), real atomic saves, invalid values, guard, effective Black, accent and Auto transitions, background fallbacks");
    puts("PASS: 100 Matte/Frosted cycles, six widget states, both resident bars, reopened sort menu, no duplicate registrations or live blur allocations after cleanup");
    puts("PASS: failed save, missing/invalid setting reload, blur kill switch, allocation/registration failure, detached-window no-op");
    printf("Host counters: %d blur allocations, %d frees, %d registration attempts, %d invalidations\\n",allocs,frees,bindings,invalidations);
    return 0;
}
'''
        cfile, exe = Path(tmp)/'theme.c', Path(tmp)/'theme-test'
        cfile.write_text(src)
        subprocess.run([os.environ.get('CC','cc'), '-std=c11', '-Wall', '-Wextra', '-Werror', '-fsanitize=undefined', str(cfile), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
        for value in ('1', '0'):
            subprocess.run([str(exe), 'save', value], check=True)
            subprocess.run([str(exe), 'read', value], check=True)
        print("PASS: Frosted and Matte survive independent process restarts in all background modes "
              "(host, not a physical reboot)")


if __name__ == '__main__':
    main()
