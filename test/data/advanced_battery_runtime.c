/* Host double only: no stock addresses, no hardware or real settings writes. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <fcntl.h>
#include "battery.h"
#include "power.h"
#define KILL_SD "/mnt/mmc/m1plus-off"
#define RET_OK 0
#define W_X 0
#define W_Y 4
#define W_W 8
#define W_H 12
#define TR(key) (key)

typedef struct Widget {
    int x, y, w, h;
    struct Widget *parent;
    const char *name;
    int visible, font, value;
    unsigned text[16];
    char image[32], layout[48];
} Widget;
static Widget widgets[64];
static int nw, changes, fail_image, repaints, paints, wakes, darks;
static Widget *wm, *bar, *dd, *lk;
static void *system_bar;
static int capacity, external, usb, dac, pmu, headset, killed, stock_cap = 40;
static unsigned char flag, light = 1, time24;
#define SYSTEM_BAR ((uintptr_t)&system_bar)
#define POWER_CAPACITY ((uintptr_t)&capacity)
#define POWER_EXT ((uintptr_t)&external)
#define POWER_USBSTATE ((uintptr_t)&usb)
#define POWER_FLAG ((uintptr_t)&flag)
#define USBDAC_CHARGEFLAG ((uintptr_t)&dac)
#define PMUCHARGE_STATUS ((uintptr_t)&pmu)
#define HEADSET_OUTPUT ((uintptr_t)&headset)
#define BACKLIGHT_STATUS ((uintptr_t)&light)
#define TIME_24H ((uintptr_t)&time24)
static const char *gauge, *volt, *status, *percentage;
static char style_file[16];
static int style_exists, write_fail, writes, toasts, gauge_reads, status_reads;
static int charge_ticks, charge_pct, charge_killed, history_ticks, scrobble_ticks, sync_ticks;
static const char *files[6];
static int fake_open(const char *path, int flags, int mode) {
    (void)flags; (void)mode;
    const char *data = NULL;
    int fd = 0;
    if (!strcmp(path, BP_STYLE_FILE)) { fd = 1; data = style_exists ? style_file : NULL; }
    else if (!strcmp(path, BP_FILE)) { fd = 2; data = percentage; }
    else if (!strcmp(path, BP_GAUGE)) { fd = 3; data = gauge; gauge_reads++; }
    else if (!strcmp(path, BP_VOLT)) { fd = 4; data = volt; }
    else if (!strcmp(path, PWR_STATUS)) { fd = 5; data = status; status_reads++; }
    if (!data) return -1;
    files[fd] = data;
    return fd;
}
static int fake_read(int fd, void *b, unsigned n) {
    size_t len = strlen(files[fd]);
    if (len > n) len = n;
    memcpy(b, files[fd], len);
    return (int)len;
}
static int fake_close(int fd) { (void)fd; return 0; }
static int fake_access(const char *path, int mode) { (void)path; (void)mode; return killed ? 0 : -1; }
#define open fake_open
#define read fake_read
#define close fake_close
#define access fake_access
#define F_OK 0
static int home_write_atomic(const char *path, const char *text) {
    if (!strcmp(path, BP_FILE)) { percentage = text[0] == '1' ? "1\n" : "0\n"; return 0; }
    assert(!strcmp(path, BP_STYLE_FILE));
    writes++;
    if (write_fail == 1) return -1;
    strcpy(style_file, text); style_exists = 1;
    if (write_fail == 2) { write_fail = 0; return -1; } /* rename happened, directory sync failed */
    return 0;
}
static void pod_toast(const char *text) { assert(!strcmp(text, "Storage unavailable")); toasts++; }
static Widget *add(Widget *parent, const char *name, int shown) {
    assert(nw < (int)(sizeof widgets / sizeof *widgets));
    Widget *w = &widgets[nw++];
    memset(w, 0, sizeof *w); w->parent = parent; w->name = name; w->visible = shown; w->font = 18;
    return w;
}
static void *widget_lookup(void *parent, const char *name, int recursive) {
    if (!parent || !name) return NULL;
    for (int i = 0; i < nw; i++) if (widgets[i].parent == parent) {
        if (!strcmp(widgets[i].name, name)) return &widgets[i];
        if (recursive) { void *w = widget_lookup(&widgets[i], name, 1); if (w) return w; }
    }
    return NULL;
}
static int widget_get_visible(void *w) { return ((Widget *)w)->visible; }
static int widget_set_visible(void *w, int on, int recursive) {
    (void)recursive; ((Widget *)w)->visible = on; changes++; return 0;
}
static int widget_move(void *w, int x, int y) { ((Widget *)w)->x=x; ((Widget *)w)->y=y; changes++; return 0; }
static int widget_resize(void *w, int x, int y) { ((Widget *)w)->w=x; ((Widget *)w)->h=y; changes++; return 0; }
static int widget_set_prop_str(void *w, const char *key, const char *value) {
    assert(!strcmp(key, "self_layout")); strcpy(((Widget *)w)->layout, value); changes++; return 0;
}
static const char *widget_get_prop_str(void *w, const char *key, const char *def) {
    assert(!strcmp(key, "image")); return ((Widget *)w)->image[0] ? ((Widget *)w)->image : def;
}
static int image_base_set_image(void *w, const char *name) {
    if (fail_image) return -1;
    strcpy(((Widget *)w)->image, name); changes++; return 0;
}
static int widget_set_prop_int(void *w, const char *key, int value) { assert(!strcmp(key,"value")); ((Widget *)w)->value=value; changes++; return 0; }
static const unsigned *widget_get_text(void *w) { return ((Widget *)w)->text; }
static int widget_set_text_utf8(void *w, const char *s) {
    unsigned *t = ((Widget *)w)->text; while ((*t++=(unsigned char)*s++)) {} changes++; return 0;
}
static void value_set_uint32(unsigned *v, unsigned n) { v[2]=n; }
static int widget_set_style(void *w, const char *key, unsigned *v) {
    if (!strcmp(key,"normal:font_size")) ((Widget *)w)->font=(int)v[2]; changes++; return 0;
}
static int get_battery_capacity(void) { capacity=stock_cap; return capacity; }
static int bp_capacity(void);
static void show_sysbar_face(int arg) { (void)arg; repaints++; bp_capacity(); }
static void *window_manager(void) { return wm; }
static void chg_tick(int off, int p) { charge_ticks++; charge_pct=p; charge_killed=off; }
static void btsync_tick(int off) { (void)off; sync_ticks++; }
static void bh_poll(void) { history_ticks++; }
static void scrobble_auto_tick(void) { scrobble_ticks++; }
static void np_on_wake(void) { wakes++; }
static void lk_on_wake(void) {}
static void bc_on_wake(void) {}
static void np_on_dark(void) { darks++; }
static void lk_on_dark(void) {}
static void bc_on_dark(void) {}
static void widget_invalidate_force(void *w, void *r) { (void)w; (void)r; }
static void window_manager_check_and_layout(void *w) { (void)w; }
static void window_manager_paint(void *w) { (void)w; paints++; }
static int toolSetBackLight(int v) { light=(unsigned char)!!v; return v; }

/* BATTERY_IMPLEMENTATION */

static void face(Widget *w, const char *suffix, int lock) {
    static const char *names[][9] = {
        {"pod_ab","pod_ab_pct","pod_bat_bg","pod_pct","pod_pct_bg","pod_chg_lvl","pod_chg_bolt","pod_chg_bolts",NULL},
        {"pod_ab_dd","pod_ab_pct_dd","pod_bat_bg_dd","pod_pct_dd","pod_pct_bg_dd","pod_chg_lvl_dd","pod_chg_bolt_dd","pod_chg_bolts_dd",NULL},
        {"pod_ab_lk","pod_ab_pct_lk","pod_bat_bg_lk","pod_pct_lk","pod_pct_bg_lk","pod_chg_lvl_lk","pod_chg_bolt_lk","pod_chg_bolts_lk",NULL}
    };
    int i = lock ? 2 : *suffix ? 1 : 0;
    add(w,"img_battery",1); add(w,"pgbar_battery",1);
    for(int k=0;names[i][k];k++) add(w,names[i][k],k==2)->w=26;
    if (lock) add(w,"dclock_date",1)->w=320;
    else { Widget *right=add(w,"view_bar_right",1); right->x=77;right->w=200; add(w,"bar_dclock",1)->x=115; }
}
static void reset(void) {
    memset(&bp,0,sizeof bp); nw=0; changes=0; killed=0; external=usb=dac=pmu=flag=0; headset=2; light=1; time24=0;
    gauge="86\n"; volt="3400000\n"; status="Charging\n"; percentage="1\n"; stock_cap=40;
    style_exists=0; style_file[0]=0; write_fail=fail_image=0; writes=toasts=gauge_reads=status_reads=0;
    repaints=paints=wakes=darks=charge_ticks=history_ticks=scrobble_ticks=sync_ticks=0;
    wm=add(NULL,"wm",1); bar=add(wm,"bar",1); dd=add(wm,"view_sysbar",1); lk=add(wm,"view_timeinfo",1); system_bar=bar;
    face(bar,"",0); face(dd,"_dd",0); face(lk,"_lk",1);
}
static Widget *child(Widget *w,const char *name) { Widget *x=widget_lookup(w,name,0); assert(x); return x; }
static void verify_face(Widget *w,const char *suffix,const char *key,int pct) {
    char name[32], t[8];
    snprintf(name,sizeof name,"pod_ab%s",suffix); Widget *a=child(w,name);
    snprintf(name,sizeof name,"pod_ab_pct%s",suffix); Widget *p=child(w,name);
    assert(a->visible && !strcmp(a->image,key)); assert(p->visible==(pct>=0));
    assert(!child(w,"img_battery")->visible && !child(w,"pgbar_battery")->visible);
    if (pct>=0) { snprintf(t,sizeof t,"%d%%",pct); for (size_t i=0;i<=strlen(t);i++) assert(p->text[i]==(unsigned char)t[i]); }
}
static void legacy(void) {
    const char *names[]={"pod_ab","pod_ab_dd","pod_ab_lk"}; Widget *roots[]={bar,dd,lk};
    for(int i=0;i<3;i++) { assert(!child(roots[i],names[i])->visible); assert(child(roots[i],"img_battery")->visible); assert(child(roots[i],"pgbar_battery")->visible); }
    assert(child(bar,"view_bar_right")->x==77 && child(bar,"bar_dclock")->font==18 && child(lk,"dclock_date")->w==320);
}
int main(void) {
    char sample[8], key[24]; int cases=0;
    for (int style=1;style<=2;style++) for (int pct=0;pct<=100;pct++) for (int charging=0;charging<=1;charging++) for (int number=0;number<=1;number++) {
        reset(); style_exists=1; snprintf(style_file,sizeof style_file,"%d\n",style); percentage=number?"1\n":"0\n";
        snprintf(sample,sizeof sample,"%d\n",pct); gauge=sample; external=charging;
        int cap=bp_capacity(), bucket=style==1?(pct>0)+(pct>33)+(pct>66):pct;
        snprintf(key,sizeof key,"ab_%d_%c_%d",style,charging?'c':pct<20?'l':'n',bucket);
        verify_face(bar,"",key,number?pct:-1); verify_face(dd,"_dd",key,number?pct:-1); verify_face(lk,"_lk",key,number?pct:-1);
        assert(cap==(!number?40:!charging&&pct<=5?0:pct) && capacity==cap);
        assert(charge_pct==pct && charge_ticks==1 && history_ticks==1 && sync_ticks==1 && scrobble_ticks==1);
        assert(child(bar,"view_bar_right")->x+200==(number?242:277));
        assert(child(bar,"bar_dclock")->font==(number?13:18)); assert(child(lk,"dclock_date")->w==(number?240:320));
        changes=0; bp_capacity(); assert(changes==0); cases++;
    }
    reset(); assert(bp_style_saved()==0); assert(bp_style_set(1)==1 && writes==1 && repaints==1); verify_face(bar,"","ab_1_n_3",86);
    assert(bp_style_set(1)==1 && writes==1 && repaints==1);
    time24=1; bp_capacity(); assert(child(bar,"bar_dclock")->x==95);
    changes=0; bp_capacity(); assert(changes==0); time24=0; bp_capacity(); assert(child(bar,"bar_dclock")->x==98);
    write_fail=1; assert(bp_style_set(2)==-1 && bp_style_saved()==1 && !strcmp(style_file,"1\n") && toasts==1);
    write_fail=2; assert(bp_style_set(2)==-1 && bp_style_saved()==1 && !strcmp(style_file,"1\n") && toasts==2);
    assert(bp_style_set(2)==2); external=1; status="Not charging\n"; bp_capacity(); verify_face(bar,"","ab_2_n_86",86);
    status="Full\n"; bp_capacity(); verify_face(bar,"","ab_2_n_86",86);
    status="Discharging\n"; bp_capacity(); verify_face(bar,"","ab_2_n_86",86);
    status=NULL; bp_capacity(); verify_face(bar,"","ab_2_c_86",86);
    pmu=2; bp_capacity(); verify_face(bar,"","ab_2_n_86",86);
    external=0; gauge="bad"; bp_capacity(); legacy(); assert(capacity==40 && charge_pct==-1);
    gauge="0\n"; volt="4000000\n"; bp_capacity(); legacy(); assert(charge_pct==-1);
    gauge="5\n"; bp_capacity(); verify_face(bar,"","ab_2_l_5",5); assert(capacity==0);
    fail_image=1; gauge="86\n"; bp_capacity(); legacy(); fail_image=0; bp_capacity(); verify_face(bar,"","ab_2_n_86",86);
    killed=1; bp_capacity(); legacy(); assert(charge_killed && capacity==40); killed=0;
    bp_capacity(); verify_face(bar,"","ab_2_n_86",86); bp_light_off(0); changes=0; gauge="33\n"; bp_capacity(); assert(changes==0);
    bp_light_on(1); assert(paints==1 && wakes==1 && darks==1); verify_face(bar,"","ab_2_n_33",33);
    style_exists=0; bp_style_reload(); assert(bp_style_saved()==0); legacy();
    for (int i=0;i<4;i++) { reset(); style_exists=1; strcpy(style_file,(const char*[]){"9","11","2\nX",""}[i]); assert(bp_style_saved()==0); bp_capacity(); legacy(); }
    reset(); style_exists=1; strcpy(style_file,"2\n"); bp_lock(lk); bp_pulldown(dd); verify_face(lk,"_lk","ab_2_n_86",86); verify_face(dd,"_dd","ab_2_n_86",86);
    printf("%d full state combinations across three faces; persistence failures, invalid gauge, charge states, fallback, wake, kill and init passed\n",cases);
    return 0;
}
