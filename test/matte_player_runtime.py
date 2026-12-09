#!/usr/bin/env python3
"""Exercise real Home Matte work/tick/paint control flow with stock API stubs."""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'test'))
from theme_runtime import function
source = (ROOT / 'patch/minibar.c').read_text()
offsets = (ROOT / 'patch/offsets.inc').read_text()
constants = '\n'.join(re.search(r'^#define ' + n + r'\s+.*$', offsets, re.M).group()
                      for n in ('MB_TEXT_X', 'MB_TEXT_W', 'MB_H', 'MB_TICK_MS', 'MB_PLAYING',
                                'FNV_SEED', 'RET_OK', 'RET_REPEAT', 'EVENT_PAINT_CANVAS'))
prefix = r'''
#include <assert.h>
#include <stdio.h>
#include <stddef.h>
#include <string.h>
#define MB_HASH_PRIME 16777619u
#define RD_FAV_MAX 200
#define POD_DARK_MS 1000
static struct {
    void *win,*bar,*card,*play,*pause;
    int shown,playing,surface,radio,progress_px,recent_pending,rlogo;
    unsigned key,rkey,progress_color,timer,interval;
    struct {int settle;unsigned fkey;} art;
    struct {int fix;} bl;
} mb;
static int reads,invalidates,draws,covers,labels,live=1,lit=1,radio,has_track=1;
static int status=MB_PLAYING,available=1,elapsed=80,total=100,track=1;
static int next_live=1,stop_glyph,rect_width,interval_changes;
static unsigned ink;
static int get_playtimeandlength(int *a,int *b){reads++;*a=elapsed;*b=total;return available;}
static void widget_invalidate_force(void *a,void *b){(void)a;(void)b;invalidates++;}
static void m1_show(void *a,int b){(void)a;(void)b;}
static void mb_pad(int a){(void)a;}
static void mb_next_look(int a){next_live=a;}
static void mb_pause_look(int a){stop_glyph=a;}
static void *cc_playing(void){return has_track?&track:NULL;}
static unsigned mb_track_key(void *p){return (unsigned)*(int*)p;}
static int recent_note(void *p){(void)p;return 0;}
static void recent_refresh(void){}
static void mb_labels(void *p){(void)p;labels++;}
static void mb_cover(void *p,int first){(void)p;(void)first;covers++;}
static void mb_settle(void *p){(void)p;}
static int mb_radio_active(void){return radio;}
static int mb_radio_playing(void){return 1;}
static int mclGetPlayStatus(void){return status;}
static int mb_live(void){return live;}
static int m1_screen_lit(void){return lit;}
static int timer_modify(unsigned t,unsigned w){(void)t;(void)w;interval_changes++;return RET_OK;}
static void mb_art_paint(void *a,void *b){(void)a;(void)b;}
static void canvas_set_fill_color(void *c,unsigned v){(void)c;ink=v;}
static void canvas_fill_rect(void *c,int x,int y,int w,int h){
    (void)c;assert(x==MB_TEXT_X && y==MB_H-5 && h==2);assert(w>0 && w<=MB_TEXT_W);rect_width=w;draws++;
}
typedef struct {int n;} rd_list_t;
static const rd_list_t stations={1};
static const rd_list_t *rd_list(void){return &stations;}
static int rd_at(void){return 0;}
static const char *rd_url(const rd_list_t *l,int a){(void)l;(void)a;return "radio";}
static unsigned cc_fnv(unsigned h,const char *s){while(*s)h=(h^(unsigned char)*s++)*MB_HASH_PRIME;return h;}
static int rd_state(void){return 1;}
static unsigned rd_meta_serial(void){return 0;}
static const char *rd_error(void){return "";}
static void mb_radio_labels(const rd_list_t *l,int a){(void)l;(void)a;labels++;}
static void mb_fav(const rd_list_t *l,int a,char *p,size_t n){(void)l;(void)a;(void)n;*p=0;}
static unsigned rd_logo_hash(const char *p){(void)p;return 0;}
static int rd_logo_file(unsigned h,char *p,size_t n){(void)h;(void)p;(void)n;return 0;}
static int rd_logo_running(void){return 0;}
static void rd_logo_start(const char *p){(void)p;}
static void mb_radio_cover(void){covers++;}
'''
checks = r'''
static void paint(void) {
    union {void *align;unsigned char bytes[EVENT_PAINT_CANVAS+sizeof(void*)];} event={0};
    void *canvas=&track;
    memcpy(event.bytes+EVENT_PAINT_CANVAS,&canvas,sizeof canvas);
    int before=reads;
    assert(mb_on_paint(NULL,event.bytes)==RET_OK && reads==before);
}
int main(void) {
    mb.win=&track;mb.surface=2;mb.progress_color=0xff112233;mb.timer=1;
    assert(mb_tick(NULL)==RET_REPEAT && mb.shown && reads==0 && mb.progress_px==0);
    paint();assert(draws==0);
    mb_tick(NULL);assert(reads==1 && mb.progress_px==104);
    paint();assert(draws==1 && rect_width==104 && ink==mb.progress_color);
    track=2;mb_tick(NULL);assert(reads==1 && mb.progress_px==0 && labels==2);
    paint();assert(draws==1);
    elapsed=5;mb_tick(NULL);assert(reads==2 && mb.progress_px==6);
    status=3;mb_tick(NULL);assert(!mb.playing && mb.progress_px==6);
    status=MB_PLAYING;elapsed=50;mb_tick(NULL);assert(mb.playing && mb.progress_px==65);
    radio=1;int old=reads;mb_tick(NULL);assert(reads==old && !mb.progress_px && !next_live && stop_glyph);
    paint();assert(draws==1);mb_tick(NULL);assert(reads==old);
    radio=0;mb_tick(NULL);assert(reads==old && !mb.progress_px && next_live && !stop_glyph);
    mb_tick(NULL);assert(reads==old+1 && mb.progress_px==65);
    available=0;mb_tick(NULL);assert(!mb.progress_px);
    available=1;mb_tick(NULL);assert(mb.progress_px==65);
    lit=0;old=reads;track=3;mb_tick(NULL);assert(reads==old && mb.interval==POD_DARK_MS);
    lit=1;mb_tick(NULL);assert(reads==old && !mb.progress_px && mb.interval==MB_TICK_MS);
    mb_tick(NULL);assert(reads==old+1 && mb.progress_px==65);
    mb.surface=1;old=reads;mb_tick(NULL);paint();assert(reads==old && draws==1 && !mb.progress_px);
    mb.surface=2;mb_tick(NULL);assert(mb.progress_px==65);
    old=reads;int inv=invalidates;
    for(int i=0;i<10000;i++){mb_tick(NULL);paint();}
    assert(reads==old+10000 && invalidates==inv && draws==10001);
    has_track=0;mb_tick(NULL);paint();assert(!mb.shown && !mb.progress_px && draws==10001);
    has_track=1;old=reads;mb_tick(NULL);assert(mb.shown && reads==old && !mb.progress_px);
    live=0;assert(mb_tick(NULL)==RET_OK && !mb.timer && reads==old);
    assert(mb_on_paint(NULL,NULL)==RET_OK);
    printf("PASS: actual work/tick/paint, track transition, radio, pause/seek, dark/wake, hide, Frosted; 10000 steady ticks, zero extra invalidations; reads=%d draws=%d interval changes=%d\n",reads,draws,interval_changes);
}
'''
functions = ('static void mb_hide(', 'static void mb_show(', 'static int mb_progress_width(',
             'static void mb_progress_set(', 'static void mb_progress_update(', 'static int mb_on_paint(',
             'static void mb_glyph(', 'static void mb_work_radio(', 'static void mb_work(', 'static int mb_tick(')
with tempfile.TemporaryDirectory() as td:
    c = Path(td) / 'player.c'
    exe = Path(td) / 'player'
    c.write_text(constants + '\n' + prefix + '\n'.join(function(source, f) for f in functions) + checks)
    subprocess.run([os.environ.get('CC','cc'), '-std=c99','-O2','-Wall','-Wextra','-Werror',
                    '-fsanitize=undefined','-fno-sanitize-recover=undefined',str(c),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
