/* M1+ Music lock screen layout: stock's screensaver_page shows the playing track as a large glass card with the 264 px cover. With the setting
 * /mnt/data/m1plus/lockscreen-layout = "1" the same widgets are laid out as the Home mini player bar at the bottom of the screen instead, and drawn like it.
 *
 * Copyright (c) 2026 Xin. MIT licence (see LICENSE).
 *
 * One hook, screensaver_page_init (0x541944, tools/pod.py LOCKSCREEN_INIT, payload hook 25): the page's init, run by the navigator's page-init dispatcher whenever the lock screen
 * is built. It runs the stock init to completion and returns its result. Only when that result is RET_OK, the window is valid, /mnt/mmc/m1plus-off is absent and the setting file
 * reads "1", the six stock widgets of the track card (view_bottomview, view_img_icon, view_scrlabel_title, view_scrlabel_artist, btn_play, btn_next) are moved and resized to the
 * mini layout (offsets.inc LK_*, MB_*), the card gets the mb_glass image and the two labels their sizes and colours. Every widget is looked up before any geometry changes: a missing one
 * leaves the large layout as the asset has it. Then lk_start takes the bar over like patch/minibar.c's: our own rounded cover bitmap (mb_art_*), the Home glyphs on play and next,
 * one-line labels, the backdrop blur (mb_blur_*), driven by one page timer and the window's events. Stock's refresh, play and next handlers, and its hiding (and disabling) of the card
 * while nothing is queued, keep working on the same widgets; stock's own cover widget is hidden. Any refused registration or timer leaves the moved stock widgets with their own cover
 * and glyphs. The file is read once per page init and never written here; a change applies the next time the lock screen opens. docs/modules/lockscreen.md.
 */
#include "offsets.inc"
#include "stock.h"
#include "home.h"
#include "covercache.h"
#include "minibar.h"
#include "common.h"
#include "palette.h"
#include "battery.h"
#include "i18n.h"
#include "podcasts.h"
#include "radio.h"
#include "fnv.h"
#include "entries.h"

#define LK_N 6

/* The widgets in the order lk_find fills them, and the rectangles they take (card in window coordinates, the others in the card). */
static const char *const lk_names[LK_N] = {"view_bottomview",      "view_img_icon", "view_scrlabel_title",
                                           "view_scrlabel_artist", "btn_play",      "btn_next"};
static const int lk_rect[LK_N][4] = {
    {LK_MINI_X, LK_MINI_Y, MB_W, MB_H},
    {MB_ART_X, MB_ART_Y, MB_ART, MB_ART},
    {MB_TEXT_X, MB_TITLE_Y, MB_TEXT_W, MB_TITLE_H},
    {MB_TEXT_X, MB_ARTIST_Y, MB_TEXT_W, MB_ARTIST_H},
    {MB_PLAY_X, 0, MB_BTN_W, MB_H},
    {MB_NEXT_X, 0, MB_BTN_W, MB_H},
};

/* The three states the asset's card and labels set: their style names are "<state>:<property>" for widget_set_style and "style:<state>:<property>" for the string setter. */
static void lk_font(void *w, int px) {
    static const char *const key[3] = {"normal:font_size", "disable:font_size", "focused:font_size"};
    unsigned v[4];
    int i;
    for (i = 0; i < 3; ++i) {
        memset(v, 0, sizeof v);
        value_set_uint32(v, (unsigned)px);
        widget_set_style(w, key[i], v);
    }
}

static void lk_str(void *w, const char *prop, const char *val) {
    static const char *const state[3] = {"normal", "disable", "focused"};
    char name[40];
    int i;
    for (i = 0; i < 3; ++i) {
        snprintf(name, sizeof name, "style:%s:%s", state[i], prop);
        widget_set_prop_str(w, name, val);
    }
}

static int lk_find(void *win, void **w) {
    int i;
    for (i = 0; i < LK_N; ++i) {
        w[i] = widget_lookup(win, lk_names[i], 1);
        if (!w[i]) return 0;
    }
    return 1;
}

/* The mini layout, the widgets left in w; false (nothing changed) when a widget is missing. */
static int lk_mini(void *win, void **w) {
    int i;
    if (!lk_find(win, w)) return 0;
    for (i = 0; i < LK_N; ++i) {
        widget_move(w[i], lk_rect[i][0], lk_rect[i][1]);
        widget_resize(w[i], lk_rect[i][2], lk_rect[i][3]);
    }
    lk_str(w[0], "bg_image", "mb_glass"); /* the asset's card already has a transparent bg_color */
    lk_font(w[2], LK_TITLE_PX);
    lk_font(w[3], LK_ARTIST_PX);
    lk_str(w[3], "text_color", LK_ARTIST_RGB);
    return 1;
}

int lk_layout(void);

/* ---------------------------------------------------------------------------
 * The bar as the Home bar draws it (patch/minibar.c shares the cover, the blur and the radio mode), plus radio support for the Large Cover layout:
 * stock's lock screen only knows the local play queue (which mcl_tidalStartPlayer leaves intact), so while radio owns playback this takes over the
 * card in both layouts (station name, live/state line, cached logo or radio glyph, Stop/Play button, greyed inert Next) and repairs stock's 20 ms
 * refresh if it fires while locked. One page-scoped timer; nothing runs after the window's destroy.
 */
#define LK_TICK_MS \
    100 /* lit: a stock glyph swap or refresh is put right within this; the blur's partial frames are repaired within it */
#define LK_PAUSE_STYLE "btn_imgpause1_style"
#define LK_COVER_XY 12 /* tools/mod_lockscreen.py PAD, COVER_SIZE */
#define LK_COVER_SZ 264
#define LK_RADIO_LOGO 192 /* radionp.c RN_LOGO: the station logo's cached size */
#define LK_RADIO_GLYPH 96 /* mod_icons.py RADIO_ART_PX: pod_ic_rd_art */
#define LK_CARD_LOGO 0xffffffffu
#define LK_CARD_GLYPH 0xff2e2c2cu /* #2C2C2E, radionp.c RN_CARD_GLYPH */

static struct {
    void *win, *card, *icon, *title, *artist, *play, *next;
    unsigned timer; /* the one-shot or the repeating timer, 0 none */
    unsigned interval; /* repeating timer interval last accepted by timer_modify */
    int fg; /* the window is in front */
    int mini; /* 1 mini player layout, 0 large cover layout */
    int radio; /* 1 showing radio on the card, 0 local track */
    int playing; /* the glyph made: 1 pause/stop, 0 play, -1 none yet */
    int kind; /* the style stock's play button used when it was made: 1 btn_imgpause1_style, 0 the other, -1 none yet */
    unsigned key; /* the track or radio (url, state, err) key, 0 none */
    unsigned rkey; /* the station the cover was made for (url hash), 0 none */
    int rlogo; /* the station's logo is not cached yet: look again on the next ticks */
    void *rart; /* large cover layout: 192 px logo or 96 px radio glyph bitmap */
    int rart_logo; /* 1 rart is the 192 px logo (white card), 0 the 96 px glyph (#2C2C2E card) */
    mb_art_t art;
    int surface, blur_bound;
    mb_blur_t bl;
} lk __attribute__((section(".scratch")));

/* Replacement for stock's 20 ms screensaver timer (0x541868, stored in "timer_idex"): runs on all lock screen layouts
 * (Large Cover and Mini Player). While LOCK_DELAY > 0 it delegates verbatim to stock so the 40 ms wake backlight-on
 * sequence is untouched; afterwards it slows to LK_STOCK_LIT_MS when lit (only calling 0x541120(win, 0) when one of
 * the six battery globals actually changes) and to POD_DARK_MS with no repaints when dark. */
#define LK_STOCK_LIT_MS 200u
static struct {
    void *win;
    unsigned tid;
    unsigned interval;
    int dirty;
    int ext, usb, flag, dac, pmu, cap;
} lks __attribute__((section(".scratch")));

static int lks_bat_changed(void) {
    int ext = *(volatile int *)POWER_EXT;
    int usb = *(volatile int *)POWER_USBSTATE;
    int flag = *(volatile signed char *)POWER_FLAG;
    int dac = *(volatile int *)USBDAC_CHARGEFLAG;
    int pmu = *(volatile int *)PMUCHARGE_STATUS;
    int cap = *(volatile int *)POWER_CAPACITY;
    if (ext == lks.ext && usb == lks.usb && flag == lks.flag && dac == lks.dac && pmu == lks.pmu && cap == lks.cap)
        return 0;
    lks.ext = ext;
    lks.usb = usb;
    lks.flag = flag;
    lks.dac = dac;
    lks.pmu = pmu;
    lks.cap = cap;
    return 1;
}

static void lks_bat_snap(void) {
    lks.ext = *(volatile int *)POWER_EXT;
    lks.usb = *(volatile int *)POWER_USBSTATE;
    lks.flag = *(volatile signed char *)POWER_FLAG;
    lks.dac = *(volatile int *)USBDAC_CHARGEFLAG;
    lks.pmu = *(volatile int *)PMUCHARGE_STATUS;
    lks.cap = *(volatile int *)POWER_CAPACITY;
}

static void lks_refresh(int force) {
    int (*refresh)(void *, int) = (int (*)(void *, int))LOCK_REFRESH;
    int (*cover)(void *) = (int (*)(void *))LOCK_COVER;
    if (!lks.win) return;
    if (*(volatile unsigned char *)LOCK_TRACK_DIRTY) {
        *(volatile unsigned char *)LOCK_TRACK_DIRTY = 0;
        refresh(lks.win, 1);
        lks_bat_snap();
        lks.dirty = 0;
    } else if (force || lks_bat_changed()) {
        refresh(lks.win, 0);
        lks_bat_snap();
        lks.dirty = 0;
    }
    if (*(volatile unsigned char *)LOCK_COVER_DIRTY) cover(lks.win);
}

static int lks_tick(const void *timer) {
    unsigned want;
    if (!lks.win) return RET_OK;
    if (*(volatile int *)LOCK_DELAY > 0) {
        int (*stock_cb)(const void *) = (int (*)(const void *))LOCK_TIMER_CB;
        stock_cb(timer);
        return RET_REPEAT;
    }
    want = m1_screen_lit() ? LK_STOCK_LIT_MS : POD_DARK_MS;
    if (lks.tid && lks.interval != want && timer_modify(lks.tid, want) == RET_OK) lks.interval = want;
    if (!m1_screen_lit()) {
        lks.dirty = 1;
        return RET_REPEAT;
    }
    lks_refresh(lks.dirty);
    return RET_REPEAT;
}

static int lks_on_destroy(void *ctx, void *e) {
    (void)e;
    if (ctx != lks.win) return RET_OK;
    memset(&lks, 0, sizeof lks);
    return RET_OK;
}

static void lks_take(void *win) {
    unsigned v[4], id, nid;
    if (lks.win) memset(&lks, 0, sizeof lks);
    if (widget_get_prop(win, "timer_idex", v) != RET_OK) return;
    id = value_uint32(v);
    if (id == 0xffffffffu || !id) return;
    if (!widget_on(win, EVT_DESTROY, lks_on_destroy, win)) return;
    nid = widget_add_timer(win, lks_tick, 20);
    if (!nid) return;
    widget_remove_timer(win, id);
    value_set_uint32(v, nid);
    widget_set_prop(win, "timer_idex", v);
    lks.win = win;
    lks.tid = nid;
    lks.interval = 20;
    lks_bat_snap();
}

void lk_on_dark(void) {
    if (!lks.win) return;
    lks.dirty = 1;
    if (*(volatile int *)LOCK_DELAY <= 0 && lks.tid && lks.interval != POD_DARK_MS &&
        timer_modify(lks.tid, POD_DARK_MS) == RET_OK)
        lks.interval = POD_DARK_MS;
}

void lk_on_wake(void) {
    if (!lks.win || *(volatile int *)LOCK_DELAY > 0) return;
    if (lks.tid && lks.interval != LK_STOCK_LIT_MS && timer_modify(lks.tid, LK_STOCK_LIT_MS) == RET_OK)
        lks.interval = LK_STOCK_LIT_MS;
    lks_refresh(1);
}

/* Radio owns the lock screen card whenever the Home mini bar shows radio, except while stock hides the card for BT receiver, USB DAC or AirPlay. */
static int lk_want_radio(void) {
    if (!mb_radio_active()) return 0;
    if (*(volatile int *)BT_RECV_PAGE == 2 || *(volatile int *)POWER_USBSTATE == 2 || airplayGetFlag() == 2) return 0;
    return 1;
}

/* Distinct cache names keep Matte lock-screen glyphs white over its dark card, even in Light. */
static const char *lk_matte_icon(const char *name) {
    static const char *const icons[] = {"mb_play",      "mb_play_down", "mb_pause",     "mb_pause_down", "mb_stop",
                                        "mb_stop_down", "mb_next",      "mb_next_down", "mb_next_off"};
    static const char *const matte[] = {"lk_card_mb_play",       "lk_card_mb_play_down", "lk_card_mb_pause",
                                        "lk_card_mb_pause_down", "lk_card_mb_stop",      "lk_card_mb_stop_down",
                                        "lk_card_mb_next",       "lk_card_mb_next_down", "lk_card_mb_next_off"};
    unsigned i;
    if (lk.surface != 2) return name;
    for (i = 0; i < sizeof icons / sizeof icons[0]; ++i)
        if (!strcmp(name, icons[i])) return matte[i];
    return name;
}

/* The play button's glyph. Stock swaps the button's own style (widget_use_style) between its pause and play styles and only when the status changes; the glyphs are overrides in the
 * widget's mutable style (the way the Home bar sets them), so they hold over either theme style. Made again whenever the status differs from the one shown or stock's style name changed
 * since (a swap that cleared them would show stock's glyph for at most one tick). */
static void lk_play_look(int playing) {
    static const char *const key[3] = {"style:normal:icon", "style:over:icon", "style:pressed:icon"};
    const char *g = lk.mini ? (playing ? (lk.radio ? "mb_stop" : "mb_pause") : "mb_play")
                            : (playing ? (lk.radio ? "np_stop" : "np_pause") : "np_play");
    const char *d = lk.mini ? (playing ? (lk.radio ? "mb_stop_down" : "mb_pause_down") : "mb_play_down")
                            : (playing ? (lk.radio ? "np_stop_down" : "np_pause_down") : "np_play_down");
    int i;
    for (i = 0; i < 3; ++i) widget_set_prop_str(lk.play, key[i], lk_matte_icon(i == 2 ? d : g));
}

static void lk_glyph(void) {
    int playing = lk.radio ? mb_radio_playing() : mclGetPlayStatus() == MB_PLAYING;
    const char *name = *(const char *const *)((char *)lk.play + WIDGET_STYLE);
    int kind = name && strcmp(name, LK_PAUSE_STYLE) == 0;
    if (playing == lk.playing && kind == lk.kind) return;
    lk.playing = playing;
    lk.kind = kind;
    lk_play_look(playing);
    widget_invalidate_force(lk.card, (void *)0); /* the whole card/pill, not the glyph's rectangle (see the blur) */
}

/* The next button in mini mode for a local track (clears the page's np_next bg_image, sets Home bar icons without touching sensitivity). */
static void lk_next_look(void) {
    static const char *const state[5] = {"normal", "disable", "focused", "over", "pressed"};
    char name[40];
    int i;
    for (i = 0; i < 5; ++i) {
        snprintf(name, sizeof name, "style:%s:bg_image", state[i]);
        widget_set_prop_str(lk.next, name, "");
    }
    widget_set_prop_str(lk.next, "style:normal:icon", lk_matte_icon("mb_next"));
    widget_set_prop_str(lk.next, "style:over:icon", lk_matte_icon("mb_next"));
    widget_set_prop_str(lk.next, "style:pressed:icon", lk_matte_icon("mb_next_down"));
}

static void lk_next_icons(int live) {
    const char *n = live ? "mb_next" : "mb_next_off";
    widget_set_prop_str(lk.next, "style:normal:icon", lk_matte_icon(n));
    widget_set_prop_str(lk.next, "style:over:icon", lk_matte_icon(n));
    widget_set_prop_str(lk.next, "style:pressed:icon", lk_matte_icon(live ? "mb_next_down" : n));
}

/* The next button when entering (live = 0: greyed, insensitive) or leaving (live = 1: white, sensitive) radio mode. */
static void lk_next_radio(int live) {
    static const char *const state[5] = {"normal", "disable", "focused", "over", "pressed"};
    char name[40];
    int i;
    if (lk.mini) {
        lk_next_icons(live);
    } else {
        for (i = 0; i < 5; ++i) {
            snprintf(name, sizeof name, "style:%s:bg_image", state[i]);
            widget_set_prop_str(lk.next, name, live ? (i == 4 ? "np_next_down" : "np_next") : "np_next_off");
        }
    }
    widget_set_sensitive(lk.next, live);
    widget_invalidate_force(lk.card, (void *)0);
}

static void lk_rart_free(void) {
    if (lk.rart) bitmap_destroy(lk.rart);
    lk.rart = (void *)0;
    lk.rart_logo = 0;
}

/* Write want when forced or when the widget's text differs from want (so hscroll_label keeps scrolling on steady ticks while a stock screensaver_refresh overwrite is repaired). */
static int lk_set_label(void *w, const char *want, int force) {
    char cur[200];
    int got = force ? -1 : m1_text_utf8(w, cur, sizeof cur);
    if (!force && (got < 0 || strcmp(cur, want) == 0)) return 0;
    widget_set_text_utf8(w, want);
    return 1;
}

static void lk_radio_labels(int force) {
    const rd_list_t *l = rd_list();
    int at = rd_at(), dirty = 0;
    const char *name = l->n && at < l->n ? rd_name(l, at) : "";
    char line[200];
    mb_radio_line(line, sizeof line);
    dirty |= lk_set_label(lk.title, rd_meta_head(name[0] ? name : TR("Radio")), force);
    dirty |= lk_set_label(lk.artist, line, force);
    if (dirty) widget_invalidate_force(lk.card, (void *)0);
}

/* Large Cover radio art: 192 px station logo (on white 264 px card), else 96 px radio glyph composited on #2C2C2E (matching Radio Now Playing). Decoded on the timer, never in paint. */
static void lk_large_radio_cover(void) {
    const rd_list_t *l = rd_list();
    int at = rd_at(), st;
    char fav[RD_FAV_MAX + 1], path[48], url[64];
    void *b = (void *)0;
    unsigned *px;
    lk_rart_free();
    lk.rlogo = 0;
    fav[0] = 0;
    if (l->n && at < l->n) rd_favicon(rd_info(l, at), fav, sizeof fav);
    if (fav[0]) {
        st = rd_logo_file(rd_logo_hash(fav), path, sizeof path);
        if (st == 1 && pc_cover_ok(path)) {
            snprintf(url, sizeof url, "file://%s", path);
            b = bitmap_create_ex(LK_RADIO_LOGO, LK_RADIO_LOGO, LK_RADIO_LOGO * 4, BITMAP_RGBA8888);
            px = b ? (unsigned *)bitmap_lock_buffer_for_write(b) : (unsigned *)0;
            if (px && bitmap_get_line_length(b) == LK_RADIO_LOGO * 4 &&
                cc_decode(lk.win, url, 1, LK_RADIO_LOGO, 1, px)) {
                bitmap_unlock_buffer(b);
                lk.rart = b;
                lk.rart_logo = 1;
                widget_invalidate_force(lk.card, (void *)0);
                return;
            }
            if (px) bitmap_unlock_buffer(b);
            if (b) bitmap_destroy(b);
            b = (void *)0;
        } else if (st == 0) {
            lk.rlogo = 1;
            if (m1_screen_lit() && !rd_logo_running()) rd_logo_start(fav);
        }
    }
    b = bitmap_create_ex(LK_RADIO_GLYPH, LK_RADIO_GLYPH, LK_RADIO_GLYPH * 4, BITMAP_RGBA8888);
    px = b ? (unsigned *)bitmap_lock_buffer_for_write(b) : (unsigned *)0;
    if (px && bitmap_get_line_length(b) == LK_RADIO_GLYPH * 4 &&
        cc_decode(lk.win, "pod_ic_rd_art", 0, LK_RADIO_GLYPH, 1, px)) {
        unsigned i;
        for (i = 0; i < LK_RADIO_GLYPH * LK_RADIO_GLYPH; ++i) {
            unsigned a = px[i], c = 0xff000000u, k;
            for (k = 0; k < 24; k += 8) {
                unsigned av = a >> k & 255, bv = LK_CARD_GLYPH >> k & 255;
                c |= (av > bv ? av : bv) << k;
            }
            px[i] = c;
        }
        bitmap_unlock_buffer(b);
        lk.rart = b;
        lk.rart_logo = 0;
    } else {
        if (px) bitmap_unlock_buffer(b);
        if (b) bitmap_destroy(b);
    }
    widget_invalidate_force(lk.card, (void *)0);
}

static void lk_work_radio(void) {
    const rd_list_t *l = rd_list();
    int at = rd_at(), pending = 0;
    unsigned skey = l->n && at < l->n ? cc_fnv(FNV_SEED, rd_url(l, at)) : 0, key;
    char fav[RD_FAV_MAX + 1], path[48];
    skey |= !skey;
    key = cc_fnv(((skey ^ (unsigned)rd_state()) * FNV_PRIME) ^ rd_meta_serial(), rd_error());
    key |= !key;
    if (!widget_get_visible(lk.card)) {
        widget_set_visible(lk.card, 1, 0);
        widget_set_enable(lk.card, 1);
        lk.key = 0; /* stock's refresh hid the card: repair labels and glyph too */
        lk.playing = lk.kind = -1;
    }
    if (key != lk.key) {
        lk.key = key;
        lk_radio_labels(1);
    } else {
        lk_radio_labels(0);
    }
    fav[0] = 0;
    if (l->n && at < l->n) rd_favicon(rd_info(l, at), fav, sizeof fav);
    if (lk.rlogo && fav[0]) {
        pending = rd_logo_file(rd_logo_hash(fav), path, sizeof path);
        if (pending == 0 && m1_screen_lit() && !rd_logo_running()) rd_logo_start(fav);
    }
    if (skey != lk.rkey || (lk.rlogo && fav[0] && pending != 0)) {
        lk.rkey = skey;
        if (lk.mini) {
            if (mb_radio_art(&lk.art, lk.win, &lk.rlogo)) widget_invalidate_force(lk.card, (void *)0);
        } else {
            lk_large_radio_cover();
        }
    }
    lk_glyph();
    if (widget_get_visible(lk.icon)) widget_set_visible(lk.icon, 0, 0);
    if (lk.mini && lk.bl.fix) {
        lk.bl.fix = 0;
        widget_invalidate_force(lk.card, (void *)0);
    }
}

/* Radio gave up the player while locked (e.g. a hardware key started a local track): hand the card back to stock / local mode. */
static void lk_leave_radio(void) {
    void *t = cc_playing();
    lk.radio = 0;
    lk.key = lk.rkey = 0;
    lk.rlogo = 0;
    lk.playing = lk.kind = -1;
    lk_next_radio(1);
    if (!lk.mini) {
        lk_rart_free();
        widget_set_visible(lk.icon, 1, 0);
    }
    if (t) {
        const char *title = cc_str(t, REC_TITLE);
        if (!*title) title = cc_str(t, REC_NAME);
        widget_set_text_utf8(lk.title, title);
        widget_set_text_utf8(lk.artist, cc_str(t, REC_ARTIST));
    } else {
        widget_set_visible(lk.card, 0, 0);
        widget_set_enable(lk.card, 0);
    }
    widget_invalidate_force(lk.card, (void *)0);
}

static void lk_work(void) {
    void *t;
    unsigned key;
    if (lk.radio) {
        if (lk_want_radio()) {
            lk_work_radio();
            return;
        }
        lk_leave_radio();
    }
    t = cc_playing();
    if (!t) { /* nothing queued: stock hides the card */
        lk.key = 0;
        return;
    }
    if (!lk.mini) { /* Large Cover after hand-over from radio: keep btn_play's mutable icon override in sync with stock */
        lk_glyph();
        return;
    }
    key = mb_track_key(t);
    if (key != lk.key) {
        lk.key = key;
        if (mb_art_cover(&lk.art, lk.win, t, 1)) widget_invalidate_force(lk.card, (void *)0);
    } else if (lk.art.settle > 0 && mb_art_settle(&lk.art, lk.win, t))
        widget_invalidate_force(lk.card, (void *)0);
    lk_glyph();
    if (widget_get_visible(lk.icon)) widget_set_visible(lk.icon, 0, 0); /* stock's cover never shows over ours */
    if (lk.bl.fix) { /* a frame under the pill was partial: the whole pill again, so the blur is not seamed */
        lk.bl.fix = 0;
        widget_invalidate_force(lk.card, (void *)0);
    }
}

static int lk_tick(const void *timer) {
    unsigned want;
    (void)timer;
    if (!lk.win || !lk.fg) {
        lk.timer = 0;
        return RET_OK;
    }
    want = m1_screen_lit()
               ? LK_TICK_MS
               : POD_DARK_MS; /* dark: a key compare a second, so the cover is right when the screen wakes */
    if (lk.timer && lk.interval != want && timer_modify(lk.timer, want) == RET_OK) lk.interval = want;
    lk_work();
    return RET_REPEAT;
}

static int lk_first(const void *timer) {
    (void)timer;
    lk.timer = 0; /* this one ends with the return */
    if (!lk.win || !lk.fg) return RET_OK;
    lk.timer = timer_add(lk_tick, (void *)0, LK_TICK_MS);
    lk.interval = LK_TICK_MS;
    if (lk.timer) lk_work();
    return RET_OK;
}

static void lk_unarm(void) { m1_timer_stop(&lk.timer); }

static void lk_stop(void) {
    lk_unarm();
    lk_rart_free();
    mb_art_free(&lk.art);
    mb_blur_free(&lk.bl);
    memset(&lk, 0, sizeof lk);
}

static int lk_on_destroy(void *ctx, void *e) {
    (void)e;
    if (ctx == lk.win) lk_stop(); /* an earlier window's end leaves the new one alone */
    if (ctx == lks.win) memset(&lks, 0, sizeof lks);
    return RET_OK;
}

static int lk_on_background(void *ctx, void *e) {
    (void)e;
    if (!lk.win || ctx != lk.win) return RET_OK;
    lk.fg = 0;
    lk_unarm();
    return RET_OK;
}

static int lk_on_foreground(void *ctx, void *e) {
    (void)e;
    if (!lk.win || ctx != lk.win) return RET_OK;
    lk.fg = 1;
    lockscreen_surface_refresh();
    if (!lk.timer) lk.timer = timer_add(lk_first, (void *)0, MB_FIRST_MS);
    return RET_OK;
}

/* The card's EVT_AFTER_PAINT: the resident cover (mini bar's 36 px rounded cover, or Large Cover's 264 px radio art). Nothing is decoded here. */
static int lk_on_paint(void *ctx, void *e) {
    void *canvas = e ? *(void **)((char *)e + EVENT_PAINT_CANVAS) : (void *)0;
    (void)ctx;
    if (!canvas || !lk.win) return RET_OK;
    if (lk.mini) {
        if (lk.radio ? lk.rkey : lk.key) mb_art_paint(&lk.art, canvas);
    } else if (lk.radio) {
        canvas_set_fill_color(canvas, lk.rart && lk.rart_logo ? LK_CARD_LOGO : LK_CARD_GLYPH);
        canvas_fill_rect(canvas, LK_COVER_XY, LK_COVER_XY, LK_COVER_SZ, LK_COVER_SZ);
        if (lk.rart) {
            int sz = lk.rart_logo ? LK_RADIO_LOGO : LK_RADIO_GLYPH;
            int off = LK_COVER_XY + (LK_COVER_SZ - sz) / 2;
            int src[4] = {0, 0, sz, sz}, dst[4] = {off, off, sz, sz};
            canvas_draw_image(canvas, lk.rart, src, dst);
        }
    }
    return RET_OK;
}

static int lk_on_before_paint(void *ctx, void *e) {
    void *canvas = e ? *(void **)((char *)e + EVENT_PAINT_CANVAS) : (void *)0;
    (void)ctx;
    if (canvas && lk.win) mb_blur_paint(&lk.bl, canvas);
    return RET_OK;
}

/* A press, release or abort on a button repaints only its rectangle: the whole pill is invalidated so the frame is not partial. */
static int lk_on_touch(void *ctx, void *e) {
    (void)ctx;
    (void)e;
    if (lk.win && lk.bl.on) widget_invalidate_force(lk.card, (void *)0);
    return RET_OK;
}

/* Radio click handlers (bound after stock's, so they run first): RET_STOP while radio owns the card; RET_OK after hand-over so stock handles local music. */
static int lk_on_play(void *ctx, void *e) {
    (void)ctx;
    (void)e;
    if (!lk.win || !lk.radio) return RET_OK;
    mb_radio_play_click();
    lk_work();
    return RET_STOP;
}

static int lk_on_next(void *ctx, void *e) {
    (void)ctx;
    (void)e;
    return lk.win && lk.radio ? RET_STOP : RET_OK;
}

/* The blur is optional and last (no plane, the SD file m1plus-noblur or a refused handler: the glass over the sharp wallpaper). */
static void lk_blur_setup(void) {
    static void *const *btn[2] = {&lk.play, &lk.next};
    static const int ev[3] = {EVT_POINTER_DOWN, EVT_POINTER_UP, EVT_POINTER_ABORT};
    int ok, i, j;
    if (lk.blur_bound < 0 || !mb_blur_alloc(&lk.bl)) return;
    if (lk.blur_bound) {
        mb_blur_enable(&lk.bl);
        return;
    }
    ok = widget_on(lk.card, EVT_BEFORE_PAINT, lk_on_before_paint, (void *)0) != 0;
    for (i = 0; ok && i < 2; ++i)
        for (j = 0; ok && j < 3; ++j) ok = widget_on(*btn[i], ev[j], lk_on_touch, (void *)0) != 0;
    lk.blur_bound = ok ? 1 : -1;
    if (ok)
        mb_blur_enable(&lk.bl);
    else
        mb_blur_free(&lk.bl);
}

void lockscreen_surface_refresh(void) {
    int want;
    if (!lk.win || !lk.mini || !lk.card) return;
    want = pal_matte_player() ? 2 : 1;
    if (lk.surface == want) return;
    if (want == 2) {
        mb_blur_free(&lk.bl);
        pal_surface_style(lk.card, "lk_card_matte", "lk_card_matte");
    } else {
        if (lk.surface) pal_surface_style(lk.card, "mb_glass", "mb_glass");
        lk_blur_setup();
    }
    if (lk.surface || want == 2) {
        lk.surface = want;
        if (lk.playing >= 0) lk_play_look(lk.playing);
        lk_next_icons(!lk.radio);
        widget_invalidate_force(lk.card, (void *)0);
    }
    lk.surface = want;
}

/* Take over the lock card (mini layout for local or radio; large layout only for radio). Anything missing or refused leaves stock's widgets as they were. */
static void lk_start(void *win, void *const *w, int mini, int radio) {
    if (lk.win) { /* an earlier page that never said it was gone */
        lk_stop();
    }
    lk.win = win;
    lk.card = w[0], lk.icon = w[1], lk.title = w[2], lk.artist = w[3], lk.play = w[4], lk.next = w[5];
    lk.mini = mini;
    lk.radio = radio;
    lk.playing = lk.kind = -1;
    lk.fg = 1;
    if (!widget_on(win, EVT_DESTROY, lk_on_destroy, win) || !widget_on(win, EVT_WINDOW_TO_BG, lk_on_background, win) ||
        !widget_on(win, EVT_WINDOW_TO_FG, lk_on_foreground, win) ||
        !widget_on(lk.card, EVT_AFTER_PAINT, lk_on_paint, (void *)0) ||
        (radio && (!widget_on(lk.play, EVT_CLICK, lk_on_play, (void *)0) ||
                   !widget_on(lk.next, EVT_CLICK, lk_on_next, (void *)0)))) {
        lk_stop(); /* a handler that was registered finds no window of ours any more */
        return;
    }
    lk.timer = timer_add(lk_first, (void *)0, MB_FIRST_MS);
    if (!lk.timer) {
        lk_stop();
        return;
    }
    if (mini) {
        lockscreen_surface_refresh();
        /* the look is taken over only now that everything runs: the Home bar's one-line labels, glyphs and no stock cover */
        widget_set_prop_int(lk.title, "ellipses", 1);
        widget_set_prop_int(lk.title, "only_parent_focus", 1);
        widget_set_prop_int(lk.artist, "ellipses", 1);
        widget_set_prop_int(lk.artist, "only_parent_focus", 1);
        lk_next_look();
    }
    widget_set_visible(lk.icon, 0, 0);
    if (radio) {
        /* immediate takeover before first paint: show card even with empty local queue, replace stale local labels and glyphs */
        widget_set_visible(lk.card, 1, 0);
        widget_set_enable(lk.card, 1);
        lk_next_radio(0);
        lk_radio_labels(1);
        lk_glyph();
    }
}

/* The date line in the language's own order (docs/modules/lockscreen.md "The date"). The asset's format is the key "W, MMM D" ("Wed, Nov 11"); its translation is the
 * language's format ("M月D日 W", "W, D. MMM", ..: tools/pod_i18n.py), and demo's formatter looks the weekday and month names up in the same table (tools/mod_lockscreen.py
 * patch_date_names). digit_clock_set_format copies the string (under 64 bytes, checked at build) and formats the time at once; the widget then keeps the format for its own
 * 1 s timer, so the date still turns at midnight on a page left open. English, a missing table or a missing widget: the asset's format stays. */
static void lk_date(void *win) {
    void *w = widget_lookup(win, LK_DATE_NAME, 1);
    if (w) digit_clock_set_format(w, TR("W, MMM D"));
}

/* The clock follows 24-Hour Time (stock's byte time24hflag, [SYSSET] TIME24H): the asset's "hh:mm" is 24 h, and stock's switch only re-formats the status bar clock
 * (change_time24h_12h). With the switch off it becomes "HH:mm", the 12-hour hour without a leading zero (tools/mod_lockscreen.py HOUR12_VA) and no AM/PM, as on an iPhone.
 * The page is built each time the lock screen opens, so a change shows the next time. */
static void lk_clock(void *win) {
    void *w = *(volatile unsigned char *)TIME_24H ? 0 : widget_lookup(win, LK_CLOCK_NAME, 1);
    if (w) digit_clock_set_format(w, LK_CLOCK_12H);
}

/* The clock and the date take the system accent (docs/modules/accent.md "Other accent users"); Neutral leaves the asset's white. The lock screen stays exempt from the palette
 * (pal_exempt): this sets the two widgets' own text colour, so the wallpaper, the card and the rest keep theirs. The page is built each time the lock screen opens, so a new accent
 * shows the next time. */
static void lk_tint(void *win) {
    static const char *const name[2] = {LK_CLOCK_NAME, LK_DATE_NAME};
    unsigned v[4]; /* value_t: type at 0, the uint32 at 8 */
    void *w;
    int i;
    if (!pal_accent()) return;
    for (i = 0; i < 2; ++i) {
        if (!(w = widget_lookup(win, name[i], 1))) continue;
        memset(v, 0, sizeof v);
        value_set_uint32(v, pal_fill());
        widget_set_style(w, "normal:text_color", v);
    }
}

/* The hook (tools/pod.py LOCKSCREEN_INIT): stock first, then ours. */
int m1plus_lockscreen_init(void *win, void *ctx) {
    int ret = stock_lockscreen_init_trampoline(win, ctx);
    void *w[LK_N];
    if (ret == RET_OK && win && access(KILL_SD, F_OK) != 0) {
        int mini, radio;
        lk_date(win);
        lk_clock(win);
        lk_tint(win);
        bp_lock(win); /* the Battery Percentage beside the page's gauge (patch/battery.c) */
        lks_take(win); /* replace stock's 20 ms timer across both layouts (no 50 FPS no-op or dark repaints) */
        mini = lk_layout() == 1;
        radio = lk_want_radio();
        if (mini) {
            if (lk_mini(win, w)) lk_start(win, w, 1, radio);
        } else if (radio && lk_find(win, w)) {
            lk_start(win, w, 0, 1);
        }
    }
    return ret;
}

/* The lock screen switch is stock's own state: the byte screensaver_mode (LOCK_ON, loaded from [SYSSET] SCREENSAVER by config_init; into_standby and the key handler read it each time the screen
 * goes dark, 0 = no lock screen) and the saved key. Stock's click handler (0x4ac494) only works inside its own page (it looks image_switch up there), so this repeats its two steps in its order. */
int lk_enabled(void) { return *(volatile unsigned char *)LOCK_ON != 0; }

int lk_enabled_toggle(void) {
    int next = !lk_enabled();
    *(volatile unsigned char *)LOCK_ON = (unsigned char)next;
    write_int_config(next, "SYSSET", "SCREENSAVER");
    return next;
}

/* Show Time is stock's own state too: the byte screensaver_timeshow (LOCK_TIMESHOW, loaded from [SYSSET] SSAVERTIMESHOW by config_init, 0 or 1) that the lock screen's visitor reads each time the lock screen is built
 * (view_timeinfo shown and enabled, or hidden). Stock's click handler 0x4ac3e4 stores the byte xor 1 in the delay slot of write_int_config(new, "SYSSET", "SSAVERTIMESHOW"): the byte first, then the save. Like Enable's,
 * it only works inside stock's page (it looks img_timeswitch up there), so this repeats its two steps in its order. The new state, there is no failed save (stock ignores write_int_config's result too). */
int lk_time(void) { return *(volatile unsigned char *)LOCK_TIMESHOW != 0; }

int lk_time_toggle(void) {
    int next = *(volatile unsigned char *)LOCK_TIMESHOW ^ 1;
    *(volatile unsigned char *)LOCK_TIMESHOW = (unsigned char)next;
    write_int_config(next, "SYSSET", "SSAVERTIMESHOW");
    return next != 0;
}

/* Stock's Display page Lock Screen row (the pod_lock_site stub, tools/pod.py LOCKROW) opens our Lock Screen page instead of systemset/screensaver_page. 1 once ours is opening; 0 on the kill switch or when the page
 * will not open: the stub then does stock's own navigator_to. A row tap only, not on the boot path. */
int lk_redirect(void) { return access(KILL_SD, F_OK) != 0 && pod_open_lock() == 0; }

/* The saved layout: 1 Mini Player ('1', an optional newline), anything else or no file 0 Large Cover; reading never writes. */
int lk_layout(void) { return set_read(LK_LAYOUT_FILE, 0) == '1'; }

/* Choose the layout (0 Large Cover, 1 Mini Player), saved atomically; the layout, or -1 (unknown, or not saved: the saved one is unchanged). It applies the next time the lock screen opens. */
int lk_layout_set(int layout) { return home_set_digit(LK_LAYOUT_FILE, layout, 1); }

/* ---------------------------------------------------------------------------
 * The Wallpaper picker (Settings > Lock Screen > Wallpaper, page m1plus_lockwall; docs/modules/lockscreen.md "Wallpaper picker").
 *
 * Stock's systemset/screensaver_page lists the wallpaper in a grid it builds in code (init 0x4ac864, cell builder 0x4ac59c, tap handler 0x4abf8c). This is the same grid under our navbar, with the same entries
 * and the same writes, so stock's page, stock's lock screen and ours always agree; no file of ours.
 *  - The entries are stock's: get_screensaver_image (0x4d7e1c, the call stock's init makes first) fills the deque pdeq_screensaverlist (LOCK_LIST) with the name "screensaver_default" and then the pictures of
 *    /mnt/mmc/lockscreenimage that stock accepts (up to five .jpg / .png / .jpeg of exactly 320 x 480 under 1 MiB, in directory order), and puts a chosen picture that can no longer be read back to the default.
 *    The strings are copied (lw.path): a later stock page that rebuilds the deque cannot change what a tap of ours writes.
 *  - A tap on another entry than the chosen one does what stock's handler does, in its order: the old mark off, the new mark on, the global screensaver_picture (LOCK_PICTURE) = the entry, then
 *    toolsWriteConfig("/mnt/data/config.ini", "SYSSET", "SCREENSAVERPATH", picture). No refresh flag. The lock screen reads the global every time it is built; config_init reads the key at boot.
 *  - The chosen entry is found by comparing the strings with screensaver_picture (stock's way). When it is none of the entries (a readable picture that is no longer accepted) no cell is marked, and a tap on
 *    Default writes (stock's handler does nothing then: it takes cell 0 as the old one and returns at once).
 *  - Thumbnails are the widgets' own images (image_base_set_image: the resource name for Default, "file://<path>" for a picture, drawn by AWTK's scale_auto into 90 x 135 as stock draws them). Stock decodes each picture
 *    twice before its page is shown; here a picture is set per timer tick (LW_TICK_MS) so the page is up at once and the decodes (the first paint after each set) come one at a time between touches.
 */
#define LW_N 6 /* the Default entry and up to five pictures */
#define LW_PATH 208 /* stock's own limit: directory + name < 201 characters, and a NUL */
#define LW_TICK_MS 40
#define LW_CLEAR_RGB "#00000000"
#define LW_CONFIG "/mnt/data/config.ini"
#define LW_DEFAULT "screensaver_default"
#define LW_PICTURE_SIZE 0x100 /* the size stock gives screensaver_picture */

static struct {
    void *win, *cell[LW_N], *mark[LW_N];
    unsigned timer; /* the thumbnail timer, 0 none */
    int n; /* entries shown */
    int next; /* the next entry whose picture is still to be set */
    int fg; /* the page is in front */
    char path[LW_N][LW_PATH];
} lw __attribute__((section(".scratch")));

/* The entry that is the chosen picture, -1 when none of them is. */
static int lw_chosen(void) {
    int i;
    for (i = 0; i < lw.n; ++i)
        if (strcmp(lw.path[i], (const char *)LOCK_PICTURE) == 0) return i;
    return -1;
}

/* Stock: widget_use_style(cell, picture_selected_style / picture_unselect_style), then image_base_set_image(mark, screensaver_selected / screensaver_unselect).
 * Stock's selected border is orange (#FE7E40); ours is the accent (pal_fill: Neutral's #EEEEEC by default and under the kill switch), as the payload draws it (ui_ink: dark in Light Mode when neutral). */
static void lw_mark(int i, int on) {
    static const char hex[] = "0123456789ABCDEF";
    char rgb[8];
    unsigned c = ui_ink(pal_fill()); /* color_t: bytes r, g, b, a */
    int k;
    rgb[0] = '#';
    for (k = 0; k < 3; ++k) {
        unsigned b = (c >> (8 * k)) & 0xff;
        rgb[1 + 2 * k] = hex[b >> 4];
        rgb[2 + 2 * k] = hex[b & 15];
    }
    rgb[7] = 0;
    lk_str(lw.cell[i], "border_color", on ? rgb : LW_CLEAR_RGB);
    image_base_set_image(lw.mark[i], on ? "screensaver_selected" : "screensaver_unselect");
}

static void lw_marks(void) {
    int i, c = lw_chosen();
    for (i = 0; i < lw.n; ++i) lw_mark(i, i == c);
}

static void lw_load(int i) {
    char url[LW_PATH + 8];
    if (i == 0) {
        image_base_set_image(lw.cell[0], lw.path[0]); /* the resource */
        return;
    }
    snprintf(url, sizeof url, "file://%s", lw.path[i]);
    image_base_set_image(lw.cell[i], url);
}

static int lw_tick(const void *timer) {
    (void)timer;
    if (!lw.win || !lw.fg) {
        lw.timer = 0;
        return RET_OK;
    }
    if (lw.next < lw.n) lw_load(lw.next++);
    if (lw.next < lw.n) return RET_REPEAT;
    lw.timer = 0;
    return RET_OK;
}

static void lw_unarm(void) { m1_timer_stop(&lw.timer); }

/* Arm the thumbnail timer; a refused timer loads the rest at once (stock's own way). */
static void lw_arm(void) {
    if (lw.next >= lw.n || lw.timer) return;
    lw.timer = timer_add(lw_tick, (void *)0, LW_TICK_MS);
    while (!lw.timer && lw.next < lw.n) lw_load(lw.next++);
}

static int lw_on_destroy(void *ctx, void *e) {
    (void)e;
    if (ctx != lw.win) return RET_OK; /* an earlier window's end leaves a newer page alone */
    lw_unarm();
    memset(&lw, 0, sizeof lw);
    return RET_OK;
}

static int lw_on_background(void *ctx, void *e) {
    (void)e;
    if (!lw.win || ctx != lw.win) return RET_OK;
    lw.fg = 0;
    lw_unarm();
    return RET_OK;
}

/* Back in front: the choice may have been changed on stock's page meanwhile (the entries are the ones listed when the page opened). */
static int lw_on_foreground(void *ctx, void *e) {
    (void)e;
    if (!lw.win || ctx != lw.win) return RET_OK;
    lw.fg = 1;
    lw_marks();
    lw_arm();
    return RET_OK;
}

/* Stock's tap handler 0x4abf8c for cell i. */
static int lw_on_click(void *ctx, void *e) {
    int i = (int)(unsigned long)ctx - 1, old;
    (void)e;
    if (!lw.win || i < 0 || i >= lw.n) return RET_OK;
    old = lw_chosen();
    if (i == old) return RET_OK; /* the chosen one again: nothing */
    if (old >= 0) lw_mark(old, 0);
    lw_mark(i, 1);
    snprintf((char *)LOCK_PICTURE, LW_PICTURE_SIZE, "%s", lw.path[i]);
    toolsWriteConfig(LW_CONFIG, "SYSSET", "SCREENSAVERPATH", (const char *)LOCK_PICTURE);
    return RET_OK;
}

/* Open the picker from the Lock Screen page's Wallpaper row. 0 once it is up (or already open); -1 when it could not open (nothing is left of it). */
int lkwp_open(void) {
    char name[16];
    void *list;
    int i, n, ok = 1;
    if (lw.win) return 0;
    memset(&lw, 0, sizeof lw);
    lw.win = window_open("m1plus_lockwall");
    if (!lw.win) {
        memset(&lw, 0, sizeof lw);
        return -1;
    }
    lw.fg = 1;
    for (i = 0; i < LW_N && ok; ++i) {
        snprintf(name, sizeof name, "imgcover%d", i);
        lw.cell[i] = widget_lookup(lw.win, name, 1);
        snprintf(name, sizeof name, "img_choice%d", i);
        lw.mark[i] = widget_lookup(lw.win, name, 1);
        ok = lw.cell[i] && lw.mark[i];
    }
    if (ok)
        ok = widget_on(lw.win, EVT_DESTROY, lw_on_destroy, lw.win) &&
             widget_on(lw.win, EVT_WINDOW_TO_BG, lw_on_background, lw.win) &&
             widget_on(lw.win, EVT_WINDOW_TO_FG, lw_on_foreground, lw.win);
    if (!ok) {
        navigator_back(); /* an asset that is not ours, or a refused handler: the destroy handler (if bound) forgets the state */
        if (lw.win) memset(&lw, 0, sizeof lw);
        return -1;
    }
    m1_bind(lw.win, "btn_return", m1_on_back, (void *)0);
    m1_bind(lw.win, "btn_backtoplayer", m1_on_player, (void *)0);
    get_screensaver_image(); /* stock's list, first (it may set an unreadable chosen picture back to the default) */
    list = *(void **)LOCK_LIST;
    n = list ? (int)deque_size(list) : 0;
    if (n > LW_N) n = LW_N;
    for (i = 0; i < n; ++i) {
        const char *s = (const char *)deque_at(list, (unsigned)i);
        snprintf(lw.path[i], LW_PATH, "%s", s ? s : "");
    }
    if (n < 1) { /* no list at all: the Default entry alone */
        n = 1;
        snprintf(lw.path[0], LW_PATH, "%s", LW_DEFAULT);
    }
    lw.n = n;
    for (i = 0; i < n; ++i) {
        widget_on(lw.cell[i], EVT_CLICK, lw_on_click,
                  (void *)(unsigned long)(i + 1)); /* (a refused one leaves that cell without a tap) */
        widget_set_visible(lw.cell[i], 1, 0);
        widget_set_sensitive(lw.cell[i], 1);
    }
    lw_marks();
    lw_load(0); /* Default: a resource, cheap */
    lw.next = 1;
    lw_arm();
    widget_invalidate_force(lw.win, (void *)0);
    return 0;
}
