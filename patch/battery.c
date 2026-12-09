/* M1+ Music Battery Percentage: the fuel gauge's exact charge, as a number in the battery (docs/modules/battery.md "The percentage").
 *
 * Copyright (c) 2026 Xin. MIT licence (see LICENSE).
 *
 * Stock never reads the AXP2101 gauge: get_battery_capacity (0x4e7264) buckets the battery voltage into 0/20/40/60/80/100 (another table, and a +10 animation, while
 * charging) and leaves the result in the global power_capacity (0xa0a10c), which show_sysbar_face (0x546748, the status bar's 1 s timer) and the pull-down's face read
 * for the fill; the return value is dropped there. The one hook is the call-site word `jalr get_battery_capacity` at 0x546cf8 in show_sysbar_face, now `jal bp_capacity`.
 * bp_capacity runs stock's function first, and then, only while Settings > Battery > Battery Percentage is on and the kill switch /mnt/mmc/m1plus-off is absent and
 * /sys/class/power_supply/battery/capacity reads a plain integer 0..100, stores that percentage in power_capacity (so the fill, the charging picture's fill and the
 * pull-down's bar use the real level, charging included) and shows the number in the label pod_pct in the battery's body (its twin pod_pct_dd in the pull-down's bar), over the lighter grey pod_pct_bg.
 * At BP_LOW (5) percent or less on battery (and when stock's own bucket is 0) the stored value is 0, which is how stock's own test shows the red bar_lowpower (battery.md "BP_LOW").
 * The lock screen (screensaver_page) draws its gauge from the same power_capacity; its label pod_pct_lk is set by the same tick and, at once, by bp_lock at the page's init. The pull-down's label pod_pct_dd is set at once the same way, by bp_pulldown at its init.
 * In every other case the stock value stays and the labels are hidden (visible and sensitive off). The icon pictures stay stock's (charging, low). While stock shows the
 * charging picture, with or without the setting, the same tick shows the green level pod_chg_lvl over stock's white one and a bolt (bp_face; battery.md "Charging").
 * The same tick then runs the Charge Limit's check (patch/charging.c chg_tick: the kill switch and, when it was read here, the gauge).
 * Two more hooks, the call-site words `jalr toolSetBackLight` at 0x4e7658 (on) and 0x4e7688 (off) in screen_action (0x4e7630), now `jal bp_light_on` / `jal bp_light_off`, repaint the
 * status bar when the screen wakes (battery.md "The wake repaint"): cost on a wake only (one access, ~34 ms), none while the screen stays lit.
 *
 * Cost: one access (the kill switch), and, with the setting on, one open / read / close of a 4 byte file and a few lookups in the small status bar tree per second; the setting
 * is cached (read at the first tick, kept by the Settings switch). Not on the boot path (tools/reach.py), but the first call comes with the status bar window at UI start, so with the setting off (the default) it adds only stock's own call, the access and the cached flag.
 */
#include "offsets.inc"
#include "stock.h"
#include "home.h"
#include "battery.h"
#include "charging.h"
#include "btsync.h"
#include "batthist.h"
#include "scrobble.h"
#include "entries.h"
#include "power.h"
#include "i18n.h"

static struct {
    int state; /* the setting: 0 not read yet, 1 off, 2 on */
    int shown; /* a label may be showing: the hide path has work to do */
    int chg; /* the charging look may be showing: the same */
    int white; /* bitmask (1 bar, 2 pull-down, 4 lock): that face's label was painted white and has not been reset to black yet */
    int style; /* 0 unread; 1 solid, 2 dots, 3 fill */
    int advanced; /* an advanced overlay may need to be restored to legacy */
    int dark; /* the backlight went off (bp_light_off) and has not come on since: the wake repaint is due */
} bp __attribute__((section(".scratch")));

static int bp_style_read(void) {
    int c = set_read(BP_STYLE_FILE, '0');
    return c >= '0' && c <= '2' ? c - '0' : BP_STYLE_SOLID;
}

int bp_style_saved(void) {
    if (!bp.style) bp.style = bp_style_read() + 1;
    return bp.style - 1;
}

static void bp_repaint(void) {
    if (*(void **)SYSTEM_BAR && access(KILL_SD, F_OK) != 0) show_sysbar_face(0);
}

int bp_style_set(int style) {
    int old = bp_style_saved();
    if (style < BP_STYLE_SOLID || style > BP_STYLE_FILL) return -1;
    if (style == old) return style;
    if (home_set_digit(BP_STYLE_FILE, style, BP_STYLE_FILL) < 0) {
        /* A directory fsync can fail after rename. Keep the effective choice,
         * try to restore the previous file, and never report success. */
        if (bp_style_read() != old) home_set_digit(BP_STYLE_FILE, old, BP_STYLE_FILL);
        pod_toast(TR("Storage unavailable"));
        return -1;
    }
    bp.style = style + 1;
    bp_repaint();
    return style;
}

void bp_style_reload(void) {
    bp.style = 0;
    bp_repaint();
}

static int bp_read_setting(void) { return set_read(BP_FILE, 0) == '1'; }

/* Settings > Battery > Battery Percentage: 1 on, 0 off (the default). */
int battpct_setting(void) { return bp_read_setting(); }

int battpct_toggle(void) {
    int next = !bp_read_setting();
    if (home_set_digit(BP_FILE, next, 1) < 0) return -1;
    bp.state = next ? 2 : 1;
    return next;
}

/* The battery voltage (BP_VOLT, microvolts, the file stock's toolsGetBatteryVoltage reads) is below stock's empty level BP_EMPTY_UV: 1, else 0 (unreadable too). */
static int bp_volt_empty(void) {
    char b[12];
    int fd = open(BP_VOLT, O_RDONLY, 0), n, i = 0, v = 0;
    if (fd < 0) return 0;
    n = read(fd, b, sizeof b - 1);
    close(fd);
    while (i < n && b[i] >= '0' && b[i] <= '9' && i < 8) v = v * 10 + (b[i++] - '0');
    if (i == 0 || i > 7 || (i < n && b[i] != '\n')) return 0;
    return v < BP_EMPTY_UV;
}

/* The gauge as a plain integer 0..100 (digits, then the end or a newline): the value, else -1. Also the Charge Limit's input (patch/charging.c). A 0 is believed only
 * while the voltage says empty: an uncalibrated gauge reads 0 with a healthy battery (issue 19, battery.md "A zero gauge"). */
int battery_gauge(void) {
    char b[8];
    int fd = open(BP_GAUGE, O_RDONLY, 0), n, i = 0, v = 0;
    if (fd < 0) return -1;
    n = read(fd, b, sizeof b - 1);
    close(fd);
    if (n < 1) return -1;
    b[n] = 0;
    while (i < n && b[i] >= '0' && b[i] <= '9' && i < 4) v = v * 10 + (b[i++] - '0');
    if (i == 0 || i > 3 || v > 100) return -1;
    if (i < n && b[i] == '\n') i++;
    if (i != n || (v == 0 && !bp_volt_empty())) return -1;
    return v;
}

/* Stock's three battery faces (show_sysbar_face 0x546d0c..0x546d4c, dropdown_showface, the lock screen) leave the low / normal test for the charging pictures: 1, else 0. */
static int bp_external(void) {
    return *(int *)POWER_EXT == 1 &&
           !(*(int *)POWER_USBSTATE == 2 && *(char *)POWER_FLAG == 1 && *(int *)USBDAC_CHARGEFLAG == 0);
}

/* Stock's faces show the charging picture (external power and not full: 0x546ee4..0x546f5c): 1, else 0. */
static int bp_charging(void) { return bp_external() && *(int *)PMUCHARGE_STATUS != 2; }

/* The stock picture also means external power, not necessarily active charging.
 * Only the new artwork reads the driver's status, and only while stock reports
 * charging. Charge Limit, stock power flags and the legacy face stay unchanged.
 * Unreadable/unknown status falls back to the existing stock indication. */
static int bp_visual_charging(int chg) {
    char b[16];
    int fd, n;
    if (!chg) return 0;
    fd = open(PWR_STATUS, O_RDONLY, 0);
    if (fd < 0) return chg;
    n = read(fd, b, sizeof b - 1);
    close(fd);
    if (n <= 0) return chg;
    if (b[n - 1] == '\n') n--;
    b[n] = 0;
    if (!strcmp(b, "Full") || !strcmp(b, "Not charging") || !strcmp(b, "Discharging")) return 0;
    return chg;
}

#define BP_NAMES(s) BP_LABEL##s, BP_BG##s, BP_LEVEL##s, BP_BOLT##s, BP_BOLT_S##s

/* One battery of root (BP_NAMES: the status bar's, the pull-down's or the lock screen's). The percentage in the label `name` (the number as its text) over the lighter grey
 * `bg`, or both hidden for pct < 0 (while chg the number is white over the body's own darker grey, without `bg`). While chg (stock shows the charging picture): the green level `lvl` with power_capacity's value over stock's white one, and a bolt:
 * `bolt` in the body's middle without the number, the small `bolt_s` right of a number of one or two digits, whose label is BP_W_CHG wide then (BP_W otherwise).
 * Everything stays insensitive. */
static void bp_face(void *root, const char *name, const char *bg, const char *lvl, const char *bolt, const char *bolt_s,
                    int mask, int pct, int chg) {
    char t[4];
    int n = 0, small = chg && pct >= 0 && pct < 100, width;
    void *w = root ? widget_lookup(root, name, 1) : (void *)0, *b;
    if (!w) return;
    if ((b = widget_lookup(root, bg, 1))) widget_set_visible(b, pct >= 0 && !chg, 0);
    if ((b = widget_lookup(root, lvl, 1))) {
        if (chg) widget_set_prop_int(b, "value", *(int *)POWER_CAPACITY);
        widget_set_visible(b, chg, 0);
    }
    if ((b = widget_lookup(root, bolt, 1))) widget_set_visible(b, chg && pct < 0, 0);
    if ((b = widget_lookup(root, bolt_s, 1))) widget_set_visible(b, small, 0);
    if (pct < 0) {
        widget_set_visible(w, 0, 0);
        return;
    }
    width = *(int *)((char *)w + 8); /* widget_t.w (BATTERY_PINS) */
    if (small ? width != BP_W_CHG : width == BP_W_CHG)
        widget_resize(w, small ? BP_W_CHG : BP_W, *(int *)((char *)w + 12));
    if (pct >= 100)
        t[n++] = '1', t[n++] = '0', t[n++] = '0';
    else {
        if (pct >= 10) t[n++] = (char)('0' + pct / 10);
        t[n++] = (char)('0' + pct % 10);
    }
    t[n] = 0;
    if (chg ||
        (bp.white & mask)) { /* white digits while charging, black again whenever this face next shows on battery */
        unsigned v[4]; /* value_t: type at 0, the uint32 at 8 */
        memset(v, 0, sizeof v);
        value_set_uint32(v, chg ? BP_INK_CHG : BP_INK);
        widget_set_style(w, "normal:text_color", v);
        if (chg)
            bp.white |= mask;
        else
            bp.white &= ~mask;
    }
    widget_set_text_utf8(w, t);
    widget_set_visible(w, 1, 0);
}

/* The advanced display uses the actual gauge, independently of POWER_CAPACITY.
 * Names match tools/advanced_battery_art.py. No allocation, I/O or new timers here. */
static void bp_visible(void *w, int on) {
    if (w && !!widget_get_visible(w) != !!on) widget_set_visible(w, on, 0);
}

static void bp_font_size(void *w, unsigned px) {
    unsigned v[4];
    memset(v, 0, sizeof v);
    value_set_uint32(v, px);
    widget_set_style(w, "normal:font_size", v);
}

/* The percentage is outside the battery. On the two bars reserve 35 px from
 * the right group, compact the clock, and leave the existing priority rules in
 * lineout.c in charge of the optional glyphs. The lock date uses the remaining
 * width rather than colliding with the new label. Restore the original geometry
 * when the number is hidden. Check geometry while shown, but only write on a change (including 12/24h changes). */
static void bp_advanced_layout(void *owner, int mask, int on) {
    void *right, *clock;
    int x, h24 = *(volatile unsigned char *)TIME_24H;
    if (mask == 4) {
        clock = widget_lookup(owner, "dclock_date", 0);
        if (clock && ((int *)clock)[W_W / 4] != (on ? 240 : 320))
            widget_resize(clock, on ? 240 : 320, ((int *)clock)[W_H / 4]);
        return;
    }
    right = widget_lookup(owner, "view_bar_right", 0);
    clock = widget_lookup(owner, "bar_dclock", 0);
    if (right) {
        x = BP_ADV_BAR_RIGHT - ((int *)right)[W_W / 4] - (on ? BP_ADV_PCT_W : 0);
        if (((int *)right)[W_X / 4] != x) widget_move(right, x, ((int *)right)[W_Y / 4]);
    }
    x = !on ? 115 : h24 ? BP_ADV_CLOCK_X_24H : BP_ADV_CLOCK_X;
    if (clock && ((int *)clock)[W_X / 4] != x) {
        widget_set_prop_str(clock, "self_layout", !on ? "default(x=115,y=0,w=90,h=100%)" :
                            h24 ? "default(x=95,y=0,w=90,h=100%)" : "default(x=98,y=0,w=90,h=100%)");
        widget_move(clock, x, ((int *)clock)[W_Y / 4]);
        bp_font_size(clock, on ? BP_ADV_CLOCK_PX : 18);
    }
}

/* Pinned MIPS widget_t parent field; isolated so host tests can model the native pointer ABI. */
static void *bp_parent(void *w) { return (void *)((int *)w)[W_PARENT / 4]; }

static int bp_advanced_face(void *root, const char *name, const char *bg, const char *lvl,
                            const char *bolt, const char *bolt_s, int mask, int style, int gauge,
                            int show_pct, int chg) {
    const char *suffix = mask == 4 ? "_lk" : mask == 2 ? "_dd" : "";
    char key[24], text[5];
    void *im, *label, *owner, *rim, *fill, *back;
    int active, was, had_pct;
    if (!root) return 0;
    snprintf(key, sizeof key, "pod_ab%s", suffix);
    im = widget_lookup(root, key, 1);
    if (!im) return 0;
    owner = bp_parent(im);
    if (!owner) return 0;
    snprintf(key, sizeof key, "pod_ab_pct%s", suffix);
    label = widget_lookup(owner, key, 0);
    rim = widget_lookup(owner, "img_battery", 0);
    fill = widget_lookup(owner, "pgbar_battery", 0);
    snprintf(key, sizeof key, "pod_bat_bg%s", suffix);
    back = widget_lookup(owner, key, 0);
    was = widget_get_visible(im);
    had_pct = label && widget_get_visible(label);
    active = style > BP_STYLE_SOLID && gauge >= 0 && gauge <= 100 && label && rim && fill && back;
    if (active) {
        int bucket = style == BP_STYLE_DOT ? (gauge > 0) + (gauge > 33) + (gauge > 66) : gauge;
        snprintf(key, sizeof key, "ab_%d_%c_%d", style, chg ? 'c' : gauge < 20 ? 'l' : 'n', bucket);
        if (strcmp(widget_get_prop_str(im, "image", ""), key) && image_base_set_image(im, key) != RET_OK)
            active = 0;
    }
    if (!active) {
        if (was) {
            bp_visible(im, 0);
            bp_visible(back, 1);
            bp_visible(rim, 1);
            bp_visible(fill, 1);
        }
        if (had_pct) {
            bp_visible(label, 0);
            bp_advanced_layout(owner, mask, 0);
        }
        return 0;
    }
    bp_visible(back, 0);
    bp_visible(fill, 0);
    bp_visible(rim, 0);
    bp_visible(widget_lookup(owner, name, 0), 0);
    bp_visible(widget_lookup(owner, bg, 0), 0);
    bp_visible(widget_lookup(owner, lvl, 0), 0);
    bp_visible(widget_lookup(owner, bolt, 0), 0);
    bp_visible(widget_lookup(owner, bolt_s, 0), 0);
    if (show_pct) {
        const unsigned *old = widget_get_text(label);
        unsigned i = 0;
        snprintf(text, sizeof text, "%d%%", gauge);
        if (old) while (text[i] && old[i] == (unsigned char)text[i]) i++;
        if (!old || text[i] || old[i]) widget_set_text_utf8(label, text);
    }
    if (had_pct || show_pct) bp_advanced_layout(owner, mask, show_pct);
    bp_visible(label, show_pct);
    bp_visible(im, 1);
    return 1;
}

static void bp_render_face(void *root, const char *name, const char *bg, const char *lvl,
                           const char *bolt, const char *bolt_s, int mask, int pct, int chg,
                           int style, int gauge, int visual_chg) {
    if ((style || bp.advanced) && bp_advanced_face(root, name, bg, lvl, bolt, bolt_s, mask,
                                                  style, gauge, pct >= 0, visual_chg)) return;
    bp_face(root, name, bg, lvl, bolt, bolt_s, mask, pct, chg);
}

/* A page's battery at its init (after stock's init and only without the kill switch): the percentage and the charging look at once, where the status bar's tick would show
 * them up to a second later. All of it is hidden in the asset, so on battery with the setting off or an unreadable gauge nothing is touched. */
static void bp_init_face(void *win, const char *name, const char *bg, const char *lvl, const char *bolt,
                         const char *bolt_s, int mask) {
    int pct = -1, gauge = -1, chg = bp_charging(), style = bp_style_saved();
    if (bp.state == 0) bp.state = bp_read_setting() ? 2 : 1;
    if (bp.state == 2 || style) gauge = battery_gauge();
    if (bp.state == 2) pct = gauge;
    if (pct < 0 && !chg && !style && !bp.advanced) return;
    bp_render_face(win, name, bg, lvl, bolt, bolt_s, mask, pct, chg, style, gauge,
                   style && gauge >= 0 ? bp_visual_charging(chg) : chg);
    if (style && gauge >= 0) bp.advanced = 1;
    if (pct >= 0) bp.shown = 1;
    if (chg) bp.chg = 1;
}

/* The lock screen's battery (patch/lockscreen.c). */
void bp_lock(void *win) { bp_init_face(win, BP_NAMES(_LK), 4); }

/* The pull-down's battery (patch/pulldown.c m1plus_pulldown_init). */
void bp_pulldown(void *dlg) { bp_init_face(dlg, BP_NAMES(_DD), 2); }

/* The hook (tools/pod.py BATTERY_SITE): stock's get_battery_capacity, then the real percentage when asked for. Returns what stock's function returned, or the percentage. */
int bp_capacity(void) {
    int cap = get_battery_capacity(), pct = -1, gauge = -1, style = 0;
    int killed = access(KILL_SD, F_OK) == 0;
    int visual_chg, chg = !killed && bp_charging(); /* get_battery_capacity has just refreshed the power state */
    void *bar, *wm;
    if (!killed) {
        if (bp.state == 0) bp.state = bp_read_setting() ? 2 : 1;
        style = bp_style_saved();
        if (bp.state == 2 || style) gauge = battery_gauge();
        if (bp.state == 2) pct = gauge;
    }
    chg_tick(killed, gauge); /* the Charge Limit (patch/charging.c), on the same tick */
    if (*(int *)HEADSET_OUTPUT == 2)
        btsync_tick(killed); /* Sync Volume (patch/btsync.c): one compare unless Bluetooth is the output */
    if (!killed) bh_poll(); /* Battery History (patch/batthist.c): starts its recorder thread while the setting is on */
    if (!killed)
        scrobble_auto_tick(); /* the automatic scrobble upload (patch/scrobble.c): a compare while Auto Upload is off */
    if (pct < 0 && !bp.shown && !chg && !bp.chg && !style && !bp.advanced)
        return cap; /* off, on battery and nothing to hide: stock, no lookups */
    if (pct >= 0) {
        /* stock picks bar_lowpower only for power_capacity <= 0, and only when it reaches that test (not on the charging / full pictures: show_sysbar_face 0x546d0c..0x546d4c) */
        *(int *)POWER_CAPACITY = cap = !bp_external() && (pct <= BP_LOW || cap <= 0) ? 0 : pct;
    }
    if (bp.dark && !*(volatile unsigned char *)BACKLIGHT_STATUS)
        return cap; /* the screen is off: no lookups, no labels (the wake repaint's call below shows them before the backlight comes on) */
    visual_chg = style && gauge >= 0 ? bp_visual_charging(chg) : chg;
    bar = *(void **)SYSTEM_BAR;
    bp_render_face(bar, BP_NAMES(), 1, pct, chg, style, gauge, visual_chg);
    wm = window_manager();
    bp_render_face(wm, BP_NAMES(_DD), 2, pct, chg, style, gauge, visual_chg);
    bp_render_face(wm, BP_NAMES(_LK), 4, pct, chg, style, gauge, visual_chg);
    bp.advanced = style && gauge >= 0;
    bp.shown = pct >= 0;
    bp.chg = chg;
    return cap;
}

/* The wake repaint (tools/pod_pins.py LIGHT_ON_SITE / LIGHT_OFF_SITE): screen_action's two toolSetBackLight calls, the one place every path (awake_screen, the power key) turns the backlight
 * on or off. Off: remember it (bp.dark). On, after an off: before the backlight comes on, on the UI thread, show_sysbar_face(0) (the status bar's own timer call; it runs bp_capacity, so the
 * battery labels follow), widget_invalidate_force(wm, null) (the whole screen dirty), then the main loop's own pair window_manager_check_and_layout (a label whose width
 * changed asks its group to lay out again) and window_manager_paint, so the first frame the panel shows is a fresh one. A screen_action(1)
 * while lit paints nothing. The kill switch present: toolSetBackLight only. */
int bp_light_on(int level) {
    int dark = bp.dark;
    bp.dark = 0; /* (first: bp_capacity skips the faces while it is set) */
    if (dark && access(KILL_SD, F_OK) != 0) {
        void *wm = window_manager();
        show_sysbar_face(0);
        np_on_wake();
        lk_on_wake();
        bc_on_wake();
        if (wm) widget_invalidate_force(wm, (void *)0), window_manager_check_and_layout(wm), window_manager_paint(wm);
    }
    return toolSetBackLight(level);
}

int bp_light_off(int level) {
    bp.dark = 1;
    np_on_dark();
    lk_on_dark();
    bc_on_dark();
    return toolSetBackLight(level);
}
