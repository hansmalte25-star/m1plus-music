#!/usr/bin/env python3
"""Host regression tests of the changed functions with controlled device stubs."""
from pathlib import Path
import subprocess, tempfile, re, os
root = Path(__file__).resolve().parents[1] / 'patch'
def fn(file, name):
    s=(root/file).read_text()
    m=re.search(r'(?m)^(?:static )?(?:void|int) '+name+r'\([^;{}]*\)\s*\{',s)
    assert m, name
    p=m.end(); depth=1
    while depth:
        depth+=(s[p]=='{')-(s[p]=='}');p+=1
    return s[m.start():p]+'\n'
head='''#include <assert.h>
#include <stdio.h>
#include <string.h>
#define RET_OK 0
#define DM_START_MS 8000u
#define DM_TICK_MS 30u
#define POD_DARK_MS 1000u
#define TR(s) (s)
static struct job {int manual;} job;
static struct {void *win; struct job *job; unsigned timer,t0,day,fail_day; int fg,on,shown,have,load,restore_tried,down;} dm;
static int dm_regen_req, mounted, busy, toasts, starts, cancels, saved, reads, reject_timer;
static unsigned now, delay;
static int m1_card_mounted(void){return mounted;}
static unsigned dm_today(void){return 20600;}
static unsigned time_now_ms(void){return now;}
static int m1_screen_lit(void){return 1;}
static void pod_toast(const char*s){assert(s);++toasts;}
static void dm_busy(int b){busy=b;}
static void dm_busy_pulse(void){}
static void dm_status_hide(void){}
static void dm_job_cancel(void){++cancels;dm.job=0;}
static void m1_timer_stop(unsigned *t){*t=0;}
static unsigned timer_add(int(*f)(const void*),void*p,unsigned ms){(void)f;(void)p;delay=ms;return reject_timer?0:1;}
static int dm_load(void){++reads;if(saved){dm.day=20600;return 1;}return 0;}
static void dm_apply(void){dm.shown=dm.have&&dm.on;}
static void dm_load_art(void){dm.load=0;}
static void dm_step(void){}
static void dm_job_start(int a){(void)a;++starts;job.manual=dm_regen_req;dm_regen_req=0;dm.job=&job;}
static void dm_kick(void);
static void dm_unarm(void);
'''
body=''.join(fn('dailymix.c',n) for n in ('dm_on_remix','dm_need','dm_unarm'))+'static int dm_tick(const void*);\n'+''.join(fn('dailymix.c',n) for n in ('dm_kick','dm_work','dm_tick'))
cover='''typedef struct {unsigned n; unsigned char *state;} cc_cmap_t;
#define CMAP_NONE 2
'''+fn('covercache.c','cc_cmap_retry_missing')
search='''#define SBA_OK 0
static struct {int src,nterms,rc,srch,sgen,cp,sv,nrows,loaded;const char *typed,*query;} se;
static int searches, loads, valid=1;
static void se_set_query(const char *s){se.query=s;se.nterms=!!*s;}
static void se_free_data(void){}
static int sba_search(const char*s){(void)s;return 0;}
static int sba_gen(void){return 0;}
static int sba_cover_gen(void){return 0;}
static void ls_cover_end(int*p){(void)p;}
static void widget_set_prop_int(int w,const char*s,int i){(void)w;(void)s;(void)i;}
static void se_grids_reset(void){}
static void se_layout(void){}
static void se_redraw(void){}
static void se_kick(void){}
static int se_valid(void){return valid;}
static void se_load(void){++loads;se.loaded=1;}
static void se_search(void){++searches;}
static void se_build(void){}
'''+fn('search.c','se_apply')
playlist = """#define MIX_SONGS 25
#define CLASS_ALL_SONGS 0xf001
#define F_OK 0
static struct list {unsigned n;const char *r[25];} library={2,{"first","second"}}, copy;
static unsigned count=3;static int picker_calls, cleared, rejected;
static unsigned dm_paths(const char **p){p[0]="second";p[1]="missing";p[2]="first";return count;}
static void *dm_rows(const char *const *p,unsigned n){(void)p;(void)n;return &library;}
static void dm_mix_find(void *p,const char *const *paths,unsigned n,unsigned *at){struct list*l=p;for(unsigned i=0;i<n;++i){at[i]=~0u;for(unsigned j=0;j<l->n;++j)if(!strcmp(paths[i],l->r[j]))at[i]=j;}}
static void *_create_deque(const char *s){assert(!strcmp(s,"stSongInfo"));return &copy;}
static void deque_init(void *p){((struct list*)p)->n=0;}
static void *deque_at(void*p,unsigned i){return (void*)((struct list*)p)->r[i];}
static void _deque_push_back(void*p,void*r){struct list*l=p;l->r[l->n++]=r;}
static int access(const char*p,int m){(void)m;return !strcmp(p,"missing");}
static void dm_rows_done(void){cleared=1;}
static void deque_destroy(void*p){assert(p==&copy);copy.n=0;}
static int picker_open_list(int cls,void*p,unsigned n,const unsigned char*sel){struct list*l=p;assert(cleared&&cls==CLASS_ALL_SONGS&&n==2&&l->n==2&&*sel==3);assert(!strcmp(l->r[0],"second")&&!strcmp(l->r[1],"first"));++picker_calls;return rejected?-1:1;}
"""+fn('dailymix.c','dm_add_playlist')+fn('dailymix.c','dm_on_playlist')
main='''int main(void){
 dm.win=&dm;dm.on=dm.fg=1; now=100; dm_kick();assert(delay==1000);assert(!starts);
 now=45000;dm_tick(0);assert(dm.timer&&delay>=5000&&!starts&&!reads);
 mounted=1;saved=1;now+=delay;dm_tick(0);assert(dm.have&&dm.restore_tried&&dm.shown&&reads==1&&!starts);
 dm_tick(0);assert(!dm.load&&!starts);dm_tick(0);assert(!starts&&reads==1);puts("PASS: late mount restores saved mix before generation; no same-day job");
 dm.job=&job;job.manual=0;dm_on_remix(0,0);assert(cancels==1&&busy&&dm_regen_req&&dm.timer);
 dm_tick(0);assert(job.manual&&starts==1&&!dm_regen_req);dm_on_remix(0,0);assert(cancels==1);puts("PASS: Remix replaces automatic job; repeated manual tap coalesced");
 dm.job=0;reject_timer=1;dm_on_remix(0,0);assert(!busy&&!dm_regen_req&&toasts==1);mounted=0;dm_on_remix(0,0);assert(toasts==2);puts("PASS: timer and missing-card errors are reported");
 memset(&dm,0,sizeof dm);dm.win=&dm;dm.on=dm.fg=1;mounted=1;saved=0;reject_timer=0;dm_work();assert(dm.restore_tried&&starts==2);puts("PASS: no saved mix permits generation");
 unsigned char states[]={0x99,0x06};cc_cmap_t map={6,states};cc_cmap_retry_missing(0);cc_cmap_retry_missing(&map);assert(states[0]==0x11&&states[1]==0x04);puts("PASS: cover retry clears only negative probes");
 se.typed="";se_apply();assert(loads==0);se.typed="a";se_apply();assert(loads==1);se.typed="ab";se_apply();assert(loads==1);valid=0;se_apply();assert(loads==2);puts("PASS: empty search avoids cold load; real and invalidated queries load");
 dm.shown=1;dm_on_playlist(0,0);assert(picker_calls==1&&!copy.n);rejected=1;dm_on_playlist(0,0);assert(picker_calls==2&&toasts==3);puts("PASS: Playlist forwards available tracks in mix order and handles picker refusal");
 return 0;
}
'''
with tempfile.TemporaryDirectory() as td:
    src=Path(td)/'test.c';exe=Path(td)/'test';src.write_text(head+body+cover+search+playlist+main)
    subprocess.run([os.environ.get('CC','cc'),'-std=c11','-Wall','-Wextra','-Werror','-fsanitize=undefined',str(src),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
