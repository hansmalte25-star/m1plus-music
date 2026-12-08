/* M1+ Music Folders: the card's folders and audio files, our own page in place of the stock folder_page (docs/modules/folders.md has the design).
 *
 * Copyright (c) 2026 Xin. MIT licence (see LICENSE).
 *
 * One window for every level, ui/m1plus_folders.bin (tools/pod_ui.py build_folders_page): the Songs page's structure (patch/songs.c): the glass navbar (Back, the small title,
 * "..." | Now Playing) over a stock list, list_view > scroll_view, whose ONE child, view_grid, holds the large title and the Play / Shuffle pills and paints the rows itself in
 * its EVT_AFTER_PAINT (an icon, the name, the chevron of a folder or the wave of what plays, the press fill, the hairline, the select marks), with no widget per row.
 *
 *   state     the stock page's own, untouched: the layer (0xa09c6c), the path, the title (0xa09a5c), the stack of scroll offsets, and the shown list, *pdeq_showlist, whose records
 *             are stSongInfo (+8 name, +0xc url, +0x34 type 2 SD / 3 OTG / 4 folder / 1 playlist file / 8 audio file). The page only calls the stock functions on it: folder_enter(record,
 *             offset) goes into a record (or reports an audio file, a missing card, ...), folder_back(&offset) one level up (0: the root is left, the state is cleared and the window
 *             closes), folder_reload() the level again. Records whose name starts with '.' are not shown (the library scan skips such folders too).
 *   levels    one window swaps its list: Back pops a level through the stock stack (the offset the list was left at comes back), at the root it closes the window. Now Playing and
 *             the dialogs open over it as over any page; when it comes to the front the list is read again only if another query replaced it.
 *   play      a file's tap is the stock row's: loadSongList(queue, name, cue, class 1) on the folder's files, then Now Playing at the file (patch/songops.c so_play, a simple
 *             navigator_to_with_context as stock's folder row does, no songerinfoflag pop). Play and Shuffle (shown while the folder holds an audio file) play its first / a random file
 *             with the in-order / Shuffle mode. The wave marks the folder or file that plays (is_folderplaying, is_playing as the stock row asks them).
 *   order     the "..." card (patch/viewsort.c): Select, then Name, Date Modified, Type (folders always first; the ticked row reverses): `vis`, the rows shown, is sorted, the stock list is not; a queue
 *             built for a play is put in the same order (fo_reorder). Saved in FOLDERS_SORT_FILE.
 *   select    the page's own multi-select on folders and audio files (a folder's tap in select mode marks it; not at the root, where there is no "..."): marks in a bitset by record, "N Selected", Select All, the bar. Delete and
 *             Add to Playlist run the stock code on the stock selection vector, which is filled from the bitset at that moment (patch/songops.c so_selection): Delete is the stock folder
 *             handler's sequence (@0x5340d0: the confirm dialog, "can't be removed" while a playlist file is open, batch_delete_file(1, list, vector, 0, 1)), Add the stock playlist
 *             picker (so_add, class 1; the stock handler's Favourites question is not asked).
 *   covers    with stock's Folder cover switch on (FOLDER_COVER) the rows are the Songs page's (64 px, a 52 px cover): a file's cover is its library album's, a folder's the album of the first
 *             library track under it; looked up one visible row a tick (fo_album_of: one targeted query, nothing kept), glyph centred in the cover box where there is none. Off: the 52 px rows.
 *   sheets    a press held on a row opens its sheet (patch/rowmenu.c): an audio file the Songs page's track sheet, a folder Play, Shuffle | Pin Folder, Add to Playlist | Play Next, Play After on its direct audio
 *             files; no hold in select mode, at the root or on a playlist file's row; Play Next / Play After are left out while upnext_add would refuse (upnext_refusal).
 *   pins      Home pins of folders (patch/pins.c kind f): Pin Folder in the folder sheet and the "..." card, the page opened at a pinned path (fo_walk), Back from that level to Home (pin_layer).
 * No hook; everything runs from the page's widgets and timers.
 */
#include "offsets.inc"
#include "stock.h"
#include "home.h"
#include "scroll.h"
#include "covercache.h"
#include "common.h"
#include "grid.h"
#include "azlist.h"
#include "i18n.h"
#include "songops.h"
#include "viewsort.h"
#include "entries.h"
#include "selmode.h"
#include "rowmenu.h"
#include "favset.h"
#include "upnext.h"
#include "folders.h"
#include "pins.h"
#include "keyboard.h"
#include "search.h"

#define ROW POD_ROW_H /* the menu rows' pitch (52): one line a row */
#define FO_ASSET "m1plus_folders"
#define FO_CLASS 1 /* the stock folder page's class (loadSongList, batch_delete_file, the picker) */
#define FO_W 320 /* the content's width: the list_view's (the scroll_view clips at 310) */
#define FO_TOP_PLAIN 60 /* the first row when there are no pills: under the large title (SG_PILL_Y 52 + 8) */
#define FO_END 24 /* the air under the last row */
/* The menu rows' numbers (tools/mod_icons.py POD_ICON 24, POD_ICON_X 16, POD_TEXT_X 56): a 24 px bare white Lucide glyph at x 16, the text at x 56, the hairline from there. The names are cut at
 * FO_TEXT_END: the wave (24 px, x 262) and the chevron (the shared list chevron, x 288) follow. */
#define FO_ICON 24
#define FO_ICON_X 16
#define FO_ICON_Y ((ROW - FO_ICON) / 2)
/* With stock's Folder cover switch on the rows keep this pitch and text column; only a row that has a cover differs: a 40 px cover (the size of stock's own folder-row icon, img_icon of
 * folder_create_tablerow) at x 8, centred in the row, in place of the glyph (the Songs page's LIST_R corners) */
#define FO_COVER 40
#define FO_COVER_X 8
#define FO_COVER_Y ((ROW - FO_COVER) / 2)
#define FO_LOAD_MS 16 /* one cover (and its path lookup) a tick */
#define FO_SQL_PATH 300 /* the longest path a library lookup is made for */
#define FO_TEXT_X 56
#define FO_TEXT_END 256 /* the name's end on a file row (no chevron) and the wave's x 262 */
#define FO_MARK_X 262
/* A row with a chevron (folder, storage) that plays: the wave sits 8 px before the chevron and the name ends before it */
#define FO_MARK_X_CHEV 254
#define FO_TEXT_END_CHEV 248
#define FO_FIT_NARROW \
    0x100 /* a tile's fit bit of ours (over GRID_FIT_*): the name was cut for the playing folder's width */
#define FO_CHEV_X LIST_CHEV_X /* 288: the shared list chevron */
#define FO_TEXT_Y ((ROW - LIST_TITLE_H) / 2) /* the name centred in the row */
/* the most entries a level may have for Date Modified: one statx each, run when the level is read (more: the row is not
   offered there and the level shows by Name) */
#define FO_STAT_MAX 2000
#define FO_AT_FDCWD (-100)
#define FO_STATX_MTIME 0x40u /* STATX_MTIME; stx_mtime.tv_sec is the word at byte 112 of the 256-byte struct statx */
#define FO_TITLE_END_NP 260 /* the small title's end when Now Playing is the disc alone (NAV_PLAY_X) */
#define FO_NAME_MAX 160 /* bytes of a name kept (the tile keeps 47 characters anyway) */
#define FO_DEPTH_MAX \
    PIN_PATH /* the most folder_back calls that clear the stock state: a pinned path (under PIN_PATH bytes, 2 or more a level) has fewer levels */
#define FO_SEARCH_MAX 512 /* paths retained; bounded RAM */
#define FO_SEARCH_DEPTH 24 /* open directory handles at once; no symlinks followed */
#define FO_SEARCH_BATCH 48 /* directory entries per UI timer tick */
#define FO_SEARCH_MS 30
#define FO_PLAYING_MAX 32 /* rows in view are at most GRID_VIEW_H / ROW + 2 */

/* The glyphs are the menu rows' images (pod_ic_folders, pod_ic_playlists, pod_ic_cdripper, pod_ic_nowplaying: the wave) and three of ours (tools/mod_icons.py FOLDER_ROWS) */
enum { FO_I_FOLDER, FO_I_SD, FO_I_USB, FO_I_CD, FO_I_LIST, FO_I_FILE, FO_I_WAVE, FO_ICONS };
static const char *const FO_ICON_NAME[FO_ICONS] = {"pod_ic_folders",   "fo_ic_sd",         "pod_ic_usbmode",
                                                   "pod_ic_cdripper",  "pod_ic_playlists", "fo_ic_file",
                                                   "pod_ic_nowplaying"};

enum { T_LIST = 1, T_SD = 2, T_OTG = 3, T_DIR = 4, T_FILE = 8 }; /* a record's type (+0x34) */

#define P(w, off) (*(void **)((char *)(w) + (off)))

static struct {
    void *win, *view, *sv, *status, *title, *big, *fade, *back, *np;
    /* btn_select: the Select button in the "..." place on a playlist file's tracks (fo_direct) */
    void *btn_more, *btn_select, *btn_selall, *btn_play, *btn_shuffle, *btn_add, *btn_del, *bar;
    void *st_title, *st_sub; /* hidden labels whose styles are the row's text styles */
    void *list; /* the stock list the index is of (*pdeq_showlist when valid) */
    void *first; /* its first record: with the size, tells a list another query replaced */
    unsigned count; /* its records */
    int *vis; /* the records shown, in order: the stock list without the dot names */
    unsigned nvis;
    int nfile; /* audio files among them */
    int first_file; /* the record of the first one in the order shown, -1 for none */
    vs_t vs; /* the "..." card (patch/viewsort.c): Select, Name, Date Modified, Type */
    int menu; /* the card is open */
    char query[KB_MAX + 1]; /* an independent SD search, never modifies stock records */
    int sort, rev; /* the saved order (FOLDERS_SORT_FILE): 0 Name, 1 Date Modified, 2 Type; rev = Z-A / Oldest First */
    int eff,
        eff_rev; /* the order this level is shown in: the saved one, or Name when the level is too big for Date Modified */
    int *mt; /* the modification times by record while Date Modified shows (count ints), else NULL */
    unsigned *rk; /* the queue's play ranks while fo_reorder runs */
    rowmenu_t
        rm; /* the long press sheets: the track sheet of a file, the five-row sheet of a folder (patch/rowmenu.c) */
    m1_sel_t sel; /* the select mode's marks (by record) and chrome (patch/selmode.c); can: fo_can */
    int select; /* select mode */
    int press; /* the row under the finger, + 1 */
    int down; /* the row a press began on, + 1 */
    m1_tap_t tap; /* and where */
    int title_on; /* the small title is shown */
    int noscroll; /* the scroll events could not be bound: the navbar keeps its title */
    int picker; /* the stock playlist picker is open over this page */
    unsigned stale_timer;
    char title_save[0x200]; /* nagvation_title across the picker */
    void *chev; /* the chevron */
    void *ic[FO_ICONS]; /* the glyphs, FO_ICON px */
    grid_t g; /* the rows' texts: the ring (a tile holds a name cut to its width and, with covers on, its cover) */
    int cov; /* stock's Folder cover switch was on when the level was read: the Songs page's rows with covers */
    cc_cmap_t *cmap; /* the library's albums -> cover files (cc_cmap_build), made on the first lookup of the page */
    int cmap_tried;
    unsigned more_timer; /* the cover loader's timer */
    int pin_layer; /* the stock layer a Home pin opened the page at (fo_walk), 0 when the page opened from the menu or the walk did not reach: Back there leaves to Home */
} fo __attribute__((section(".scratch")));

static struct {
    char **results;
    unsigned n, depth, timer;
    void *dirs[FO_SEARCH_DEPTH];
    unsigned ends[FO_SEARCH_DEPTH];
    char path[PIN_PATH];
    int partial;
} fsearch __attribute__((section(".scratch")));

static void fo_walk(const char *path);
static unsigned fo_under(const char *path, const char *dir);
static void fo_search_clear(void);
static void fo_search_pick(unsigned r);
static unsigned fo_visible(void) { return fo.query[0] ? fsearch.n : fo.nvis; }
static int fo_on_stale(const void *unused);
static void fo_kick(void);
static void fo_cap(void);
static void fo_select(int on);

static int fo_off(void) { return grid_sv_off(fo.sv); }

/* The index is of the stock list as long as that list is still in *pdeq_showlist, as big, and starts with the same record. */
static int fo_valid(void) {
    void *cur = *(void **)PDEQ_SHOWLIST;
    return grid_list_same(cur, fo.list, fo.count, fo.first);
}

static int fo_type(int rec) { return I(deque_at(fo.list, (unsigned)rec), REC_TYPE); }
static int fo_markable(int type) { return type == T_FILE || type == T_DIR; }
static int fo_type(int rec);
/* The rows select mode marks: the folders and audio files shown (not the dot names). */
static int fo_can(void *ctx, int rec) {
    (void)ctx;
    return fo_markable(fo_type(rec)) && *cc_str(deque_at(fo.list, (unsigned)rec), REC_NAME) != '.';
}
static int fo_root(void) { return *(int *)FOLDER_LAYER <= 1; } /* the list of storages: nothing to select there */

/* ---------------------------------------------------------------------------
 * Geometry: the large title (and the pills when the folder holds an audio file), then one ROW per shown record
 */
static int fo_top(void) { return !fo.query[0] && fo.nfile ? SG_TOP : FO_TOP_PLAIN; }
static int fo_row_y(int r) { return fo_top() + r * ROW; }
static int fo_pad(void) {
    return fo.select ? SG_BAR_H : 0;
} /* the bar covers the window's last SG_BAR_H rows: the list scrolls clear of it */
static int fo_content(void) { return fo_top() + (int)fo_visible() * ROW + FO_END + fo_pad(); }

static int fo_max_scroll(void) {
    int m = fo_content() - GRID_VIEW_H;
    return m > 0 ? m : 0;
}

/* The row under content point y, -1 for the title block and the air below the last row. */
static int fo_at(int y) {
    int r = (y - fo_top()) / ROW;
    return y < fo_top() || r >= (int)fo_visible() ? -1 : r;
}

/* The rows [*r0, *r1] that touch the view (r1 < r0 for none). */
static void fo_span(int *r0, int *r1) {
    int s = fo_off(), n = (int)fo_visible();
    *r0 = s <= fo_top() ? 0 : (s - fo_top()) / ROW;
    *r1 = s + GRID_VIEW_H - 1 < fo_top() ? -1 : (s + GRID_VIEW_H - 1 - fo_top()) / ROW;
    if (*r1 > n - 1) *r1 = n - 1;
}

/* The select mode moves the row's content right by one column. */
static int fo_shift(void) { return fo.select ? SG_SEL_COL : 0; }
static int fo_tx(void) { return FO_TEXT_X + fo_shift(); }

/* ---------------------------------------------------------------------------
 * The order (docs/modules/folders.md "Order"): the stock list is never reordered; `vis` (the records shown) is sorted. Folders come before files in every order. Name: the lists' name order
 * (cc_key_cmp: digit runs by value, case folded), Z-A reversed inside each group. Date Modified: newest first, one statx per entry. Type: the extension, then the name; Z-A reverses the extension
 * only, and folders (no type) stay by name. A level of the storages and a playlist file's tracks keep their own order.
 * The tracks of a CUE image (stock's parser @0x5eabdc makes one record per TRACK: the name is the TITLE, the path is the image's for all of them) are ordered as the image file would be
 * (its file name, its type, its date) and stay together in the CUE's order (by start) in every order and direction, as stock's own comparator keeps them (@0x5e1c30: two CUE records of
 * one path are never exchanged, two of different paths go by path).
 */
static const char *fo_name(int rec) { return cc_str(deque_at(fo.list, (unsigned)rec), REC_NAME); }
static const char *fo_url(int rec) { return cc_str(deque_at(fo.list, (unsigned)rec), REC_PATH); }
static int fo_group(int rec) { return fo_type(rec) == T_FILE || fo_type(rec) == T_LIST; } /* 0 folders, 1 files */
static int fo_m3u(void) { return *(char *)FOLDER_M3U != 0; } /* the level is a playlist file's tracks */
/* The card would hold Select alone (a playlist file's tracks): the navbar's Select button takes the "..." place, no
 * card. */
static int fo_direct(void) { return fo_m3u(); }

/* The text after the last dot (the extension; "" for none). */
static const char *fo_ext(const char *name) {
    const char *dot = (const char *)0;
    for (; *name; ++name)
        if (*name == '.') dot = name + 1;
    return dot ? dot : "";
}

/* A CUE track (the stock rows' test @0x526848, on an audio file's record). */
static int fo_cue(int rec) {
    void *r = deque_at(fo.list, (unsigned)rec);
    return I(r, REC_TYPE) == T_FILE && (I(r, REC_CUE_START) > 0 || I(r, REC_CUE_END) > 0);
}
/* The name a record is ordered by: its own, or for a CUE track the image's file name (the path after its last '/'). */
static const char *fo_key(int rec) {
    const char *p, *base;
    if (!fo_cue(rec)) return fo_name(rec);
    for (p = base = fo_url(rec); *p; ++p)
        if (*p == '/') base = p + 1;
    return base;
}

static int fo_cmp(unsigned a, unsigned b) {
    int c, g = fo_group((int)a), rev = fo.eff_rev;
    const char *na = fo_key((int)a), *nb = fo_key((int)b);
    if (g != fo_group((int)b)) return g - fo_group((int)b);
    if (fo.eff == 1 && fo.mt && fo.mt[a] != fo.mt[b]) { /* Newest First; Oldest First reverses it */
        c = fo.mt[a] > fo.mt[b] ? -1 : 1;
        return rev ? -c : c;
    }
    if (fo.eff == 2 && g && (c = cc_key_cmp(fo_ext(na), fo_ext(nb))) != 0) return rev ? -c : c;
    if ((c = cc_key_cmp(na, nb)) != 0) return fo.eff == 0 && rev ? -c : c;
    if (g && fo_cue((int)a) && fo_cue((int)b) &&
        !strcmp(fo_url((int)a), fo_url((int)b))) { /* one image's tracks: the CUE's order */
        void *ra = deque_at(fo.list, a), *rb = deque_at(fo.list, b);
        if (I(ra, REC_CUE_START) != I(rb, REC_CUE_START)) return I(ra, REC_CUE_START) < I(rb, REC_CUE_START) ? -1 : 1;
    }
    return a < b ? -1 : a > b;
}

/* The modification time of a path (seconds; 0 when the statx call fails). */
static int fo_mtime(const char *path) {
    unsigned sx[64];
    return ft_statx(FO_AT_FDCWD, path, 0, FO_STATX_MTIME, sx) == 0 && (sx[0] & FO_STATX_MTIME) ? (int)sx[28] : 0;
}

/* The saved order, or Name when this level cannot show it: Date Modified needs one statx per entry, so a level of more than FO_STAT_MAX entries is shown by Name. */
static int fo_date_ok(void) { return fo.nvis <= FO_STAT_MAX && !fo_m3u(); }

/* Sorts `vis` (the records shown) in the saved order and finds the first audio file in it. */
static void fo_order(void) {
    unsigned i;
    fo.eff = fo.sort, fo.eff_rev = fo.rev;
    free(fo.mt);
    fo.mt = (int *)0;
    if (fo_root() || fo_m3u())
        fo.eff = 0,
        fo.eff_rev = 0; /* (the storages are three fixed rows; a playlist file's tracks play in the file's order) */
    else {
        if (fo.eff == 1 && (!fo_date_ok() || !(fo.mt = calloc(fo.count, sizeof(int))))) fo.eff = 0, fo.eff_rev = 0;
        for (i = 0; fo.mt && i < fo.nvis; ++i) fo.mt[fo.vis[i]] = fo_mtime(fo_url(fo.vis[i]));
        if (fo.nvis > 1) cc_heapsort((unsigned *)fo.vis, fo.nvis, fo_cmp);
    }
    for (i = 0, fo.first_file = -1; i < fo.nvis; ++i)
        if (fo_type(fo.vis[i]) == T_FILE) {
            fo.first_file = fo.vis[i];
            break;
        }
}

/* The folder this level lists, for Pin Folder: the parent directory of the first record's url (every record of a level is a child of it; a CUE image's tracks carry the image's path, in the same folder). The stock path buffer
 * is not read. Copied to out and 1 when it can be pinned (pins_folder_ok); else out is "": the root, a playlist file's tracks, a level with no record, a storage's own listing. */
static int fo_level_path(char *out, unsigned size) {
    const char *u, *cut;
    out[0] = 0;
    if (fo_root() || fo_m3u() || !fo.list || !fo.count) return 0;
    u = fo_url(0), cut = strrchr(u, '/');
    if (!cut || cut == u || (unsigned)(cut - u) >= size) return 0;
    memcpy(out, u, (unsigned)(cut - u)), out[cut - u] = 0;
    if (pins_folder_ok(out)) return 1;
    out[0] = 0;
    return 0;
}

/* Pin Folder / Unpin Folder for the folder at path, by what the pins file says now. */
static void fo_pin_toggle(const char *path) {
    if (pins_has_folder(path))
        pins_unpin_folder(path);
    else
        pins_pin_folder(path);
}

/* The rows the "..." card offers on this level: Select, Pin Folder / Unpin Folder (slot 8, where the level's folder can be pinned) and the three orders (Date Modified only where fo_date_ok); a playlist file's tracks have no order. */
static unsigned fo_offers(void) {
    char path[PIN_PATH];
    unsigned m = VS_WITH_SELECT;
    if (fo.query[0]) return VS_WITH_SEARCH;
    if (!fo_m3u()) {
        m |= 1u << 0 | 1u << 2 | (fo_date_ok() ? 1u << 1 : 0);
        if (fo.list && fo.count && fo_valid() && fo_under(fo_url(0), "/mnt/mmc")) m |= VS_WITH_SEARCH;
    }
    if (fo_level_path(path, sizeof path)) m |= VS_WITH_ACT2;
    return m;
}

/* The queue loadSongList built (the folder's audio files in the stock order) put in the order shown: each record takes the place of the row with its path and CUE start (a binary search
 * over the rows by both: the tracks of a CUE image share the path); a file the page does not show (a dot name) goes last. Returns where `pick` is now, -1 with nothing changed when memory is short. In place: the records are exchanged by cycles. */
static int fo_start(int rec) { return I(deque_at(fo.list, (unsigned)rec), REC_CUE_START); }
static int fo_path_cmp(unsigned a, unsigned b) {
    int c = strcmp(fo_url(fo.vis[a]), fo_url(fo.vis[b]));
    if (!c && fo_start(fo.vis[a]) != fo_start(fo.vis[b])) c = fo_start(fo.vis[a]) < fo_start(fo.vis[b]) ? -1 : 1;
    return c ? c : a < b ? -1 : a > b;
}

static int fo_rank_cmp(unsigned a, unsigned b) {
    return fo.rk[a] != fo.rk[b] ? (fo.rk[a] < fo.rk[b] ? -1 : 1) : a < b ? -1 : a > b;
}

static int fo_reorder(void *queue, void *pick) {
    unsigned n = deque_size(queue), i, lo, hi;
    unsigned *byp = (unsigned *)calloc(fo.nvis + 1, sizeof(unsigned)),
             *ord = (unsigned *)calloc(n + 1, sizeof(unsigned));
    unsigned char *done = (unsigned char *)calloc(n + 1, 1);
    const char *want =
        cc_str(pick, REC_PATH); /* (the record may be one of the queue's: kept before the records move) */
    int want_start = I(pick, REC_CUE_START), ret = -1;
    fo.rk = (unsigned *)calloc(n + 1, sizeof(unsigned));
    if (!byp || !ord || !done || !fo.rk) goto out;
    for (i = 0; i < fo.nvis; ++i) byp[i] = i;
    cc_heapsort(byp, fo.nvis, fo_path_cmp);
    for (i = 0; i < n; ++i) {
        const char *path = cc_str(deque_at(queue, i), REC_PATH);
        int start = I(deque_at(queue, i), REC_CUE_START);
        lo = 0, hi = fo.nvis, fo.rk[i] = fo.nvis + i; /* (not shown: after the rows, in the stock order) */
        while (lo < hi) {
            unsigned mid = (lo + hi) / 2;
            int c = strcmp(fo_url(fo.vis[byp[mid]]), path);
            if (!c && fo_start(fo.vis[byp[mid]]) != start) c = fo_start(fo.vis[byp[mid]]) < start ? -1 : 1;
            if (!c) {
                fo.rk[i] = byp[mid];
                break;
            }
            if (c < 0)
                lo = mid + 1;
            else
                hi = mid;
        }
        ord[i] = i;
    }
    cc_heapsort(ord, n, fo_rank_cmp); /* ord[k] = the queue record that goes to place k */
    for (i = 0; i < n; ++i) { /* the cycles of the permutation */
        unsigned j = i;
        char tmp[REC_SIZE];
        if (done[i]) continue;
        memcpy(tmp, deque_at(queue, i), REC_SIZE);
        for (;;) {
            unsigned src = ord[j];
            done[j] = 1;
            if (src == i) {
                memcpy(deque_at(queue, j), tmp, REC_SIZE);
                break;
            }
            memcpy(deque_at(queue, j), deque_at(queue, src), REC_SIZE);
            j = src;
        }
    }
    for (i = 0, ret = -1; i < n; ++i)
        if (!strcmp(cc_str(deque_at(queue, i), REC_PATH), want) && I(deque_at(queue, i), REC_CUE_START) == want_start) {
            ret = (int)i;
            break;
        }
out:
    free(byp);
    free(ord);
    free(done);
    free(fo.rk);
    fo.rk = (unsigned *)0;
    return ret;
}

/* ---------------------------------------------------------------------------
 * The tiles: the name (a file's without its extension) and a file's extension in capitals, from the stock record
 */
static void fo_prep(grid_tile_t *t, int rec_i) {
    void *rec = deque_at(fo.list, (unsigned)rec_i);
    const char *name = cc_str(rec, REC_NAME);
    char title[FO_NAME_MAX];
    unsigned n = 0;
    while (name[n] && n < sizeof title - 1) title[n] = name[n], ++n;
    if (name[n]) /* a name cut short is cut before a character, not inside one */
        while (n > 0 && ((unsigned char)name[n] & 0xc0) == 0x80) --n;
    title[n] = 0;
    grid_set(t, title, "", 0);
}

static grid_tile_t *fo_tile(int r) {
    int r0, r1, fresh;
    grid_tile_t *t;
    fo_span(&r0, &r1);
    t = grid_tile(&fo.g, r, r0 - 2, r1 + 2, &fresh);
    if (fresh) fo_prep(t, fo.vis[r]);
    return t;
}

/* The names are cut to a width that the select mode changes: every tile's texts are made again from the record. */
static void fo_retext(void) {
    int i;
    for (i = 0; fo.g.tiles && fo.list && i < fo.g.n; ++i) {
        grid_tile_t *t = &fo.g.tiles[i];
        if (t->album && t->album - 1 < (int)fo.nvis) fo_prep(t, fo.vis[t->album - 1]), t->fit = 0;
    }
}

/* ---------------------------------------------------------------------------
 * Paint: the rows in one EVT_AFTER_PAINT of the content view. Coordinates are the window's (its top is 0): the scroll_view has moved the canvas up by yoffset, which the paint
 * adds back (CANVAS_OY) for its duration, as the Songs page does. A bitmap is cut to the view by hand.
 */
static void fo_blit(void *canvas, void *bmp, int w, int h, int x, int y) {
    grid_blit_from(canvas, bmp, 0, 0, w, h, x, y, GRID_VIEW_H);
}

/* The record's glyph: the storage's (the CD Library, the Ripper folder of the card, has its disc), the folder's, the playlist file's or the audio file's. */
static void *fo_glyph(int rec_i) {
    void *rec = deque_at(fo.list, (unsigned)rec_i);
    int type = I(rec, REC_TYPE), i;
    static const char ripper[] = "/mnt/mmc/Ripper";
    const char *url = cc_str(rec, REC_PATH);
    if (type == T_SD) {
        for (i = 0; ripper[i] && url[i] == ripper[i]; ++i) {
        }
        return fo.ic[ripper[i] || url[i] ? FO_I_SD : FO_I_CD];
    }
    return fo.ic[type == T_OTG ? FO_I_USB : type == T_DIR ? FO_I_FOLDER : type == T_LIST ? FO_I_LIST : FO_I_FILE];
}

/* Whether the record plays: an audio file by the stock row's question (class 1, its cue start, name and url), a folder by is_folderplaying(url). */
static int fo_playing(int rec_i) {
    void *rec = deque_at(fo.list, (unsigned)rec_i);
    int type = I(rec, REC_TYPE);
    if (type == T_FILE)
        return is_playing(FO_CLASS, I(rec, REC_CUE_START), (const char *)P(rec, REC_NAME),
                          (const char *)P(rec, REC_PATH));
    if (type == T_SD || type == T_OTG || type == T_DIR) return is_folderplaying((const char *)P(rec, REC_PATH));
    return 0;
}

/* ---------------------------------------------------------------------------
 * Covers (stock's Folder cover switch): a file's cover is its album's, a folder's the album of the first library track under it. The library is asked one path at a time, one row a tick, for
 * the rows in view (never from a paint): `select * from songtable where fileurl=<path>` for a file, and for a folder the first path of the range <path>/ .. <path>0 (`order by fileurl
 * limit 1`: one record, a scan of the table with no sort and no list kept). The record lands in *tools_pdeq_directory (the Daily Mix's way) and is cleared at once; *pdeq_showlist, the
 * page's list, is not touched. The album's cover file comes from the cover map (cc_cmap_build: one getAllAlbum query, 8 bytes an album, made on the first lookup). Nothing is built or written.
 */
int fo_album_of(const char *path, int dir, char *out, unsigned n) {
    static const char file_head[] = "select * from songtable where fileurl='",
                      dir_head[] = "select * from songtable where fileurl>='";
    char sql[4 * FO_SQL_PATH + 96],
        *o = sql; /* a folder's query holds the path twice, and each apostrophe is doubled */
    const char *p;
    void *dq = (void *)0;
    unsigned len = 0;
    *out = 0;
    for (p = path; *p; ++p)
        if (p - path >= FO_SQL_PATH) return 0;
    if (!*path) return 0;
    memcpy(o, dir ? dir_head : file_head, dir ? sizeof dir_head - 1 : sizeof file_head - 1);
    o += dir ? sizeof dir_head - 1 : sizeof file_head - 1;
    for (p = path; *p; ++p) {
        if (*p == '\'') *o++ = '\'';
        *o++ = *p;
    }
    if (dir) {
        memcpy(o, "/' and fileurl<'", 16), o += 16;
        for (p = path; *p; ++p) {
            if (*p == '\'') *o++ = '\'';
            *o++ = *p;
        }
        memcpy(o, "0' order by fileurl limit 1", 28);
    } else
        memcpy(o, "' limit 1", 10);
    if (toolsQueryDbTable(STOCK_DB_PATH, sql, STOCK_SONG_ROW, 0) >= 0) dq = *(void **)PDEQ_TOOLS_TMP;
    if (dq && deque_size(dq)) {
        p = cc_str(deque_at(dq, 0), REC_ALBUM);
        while (p[len] && len < n - 1) out[len] = p[len], ++len;
        out[len] = 0;
    }
    if (dq) deque_clear(dq);
    return len != 0;
}

/* The cover of a row's tile: art 1 with its picture, or 2 (the glyph). Storages and playlist files have none; neither has a record the library does not know. */
static void fo_art(grid_tile_t *t, int rec_i) {
    void *rec = deque_at(fo.list, (unsigned)rec_i);
    int type = I(rec, REC_TYPE);
    char album[256], url[80];
    unsigned key;
    t->art = 2;
    if (type != T_FILE && type != T_DIR) return;
    if (!fo.cmap_tried) fo.cmap = cc_cmap_build((cc_cmap_stat_t *)0), fo.cmap_tried = 1;
    if (!fo.cmap || !fo_album_of(cc_str(rec, REC_PATH), type == T_DIR, album, sizeof album)) return;
    key = cc_cmap_key(fo.cmap, album);
    if (key && cc_url(url, key)) grid_art_url(&fo.g, t, url);
}

/* The visible row still to try, the one nearest the middle of the view (-1: none). */
static int fo_next_load(void) {
    int r0, r1, r, best = -1, bd = 0x7fffffff;
    if (!fo.cov || !fo.g.tiles || !fo.nvis || !fo_valid()) return -1;
    fo_span(&r0, &r1);
    for (r = r0; r <= r1; ++r) {
        grid_tile_t *t = fo_tile(r);
        int d = m1_abs(fo_row_y(r) - fo_off() + ROW / 2 - GRID_VIEW_H / 2);
        if (t->art) continue;
        if (d < bd) bd = d, best = r;
    }
    return best;
}

static int fo_on_load(const void *unused) {
    int r;
    (void)unused;
    fo.more_timer = 0;
    if (!fo.view) return RET_OK;
    if (grid_moving(fo.sv)) { /* nothing is looked up or decoded while the list moves */
        fo_kick();
        return RET_OK;
    }
    r = fo_next_load();
    if (r >= 0) {
        fo_art(fo_tile(r), fo.vis[r]);
        grid_sv_redraw(fo.sv);
    }
    fo_kick();
    return RET_OK;
}

static void fo_kick(void) {
    if (!fo.query[0] && !fo.more_timer && fo.view && fo.cov && fo_next_load() >= 0)
        fo.more_timer = timer_add(fo_on_load, (void *)0, FO_LOAD_MS);
}

static void fo_paint_rows(void *canvas) {
    int r0, r1, r, off = fo_off(), tx = fo_tx(), rh = ROW;
    unsigned playing = 0; /* bit r - r0 */
    fo_span(&r0, &r1);
    if (r1 - r0 >= FO_PLAYING_MAX) r1 = r0 + FO_PLAYING_MAX - 1;
    for (r = r0; r <= r1; ++r) {
        int rec = fo.vis[r], type = fo_type(rec), y = fo_row_y(r) - off;
        grid_tile_t *t = fo.cov ? fo_tile(r) : (grid_tile_t *)0;
        if (fo_playing(rec)) playing |= 1u << (r - r0);
        if (fo.press == r + 1 && !fo.select) az_fill(canvas, 0, y, y + rh - 1, FO_W, LIST_PRESS);
        m1_sel_paint(&fo.sel, canvas, rec, y, rh, FO_W, (SG_SEL_COL - SG_MARK) / 2, GRID_VIEW_H);
        if (t && t->art == 1) /* the cover, its corners cut in the bitmap */
            fo_blit(canvas, t->bmp, FO_COVER, FO_COVER, FO_COVER_X + fo_shift(), y + FO_COVER_Y);
        else
            fo_blit(canvas, fo_glyph(rec), FO_ICON, FO_ICON, FO_ICON_X + fo_shift(), y + FO_ICON_Y);
        if ((playing >> (r - r0)) & 1)
            fo_blit(canvas, fo.ic[FO_I_WAVE], FO_ICON, FO_ICON, type != T_FILE ? FO_MARK_X_CHEV : FO_MARK_X,
                    y + FO_ICON_Y);
        if (type != T_FILE) fo_blit(canvas, fo.chev, POD_CHEV_W, POD_CHEV_H, FO_CHEV_X, y + (rh - 1 - POD_CHEV_H) / 2);
        az_fill(canvas, tx, y + rh - 1, y + rh, FO_W - 10 - tx, LIST_HAIR);
    }
    widget_prepare_text_style(fo.st_title, canvas);
    for (r = r0; r <= r1; ++r) {
        int narrow = fo_type(fo.vis[r]) != T_FILE && ((playing >> (r - r0)) & 1);
        int end = narrow ? FO_TEXT_END_CHEV : FO_TEXT_END;
        grid_tile_t *t = fo_tile(r);
        void *rec = deque_at(fo.list, (unsigned)fo.vis[r]);
        int fw = I(rec, REC_TYPE) == T_FILE && fs_has_rec(rec) ? FS_STAR_ROOM : 0, y = fo_row_y(r) - off;
        if (!(t->fit & FO_FIT_NARROW) != !narrow ||
            t->favw !=
                fw) { /* the width changed with the wave, or the star's room did: the name is cut again from the record */
            t->favw = fw;
            fo_prep(t, fo.vis[r]), t->fit = narrow ? FO_FIT_NARROW : 0;
        }
        grid_text(canvas, t, 0, tx, y + (rh - LIST_TITLE_H) / 2, end - tx - fw, LIST_TITLE_H, 0);
        if (fw) fs_star_after(canvas, fo.win, t, tx, y + (rh - LIST_TITLE_H) / 2, LIST_TITLE_H, GRID_VIEW_H);
    }
}

/* Search rows use their own paths, not records of the stock deque. A relative path distinguishes duplicate names. */
static void fo_paint_search(void *canvas) {
    int r0, r1, r, off = fo_off();
    fo_span(&r0, &r1);
    widget_prepare_text_style(fo.st_title, canvas);
    for (r = r0; r <= r1; ++r) {
        int y = fo_row_y(r) - off, fresh;
        grid_tile_t *t = grid_tile(&fo.g, r, r0 - 2, r1 + 2, &fresh);
        const char *path = fsearch.results[r], *name = strrchr(path, '/');
        if (fresh) grid_set(t, name ? name + 1 : path, path + 9, 0);
        if (fo.press == r + 1) az_fill(canvas, 0, y, y + ROW - 1, FO_W, LIST_PRESS);
        fo_blit(canvas, fo.ic[FO_I_FOLDER], FO_ICON, FO_ICON, FO_ICON_X, y + FO_ICON_Y);
        fo_blit(canvas, fo.chev, POD_CHEV_W, POD_CHEV_H, FO_CHEV_X, y + (ROW - 1 - POD_CHEV_H) / 2);
        az_fill(canvas, FO_TEXT_X, y + ROW - 1, y + ROW, FO_W - 10 - FO_TEXT_X, LIST_HAIR);
        widget_prepare_text_style(fo.st_title, canvas);
        grid_text(canvas, t, 0, FO_TEXT_X, y + 2, FO_CHEV_X - FO_TEXT_X - 6, LIST_TITLE_H, 0);
        widget_prepare_text_style(fo.st_sub, canvas);
        grid_text(canvas, t, 1, FO_TEXT_X, y + 27, FO_CHEV_X - FO_TEXT_X - 6, LIST_SUB_H, 0);
    }
}

static int fo_on_paint(void *ctx, void *e) {
    void *canvas = e ? *(void **)((char *)e + EVENT_PAINT_CANVAS) : (void *)0;
    int off = fo_off();
    (void)ctx;
    if (!canvas || !fo.view || !fo.g.tiles || !fo_visible()) return RET_OK;
    if (fo.query[0]) {
        I(canvas, CANVAS_OY) += off;
        fo_paint_search(canvas);
        I(canvas, CANVAS_OY) -= off;
        return RET_OK;
    }
    if (!fo_valid()) { /* another query replaced the stock list: nothing of it is read; the page reads it again when it is on top */
        if (!fo.stale_timer) fo.stale_timer = timer_add(fo_on_stale, (void *)0, 100);
        return RET_OK;
    }
    I(canvas, CANVAS_OY) += off;
    fo_paint_rows(canvas);
    I(canvas, CANVAS_OY) -= off;
    return RET_OK;
}

/* ---------------------------------------------------------------------------
 * The titles: the large one in the content, the small one in the navbar once the large one has scrolled away (and in an empty folder, where nothing scrolls)
 */
static const char *fo_text(void) {
    return fo.query[0] ? fo.query : fo_root() ? TR("Folders") : (const char *)FOLDER_TITLE;
} /* the root list says "Folders" (the stock title is the singular), a folder its name */

static void fo_title_update(void) {
    m1_title_set(fo.title, &fo.title_on, fo.noscroll || fo.select || !fo_visible() || m1_title_gone(fo_off(), 0));
    /* The navbar's fade (an insensitive image, built hidden) is for rows passing under the bar: shown while the list is scrolled, hidden at rest, where it would darken
     * the large title. Never a touch target. */
    if (fo.fade) {
        grid_fade(fo.fade, fo_off() > 0);
    }
}

static void
fo_head(void) { /* the navbar's title: the select mode's (patch/selmode.c), else the level's name cut to its room */
    if (!fo.select) {
        az_fit(fo.title, fo_text());
        return;
    }
    m1_sel_head(&fo.sel);
}

/* The scroll_view's EVT_SCROLL (every change of its offset) and scroll end. */
static int fo_on_scroll(void *ctx, void *e) {
    (void)ctx;
    (void)e;
    if (fo.view) fo_title_update();
    fo_kick();
    return RET_OK;
}

/* ---------------------------------------------------------------------------
 * Reading the stock list
 */
static void fo_size(void) {
    int h = fo_visible() ? fo_content() : GRID_VIEW_H;
    widget_resize(fo.view, FO_W, h);
    widget_set_prop_int(fo.sv, "virtual_h", h);
}

/* The pills belong to a folder that holds an audio file; in select mode they stay, dim and dead (their disabled style). */
static void fo_pills(void) {
    int files = !fo.query[0] && fo.nfile != 0;
    widget_set_visible(fo.btn_play, files, 0);
    widget_set_visible(fo.btn_shuffle, files, 0);
    widget_set_sensitive(fo.btn_play, files && !fo.select);
    widget_set_sensitive(fo.btn_shuffle, files && !fo.select);
}

/* The stock list as the page shows it: the index of the shown records, the marks, the titles. keep: the scroll offset stays (a list read again); else the top. */
static void fo_load(int keep) {
    int at = keep ? fo_off() : 0, nomem = 0;
    unsigned i;
    void *list = *(void **)PDEQ_SHOWLIST;
    rowmenu_hold_stop(); /* a pending long press names a row of the list that is replaced */
    if (fo.rm.on && fo.rm.open) rowmenu_close(&fo.rm); /* (its row is a record of the list that is replaced) */
    grid_drop(&fo.g);
    fo.cov =
        fo.g.tiles && *(unsigned char *)FOLDER_COVER != 0; /* stock's Folder cover switch, read as each level is read */
    m1_timer_stop(&fo.more_timer);
    free(fo.vis);
    free(fo.mt);
    m1_sel_reset(&fo.sel, 0);
    fo.vis = (int *)0, fo.mt = (int *)0, fo.list = fo.first = (void *)0;
    fo.count = fo.nvis = 0, fo.nfile = 0, fo.first_file = -1, fo.press = fo.down = 0;
    if (list) fo.count = deque_size(list);
    if (fo.count) {
        fo.vis = calloc(fo.count, sizeof(int));
        if (!fo.vis) fo.count = 0, nomem = 1;
    }
    if (fo.count) {
        fo.list = list, fo.first = deque_at(list, 0);
        for (i = 0; i < fo.count; ++i) {
            void *rec = deque_at(list, i);
            if (*cc_str(rec, REC_NAME) == '.') continue; /* a dot name (a hidden folder or file) is not shown */
            fo.vis[fo.nvis++] = (int)i;
            if (I(rec, REC_TYPE) == T_FILE) ++fo.nfile;
        }
        if (!m1_sel_reset(&fo.sel, fo.count))
            free(fo.vis), fo.vis = (int *)0, fo.list = fo.first = (void *)0, fo.count = fo.nvis = fo.nfile = 0,
                          nomem = 1;
    }
    fo_order();
    if (!fo_root()) vs_offer(&fo.vs, fo_offers()); /* (the root has no card) */
    m1_show(fo.view, fo.nvis != 0);
    m1_show(fo.status, fo.nvis == 0);
    if (!fo.nvis) widget_set_tr_text(fo.status, nomem ? "Not enough memory" : "Empty folder");
    fo_pills();
    fo_size();
    widget_set_prop_int(fo.sv, "yoffset", at < 0 ? 0 : at > fo_max_scroll() ? fo_max_scroll() : at);
    az_fit(fo.big, fo_text());
    fo_head();
    fo.title_on = -1;
    fo_title_update();
    grid_sv_redraw(fo.sv);
    if (fo.select && fo_root())
        fo_select(0); /* the root has nothing to select: the mode ends (and the capsule is made again) */
    else
        fo_cap();
    fo_kick();
}

/* Another query replaced the stock list under a page that is on top (a paint found it): the level is read again (the stock folder_reload: the card's directory). A page behind
 * another does it when it comes back. */
static int fo_on_stale(const void *unused) {
    (void)unused;
    fo.stale_timer = 0;
    if (!fo.query[0] && fo.view && fo.g.tiles && !fo_valid() && m1_is_top(fo.win)) {
        folder_reload();
        fo_load(1);
    }
    return RET_OK;
}

/* ---------------------------------------------------------------------------
 * Playing: the stock folder row's handler (@0x533a00: loadSongList of the folder's files, then Now Playing at the row)
 */

/* Record rec (an audio file) of the list and the folder's files as the queue, in Now Playing (patch/songops.c). */
static void fo_play(int rec, int how) {
    if (!fo_valid()) {
        folder_reload();
        fo_load(1);
        return;
    }
    so_play_with(FO_CLASS, fo.list, rec, how, pod_start_player, 0,
                 fo_m3u() ? (so_reorder_fn)0 : fo_reorder); /* the queue plays in the order shown */
}

static int fo_on_play(void *ctx, void *e) {
    (void)ctx;
    (void)e;
    if (fo.view && !fo.query[0] && fo.first_file >= 0 && !fo.select) fo_play(fo.first_file, SO_IN_ORDER);
    return RET_OK;
}

/* Shuffle: a random file of the folder, in the stock Shuffle mode (the queue is the folder's files, so the stock Shuffle shuffles exactly them). */
static void fo_shuffle(void) {
    unsigned k, r;
    if (fo.first_file < 0) return;
    k = pod_rand((unsigned)fo.nfile);
    for (r = 0; r < fo.nvis; ++r)
        if (fo_type(fo.vis[r]) == T_FILE && !k--) break;
    if (r < fo.nvis) fo_play(fo.vis[r], SO_SHUFFLE);
}

static int fo_on_shuffle(void *ctx, void *e) {
    (void)ctx;
    (void)e;
    if (fo.view && !fo.query[0] && !fo.select) fo_shuffle();
    return RET_OK;
}

/* ---------------------------------------------------------------------------
 * Levels: the stock functions on the stock state
 */
/* Into record rec (a folder, a storage, a playlist file): folder_enter says what happened; the stock messages for a card that is not there. -1 for a folder or a storage is
 * toolsLoadDirectory returning 0 (nothing in it to list; folder_enter strips the path again and leaves the layer and the shown list as they were; stock says "File Not Found"):
 * ours says what it is. A playlist file keeps the stock message. 1 when the level was entered. */
static int fo_enter(int rec) {
    int r, type;
    if (!fo_valid()) {
        folder_reload();
        fo_load(1);
        return 0;
    }
    type = fo_type(rec);
    r = folder_enter(rec, fo_off());
    if (r == -2)
        pod_toast(TR("msg_nottf"));
    else if (r == -3)
        pod_toast(TR("msg_nototg"));
    else if (r == -1 && type == T_LIST)
        pod_toast(TR("msg_notfile"));
    else if (r == -1)
        pod_toast(TR("No music in this folder"));
    else if (r == 1)
        fo_load(0);
    /* the failed load emptied the folder deque 0xa08070 (batch_delete_file's class 1 source): read the level again, as the stock page does when the message closes */
    if (r == -1) {
        folder_reload();
        fo_load(1);
    }
    return r == 1;
}

/* ---------------------------------------------------------------------------
 * The select mode
 */
/* The capsule: "..." | Now Playing, the "..." hidden in select mode and at the root (the card would hold nothing there); Now Playing alone is the glass disc, the capsule's right cap otherwise.
 * A playlist file's tracks have Select alone (fo_direct): its button takes the "..." place (btn_select, the
 * left cap at 214), no card.
 * The small title runs to the first piece: the "..." (NAV_VIEW_X), Now Playing's disc, or Select All in select mode. */
static void fo_menu(int on);
static void fo_cap(void) {
    int sel = !fo.select && !fo_root(), np = !fo.select;
    const char *img = sel ? "ah_nav_play" : "ah_nav_np";
    m1_show(fo.btn_more, sel && !fo_direct());
    m1_show(fo.btn_select, sel && fo_direct());
    if (!sel && fo.menu) fo_menu(0);
    grid_title_end(fo.title, fo.select ? SG_SELALL_X : sel ? NAV_VIEW_X : FO_TITLE_END_NP);
    m1_show(fo.np, np);
    if (fo.np) {
        grid_icons(fo.np, img, sel ? "ah_nav_play_down" : "ah_nav_np_down");
    }
}

static void fo_select(int on) {
    if (on == fo.select) return;
    fo.select = on;
    fo.press = fo.down = 0;
    m1_sel_enter(&fo.sel, on, NAV_VIEW_X);
    fo_cap(); /* (the title's end of the page's own states, after the mode's) */
    fo_pills();
    fo.title_on = -1;
    fo_head();
    fo_title_update();
    fo_retext();
    fo_size();
    if (fo_off() > fo_max_scroll()) widget_set_prop_int(fo.sv, "yoffset", fo_max_scroll());
    grid_sv_redraw(fo.sv);
}

static void fo_changed(void) {
    fo_head();
    grid_sv_redraw(fo.sv);
}

static void fo_toggle(int rec) {
    if (m1_sel_toggle(&fo.sel, rec)) fo_changed();
}

/* ---------------------------------------------------------------------------
 * The "..." card (patch/viewsort.c): Select, then Name, Date Modified and Type. A row sets the order in its default direction (Name A-Z, Date Modified Newest First, Type A-Z); a tap on the
 * ticked row reverses it. The order is saved first (FOLDERS_SORT_FILE, one character; a save that fails changes nothing) and the level is read again from the top.
 */
static void fo_menu(int on) {
    char path[PIN_PATH];
    fo.menu = on;
    if (on && !fo.query[0] && fo_valid() && fo_level_path(path, sizeof path) &&
        fo.vs.label
            [VS_ACT2]) { /* Pin Folder / Unpin Folder: words and glyph follow the pins file, set before the card is fitted */
        widget_set_tr_text(fo.vs.label[VS_ACT2], pins_label_folder(path));
        if (fo.vs.glyph[VS_ACT2 - VS_SORTS])
            widget_set_prop_str(fo.vs.glyph[VS_ACT2 - VS_SORTS], "image",
                                pins_has_folder(path) ? "pod_ic_vsunpin" : "pod_ic_vspin");
    }
    vs_menu(&fo.vs, on, fo.eff, fo.eff_rev, 0);
}

static int fo_on_more(void *ctx, void *e) {
    (void)ctx;
    (void)e;
    if (!fo.view || fo.select || fo_root()) return RET_OK;
    if (fo_direct()) {
        if (fo.nvis) fo_select(1); /* Select straight away (an empty level has nothing to select) */
    } else if (fo.vs.card)
        fo_menu(!fo.menu);
    return RET_OK;
}

static int fo_on_scrim(void *ctx, void *e) {
    (void)ctx;
    (void)e;
    fo_menu(0);
    return RET_OK;
}

/* Close open directory handles and release all result paths, including on Back or removal of the window. */
static void fo_search_end(void) {
    while (fsearch.depth) closedir(fsearch.dirs[--fsearch.depth]);
}

static void fo_search_clear(void) {
    unsigned i;
    m1_timer_stop(&fsearch.timer);
    fo_search_end();
    for (i = 0; i < fsearch.n; ++i) free(fsearch.results[i]);
    free(fsearch.results);
    memset(&fsearch, 0, sizeof fsearch);
    fo.query[0] = 0;
}

static int fo_search_dir(const char *path, unsigned type) {
    /* Linux dirent DT_DIR=4, DT_UNKNOWN=0. Never follow symlinks, even on a card with unknown types. */
    unsigned sx[64];
    if (type == 4) return 1;
    if (type != 0) return 0;
    return ft_statx(FO_AT_FDCWD, path, 0x100, 1, sx) == 0 && (sx[0] & 1) &&
           ((sx[7] >> 0) & 0xf000) == 0x4000; /* stx_mode at byte 28; AT_SYMLINK_NOFOLLOW */
}

static void fo_search_layout(const char *status) {
    m1_show(fo.view, fsearch.n != 0);
    m1_show(fo.status, fsearch.n == 0);
    if (!fsearch.n) widget_set_tr_text(fo.status, status);
    fo_size();
    fo_title_update();
    grid_sv_redraw(fo.sv);
}

/* A bounded, incremental DFS of the card. Only the UI thread touches its handles. */
static int fo_search_tick(const void *unused) {
    unsigned i;
    (void)unused;
    if (!fo.win || !fo.query[0] || !so_card()) {
        fsearch.timer = 0;
        fo_search_end();
        if (fo.win && fo.query[0]) {
            for (i = 0; i < fsearch.n; ++i) free(fsearch.results[i]);
            fsearch.n = 0;
            grid_drop(&fo.g);
            fo_search_layout("msg_nottf");
        }
        return RET_OK;
    }
    if (!m1_is_top(fo.win)) return RET_REPEAT;
    for (i = 0; i < FO_SEARCH_BATCH && fsearch.depth; ++i) {
        unsigned d = fsearch.depth - 1, len, base = fsearch.ends[d];
        char *ent = readdir(fsearch.dirs[d]);
        const char *name;
        void *sub;
        fsearch.path[base] = 0;
        if (!ent) {
            closedir(fsearch.dirs[d]);
            --fsearch.depth;
            continue;
        }
        name = ent + 11;
        if (!*name || *name == '.' || !strcmp(name, "lost+found") || !strcmp(name, "System Volume Information") ||
            !strcmp(name, "RECYCLER") || !strcmp(name, "$RECYCLE.BIN") || !strcmp(name, "lockscreenimage"))
            continue;
        len = (unsigned)strlen(name);
        if (base + len + 2 > sizeof fsearch.path) {
            fsearch.partial = 1;
            continue;
        }
        fsearch.path[base] = '/';
        memcpy(fsearch.path + base + 1, name, len + 1);
        if (!strcmp(fsearch.path, "/mnt/mmc/Android/data") || !fo_search_dir(fsearch.path, (unsigned char)ent[10]))
            continue;
        if (search_folder_match(name, fo.query)) {
            char *copy = calloc(base + len + 2, 1);
            if (!copy) {
                fsearch.partial = 1;
                fo_search_end();
                break;
            }
            memcpy(copy, fsearch.path, base + len + 2);
            fsearch.results[fsearch.n++] = copy;
            if (fsearch.n == FO_SEARCH_MAX) {
                fsearch.partial = 1;
                fo_search_end();
                break;
            }
        }
        if (fsearch.depth >= FO_SEARCH_DEPTH) {
            fsearch.partial = 1;
            continue;
        }
        sub = opendir(fsearch.path);
        if (sub) {
            fsearch.dirs[fsearch.depth] = sub;
            fsearch.ends[fsearch.depth++] = base + len + 1;
        }
    }
    fo_search_layout(fsearch.depth ? "Searching…" : "No Results");
    if (fsearch.depth) return RET_REPEAT;
    fsearch.timer = 0;
    if (fsearch.partial) pod_toast(TR("Folder search limited"));
    return RET_OK;
}

static void fo_search_done(const char *text) {
    if (!fo.win || !fo.view || fo_root() || fo_m3u() || fo.select || !text || !*text) return;
    fo_search_clear();
    if (!so_card()) {
        pod_toast(TR("msg_nottf"));
        fo_load(0);
        return;
    }
    fsearch.results = calloc(FO_SEARCH_MAX, sizeof(char *));
    if (!fsearch.results) {
        pod_toast(TR("Not enough memory"));
        fo_load(0);
        return;
    }
    memcpy(fsearch.path, "/mnt/mmc", 9);
    fsearch.dirs[0] = opendir(fsearch.path);
    if (!fsearch.dirs[0]) {
        fo_search_clear();
        pod_toast(TR("msg_nottf"));
        fo_load(0);
        return;
    }
    fsearch.ends[0] = 8;
    fsearch.depth = 1;
    snprintf(fo.query, sizeof fo.query, "%s", text);
    rowmenu_hold_stop();
    m1_timer_stop(&fo.more_timer);
    m1_timer_stop(&fo.stale_timer);
    grid_drop(&fo.g);
    fo.press = fo.down = 0;
    fo_pills();
    vs_offer(&fo.vs, fo_offers());
    widget_set_prop_int(fo.sv, "yoffset", 0);
    az_fit(fo.big, fo_text());
    fo_head();
    fo.title_on = -1;
    fo_search_layout("Searching…");
    fsearch.timer = timer_add(fo_search_tick, (void *)0, FO_SEARCH_MS);
    if (!fsearch.timer) {
        fo_search_clear();
        fo_load(0);
        pod_toast(TR("Not enough memory"));
    }
}

static void fo_search_pick(unsigned r) {
    char path[PIN_PATH];
    if (r >= fsearch.n) return;
    if (!so_card()) {
        pod_toast(TR("msg_nottf"));
        return;
    }
    snprintf(path, sizeof path, "%s", fsearch.results[r]);
    fo_search_clear();
    folder_enter(-1, 0); /* stock's documented reset to root, then walk each real record */
    fo.pin_layer = 0;
    fo_load(0);
    fo_walk(path);
    fo.pin_layer = 0; /* normal Back navigation, not a Home pin */
}

static int fo_on_item(void *ctx, void *e) {
    int k = (int)(long)ctx, rev;
    char text[3];
    (void)e;
    fo_menu(0);
    if (!fo.view || fo_root()) return RET_OK;
    if (k == VS_SEARCH && !fo_m3u() && !fo.select && (fo_offers() & VS_WITH_SEARCH)) {
        keyboard_open(TR("Search Folders"), TR("Search Folders"), fo.query, fo_search_done, (kb_cancel_fn)0, 0);
        return RET_OK;
    }
    if (fo.query[0]) return RET_OK;
    if (k ==
        VS_ACT2) { /* Pin Folder / Unpin Folder: the folder this level lists (silent, as the other pin rows; a full list toasts) */
        char path[PIN_PATH];
        if (fo_level_path(path, sizeof path)) fo_pin_toggle(path);
        return RET_OK;
    }
    if (k == VS_SELECT) { /* the old Select button: an empty level has nothing to select */
        if (fo.nvis) fo_select(1);
        return RET_OK;
    }
    if (k < 0 || k > 2 || fo_m3u()) return RET_OK;
    rev = k == fo.eff ? !fo.eff_rev : 0;
    text[0] = (char)((rev ? 'a' : '0') + k), text[1] = '\n', text[2] = 0;
    if (home_write_atomic(FOLDERS_SORT_FILE, text) != 0) return RET_OK;
    fo.sort = k, fo.rev = rev;
    fo_load(0);
    return RET_OK;
}

static int fo_on_selall(void *ctx, void *e) {
    (void)ctx;
    (void)e;
    if (!fo.select || !fo.sel.bits) return RET_OK;
    m1_sel_toggle_all(&fo.sel); /* every folder and audio file shown (fo_can), unless all are marked: then none */
    fo_changed();
    return RET_OK;
}

/* The stock confirm dialog (the folder handler's kind 1: a yes / no question): modal, Yes returns CONFIRM_YES. */
static int fo_ask(const char *text) {
    struct {
        int kind, ms;
        char text[MSGINFO_TEXT], text2[MSGINFO_TEXT];
    } info;
    unsigned i;
    memset(&info, 0, sizeof info);
    info.kind = 1;
    for (i = 0; text[i] && i < sizeof info.text - 1; ++i) info.text[i] = text[i];
    return pod_confirm_dialog(&info) == CONFIRM_YES;
}

/* Whether a marked record is a folder: stock removes it with rm -rf, so the confirm says so. */
static int fo_marked_dir(void) {
    int rec;
    for (rec = 0; rec < (int)fo.count; ++rec)
        if (m1_sel_is(&fo.sel, rec) && fo_type(rec) == T_DIR) return 1;
    return 0;
}

/* Delete: the stock folder handler's sequence (@0x5340d0): nothing marked is a message; the confirm dialog; a playlist file's list cannot be removed from; then
 * batch_delete_file(1, the shown list, the selection, 0, 1) (the files too, as the stock page always does) and the message. The list is read again. */
static int fo_on_delete(void *ctx, void *e) {
    (void)ctx;
    (void)e;
    if (!fo.select) return RET_OK;
    if (!fo.sel.nsel) {
        pod_toast(TR("msg_delfilefailed"));
        return RET_OK;
    }
    if (!fo_ask(TR(fo_marked_dir() ? "Delete folder and everything in it?" : "msg_delfile"))) return RET_OK;
    if (*(char *)FOLDER_M3U) {
        pod_toast(TR("msg_notsupportdel"));
        return RET_OK;
    }
    if (!fo_valid() || !so_selection(fo.count, fo.sel.bits)) {
        fo_select(0);
        folder_reload();
        fo_load(1);
        return RET_OK;
    }
    batch_delete_file(FO_CLASS, fo.list, *(void **)SEL_VEC, 0, 1);
    pod_toast(TR("msg_delfilesuccess"));
    fo_select(0);
    folder_reload();
    fo_load(1);
    return RET_OK;
}

/* Add to playlist: the stock playlist picker over this page (class 1); the title the picker may overwrite and the browsing class it sets are put back when this window
 * comes to the front. */
static int fo_on_add(void *ctx, void *e) {
    int r;
    (void)ctx;
    (void)e;
    if (!fo.select) return RET_OK;
    r = so_add(FO_CLASS, fo.count, fo.sel.bits, fo.sel.nsel, fo_valid(), fo.title_save, &fo.picker);
    if (r < 0) {
        fo_select(0);
        folder_reload();
        fo_load(1);
    }
    return RET_OK;
}

/* ---------------------------------------------------------------------------
 * The long press sheets (docs/modules/folders.md "Long press"): an audio file's row opens the track sheet (patch/rowmenu.c rowmenu_open_src), a folder's the five rows Play, Shuffle | Add to
 * Playlist | Play Next, Play After on the same widgets (rowmenu_open_rows). Play Next and Play After are left out while upnext_add would refuse (folder playback, a stream, Radio). A folder's rows act on its
 * direct audio files only, as stock's Add does.
 */
/* Add to Playlist for one row (a file's or a folder's: stock's Add expands a folder to its direct files): the picker with a selection of that record alone. */
static void fo_add_one(int rec) {
    int r;
    if (!fo.sel.bits || rec < 0 || rec >= (int)fo.count) return;
    fo.sel.bits[rec >> 3] |= (unsigned char)(1 << (rec & 7));
    r = so_add(FO_CLASS, fo.count, fo.sel.bits, 1, fo_valid(), fo.title_save, &fo.picker);
    memset(fo.sel.bits, 0, (fo.count + 7) / 8); /* (the picker and the stock vector have their own copies) */
    if (r < 0) {
        folder_reload();
        fo_load(1);
    }
}

/* The direct audio files of the listing toolsLoadDirectory(url) just left in the tools deque (the names a page shows: no dot names) as a new deque of stSongInfo in the listing order, NULL when there are none, the folder
 * is not there or memory is short. *n is the files' count. The caller puts the stock state back (the listing replaced the tools deque, which holds the level's records for the stock Delete and Add). */
static void *fo_listed_files(const char *url, unsigned *n) {
    void *d = (void *)0, *tmp;
    unsigned i;
    *n = 0;
    if (toolsLoadDirectory(url) > 0 && (tmp = *(void **)PDEQ_TOOLS_TMP)) {
        d = _create_deque("stSongInfo");
        if (d) {
            deque_init(d);
            for (i = 0; i < deque_size(tmp); ++i) {
                void *r = deque_at(tmp, i);
                if (I(r, REC_TYPE) == T_FILE && *cc_str(r, REC_NAME) != '.') _deque_push_back(d, r);
            }
            *n = deque_size(d);
            if (!*n) deque_destroy(d), d = (void *)0;
        }
    }
    return d;
}

/* The direct audio files of folder record rec as a new deque (fo_listed_files), NULL when there are none or no memory. The listing fills the tools deque with the CHILD's records: the current level is read again
 * afterwards (folder_reload and fo_load, as after a failed enter), so the page and the stock state are as they were. */
static void *fo_files(int rec, unsigned *n) {
    char keep[FO_NAME_MAX];
    void *d = (void *)0;
    *n = 0;
    if (!fo_valid() || fo_type(rec) != T_DIR) return d;
    snprintf(keep, sizeof keep, "%s", fo_name(rec));
    d = fo_listed_files(fo_url(rec), n);
    folder_reload();
    fo_load(1);
    if (d && (!fo_valid() || (unsigned)rec >= fo.count || fo_type(rec) != T_DIR || strcmp(fo_name(rec), keep))) {
        deque_destroy(d); /* (the level changed under the listing: nothing is acted on) */
        d = (void *)0, *n = 0;
    }
    return d;
}

/* Play / Shuffle of a folder row: the page goes into the folder (stock's own enter) and plays what Play / Shuffle there play, so the queue is the folder's, in the order shown, with the stock folder
 * state behind it (stock rebuilds a folder queue from that state at its end). A folder with no direct audio file says so and stays. */
static void fo_dir_play(int rec, int how) {
    unsigned n;
    void *files = fo_files(rec, &n);
    if (!files) {
        pod_toast(TR("No music in this folder"));
        return;
    }
    deque_destroy(files);
    if (!fo_enter(rec)) return;
    if (how == SO_SHUFFLE)
        fo_shuffle();
    else if (fo.first_file >= 0)
        fo_play(fo.first_file, SO_IN_ORDER);
}

/* A row of the folder sheet (it has closed): rec is the folder's record. */
static void fo_dir_act(int rec, int act) {
    unsigned n;
    void *files;
    int r;
    if (!fo.view || !fo_valid() || (unsigned)rec >= fo.count || fo_type(rec) != T_DIR) return;
    if (act == RMA_PLAY || act == RMA_SHUFFLE) {
        fo_dir_play(rec, act == RMA_SHUFFLE ? SO_SHUFFLE : SO_IN_ORDER);
    } else if (act == RMA_PIN) {
        if (pins_folder_ok(fo_url(rec))) fo_pin_toggle(fo_url(rec));
    } else if (act == RMA_ADD) {
        fo_add_one(rec);
    } else if (act == RMA_NEXT || act == RMA_AFTER) {
        files = fo_files(rec, &n);
        if (!files) {
            pod_toast(TR("No music in this folder"));
            return;
        }
        r = upnext_add(files, act == RMA_AFTER);
        deque_destroy(files);
        rowmenu_upnext_toast(r, act == RMA_AFTER);
    }
}

/* The rows that have a sheet: an audio file and a folder (not a storage, not a playlist file). */
static int fo_sheet_type(int type) { return type == T_FILE || type == T_DIR; }

/* A press held RM_LONG_MS on a row: its sheet opens while the finger is down; the press is forgotten, so the release does nothing. Not in select mode, at the root, on a playlist file's row. */
static void fo_on_hold(int r) {
    int rec, type;
    fo.down = 0;
    grid_set_press(&fo.press, 0, fo.sv);
    if (!fo.view || fo.query[0] || fo.select || fo_root() || (unsigned)r >= fo.nvis) return;
    if (!fo_valid()) {
        folder_reload();
        fo_load(1);
        return;
    }
    rec = fo.vis[r], type = fo_type(rec);
    if (!fo_sheet_type(type)) return;
    fo.rm.no_next = upnext_refusal() != 0;
    if (type == T_FILE) {
        rowmenu_open_src(&fo.rm, rec, deque_at(fo.list, (unsigned)rec), fo_add_one, (const lib_src_t *)0);
    } else if (type == T_DIR) {
        const char *url = fo_url(rec);
        int pin = pins_folder_ok(url), has = pin && pins_has_folder(url), n = 0;
        rowmenu_row_t rows
            [8]; /* the album sheet's layout: Play, Shuffle | Pin Folder / Unpin Folder, Add to Playlist | Play Next, Play After */
        rows[n++] = (rowmenu_row_t){"Play", "rm_ic_pplay", RMA_PLAY};
        rows[n++] = (rowmenu_row_t){"Shuffle", "rm_ic_pshuffle", RMA_SHUFFLE};
        rows[n++] = (rowmenu_row_t)RM_GROUP;
        if (pin)
            rows[n++] =
                (rowmenu_row_t){has ? "Unpin Folder" : "Pin Folder", has ? "rm_ic_unpin" : "rm_ic_pin", RMA_PIN};
        rows[n++] = (rowmenu_row_t){"Add to Playlist", "rm_ic_add", RMA_ADD};
        if (!fo.rm.no_next) {
            rows[n++] = (rowmenu_row_t)RM_GROUP;
            rows[n++] = (rowmenu_row_t){"Play Next", "rm_ic_next", RMA_NEXT};
            rows[n++] = (rowmenu_row_t){"Play After", "rm_ic_after", RMA_AFTER};
        }
        rowmenu_open_rows(&fo.rm, rec, rows, n, fo_dir_act);
    }
}

/* ---------------------------------------------------------------------------
 * Touch on the rows (the Songs page's: DOWN remembers, ABORT forgets, UP within the drag threshold on the same row acts)
 */
static int fo_item_of(void *e) {
    int pt[2];
    grid_ev_local(fo.view, e, pt);
    return fo_at(pt[1]);
}

static int fo_on_down(void *ctx, void *e) {
    int a;
    (void)ctx;
    fo.down = 0;
    if (!e || !fo.view || !fo_visible() || (!fo.query[0] && !fo_valid())) return RET_OK;
    a = fo_item_of(e);
    fo.down = a + 1, m1_tap_at(&fo.tap, e);
    if (!fo.select) grid_set_press(&fo.press, a + 1, fo.sv);
    if (a >= 0 && !fo.query[0] && !fo.select && !fo_root() && rowmenu_on(&fo.rm) && fo_sheet_type(fo_type(fo.vis[a])))
        rowmenu_hold_start(a, fo_on_hold);
    return RET_OK;
}

static int fo_on_move(void *ctx, void *e) {
    (void)ctx;
    if (fo.down && e) rowmenu_hold_move(&fo.tap, e); /* a drift of SC_DRAG_PX or more is a drag, not a long press */
    return RET_OK;
}

/* A tap: in select mode a folder or an audio file toggles its mark (nothing else is marked); else a file plays and anything else is gone into. A folder's file plays the
 * folder in order from it, as an album page's track tap (Shuffle and Repeat one become List play); a playlist file's track keeps the mode, as a playlist's row. */
static void fo_tap(int r) {
    int rec;
    if (fo.query[0]) {
        fo_search_pick((unsigned)r);
        return;
    }
    rec = fo.vis[r];
    if (fo.select)
        fo_toggle(rec);
    else if (fo_type(rec) == T_FILE)
        fo_play(rec, fo_m3u() ? SO_KEEP : SO_ROW_ORDER);
    else
        fo_enter(rec);
}

static int fo_on_up(void *ctx, void *e) {
    int a = fo.down - 1;
    (void)ctx;
    rowmenu_hold_stop();
    grid_press_end(&fo.down, &fo.press, fo.sv);
    if (a < 0 || !e || !fo.view) return RET_OK;
    if (m1_tap_near(&fo.tap, e) && fo_item_of(e) == a && (unsigned)a < fo_visible()) fo_tap(a);
    return RET_OK;
}

static int fo_on_abort(void *ctx, void *e) {
    (void)ctx;
    (void)e;
    rowmenu_hold_stop();
    grid_press_end(&fo.down, &fo.press, fo.sv);
    return RET_OK;
}

/* ---------------------------------------------------------------------------
 * The window
 */
/* Back: select mode ends; else one level up through the stock stack (the offset the level was left at comes back); at the root the stock state is cleared (folder_back
 * returns 0) and the window closes. */
static int fo_on_back(void *ctx, void *e) {
    int y = 0, r;
    (void)ctx;
    (void)e;
    if (fo.select) {
        fo_select(0);
        return RET_OK;
    }
    if (fo.query[0]) {
        fo_search_clear();
        if (!fo_valid()) folder_reload();
        fo_load(0);
        return RET_OK;
    }
    if (fo.pin_layer &&
        *(int *)FOLDER_LAYER ==
            fo.pin_layer) { /* the level a Home pin opened: Back leaves to Home, the stock state cleared as at the root (folder_back to 0) */
        for (r = 0; r < FO_DEPTH_MAX && folder_back(&y); ++r) {
        }
        fo.nvis = 0;
        navigator_back();
        return RET_OK;
    }
    r = folder_back(&y);
    if (!r) {
        fo.nvis = 0; /* nothing of the cleared list is read while the window closes */
        navigator_back();
        return RET_OK;
    }
    fo_load(0);
    widget_set_prop_int(fo.sv, "yoffset", y < 0 ? 0 : y > fo_max_scroll() ? fo_max_scroll() : y);
    fo_title_update();
    return RET_OK;
}

static int fo_on_fg(void *ctx, void *e) {
    (void)ctx;
    (void)e;
    fs_dirty(); /* (stock's Now Playing star may have changed the favourites while this page was away) */
    if (!fo.view || !fo.g.tiles || fo.query[0]) return RET_OK;
    if (fo.picker) { /* back from the stock playlist picker: its title and class put back, the add done, select mode over */
        fo.picker = 0;
        *(int *)G_CLASS_TYPE = FO_CLASS;
        memcpy((void *)NAV_TITLE, fo.title_save, sizeof fo.title_save);
        fo_select(0);
        folder_reload();
        fo_load(1);
    } else if (
        !fo_valid() ||
        fo.cov !=
            (*(unsigned char *)FOLDER_COVER !=
             0)) { /* (a dialog or Now Playing closing leaves the list as it was: the marks stay; the switch changed: the rows are made again) */
        folder_reload();
        fo_load(1);
    }
    return RET_OK;
}

static int fo_on_bg(void *ctx, void *e) {
    if (fo.rm.on && fo.rm.open) rowmenu_close(&fo.rm);
    return fo_on_abort(ctx, e);
}

static int fo_on_destroy(void *ctx, void *e) {
    int i;
    (void)ctx;
    (void)e;
    fo_search_clear();
    m1_timer_stop(&fo.stale_timer);
    m1_timer_stop(&fo.more_timer);
    cc_cmap_free(fo.cmap);
    rowmenu_free(&fo.rm);
    grid_free(&fo.g);
    m1_sel_free(&fo.sel);
    if (fo.chev) bitmap_destroy(fo.chev);
    for (i = 0; i < FO_ICONS; ++i)
        if (fo.ic[i]) bitmap_destroy(fo.ic[i]);
    free(fo.vis);
    free(fo.mt);
    memset(&fo, 0, sizeof fo);
    return RET_OK;
}

/* A stock 40 x 40 glyph as a bitmap (the Albums page's cover decode, size 40: the image as it is), NULL when it cannot be made. win: any widget of the page. */
static void *fo_bitmap(void *win, const char *name) {
    unsigned *px;
    void *b = bitmap_create_ex(FO_ICON, FO_ICON, FO_ICON * 4, BITMAP_RGBA8888);
    int ok;
    if (!b) return b;
    px = (unsigned *)bitmap_lock_buffer_for_write(b);
    if (!px || bitmap_get_line_length(b) != FO_ICON * 4) {
        if (px) bitmap_unlock_buffer(b);
        bitmap_destroy(b);
        return (void *)0;
    }
    ok = cc_decode(win, name, 1, FO_ICON, 1, px);
    bitmap_unlock_buffer(b);
    if (!ok) {
        bitmap_destroy(b);
        return (void *)0;
    }
    return b;
}

/* The Folders page. 0 once it is up, -1 if it could not open (a page already open, a window that will not open: the caller leaves it to the stock page), -2 if the
 * asset is not ours (the page is left again). */
static int fo_open_page(void) {
    int i;
    if (fo.win) return -1;
    memset(&fo, 0, sizeof fo);
    fo.first_file = -1;
    fo.win = window_open(FO_ASSET);
    if (!fo.win) return -1;
    widget_on(fo.win, EVT_DESTROY, fo_on_destroy, (void *)0);
    fo.back = m1_bind(fo.win, "btn_return", fo_on_back, (void *)0);
    fo.np = m1_bind(fo.win, "btn_backtoplayer", m1_on_player, (void *)0);
    fo.btn_more = m1_bind(fo.win, "btn_more", fo_on_more, (void *)0);
    fo.btn_select = m1_bind(fo.win, "btn_select", fo_on_more, (void *)0);
    fo.btn_selall = m1_bind(fo.win, "btn_selall", fo_on_selall, (void *)0);
    fo.btn_play = m1_bind(fo.win, "btn_play", fo_on_play, (void *)0);
    fo.btn_shuffle = m1_bind(fo.win, "btn_shuffle", fo_on_shuffle, (void *)0);
    fo.btn_add = m1_bind(fo.win, "sg_add", fo_on_add, (void *)0);
    fo.btn_del = m1_bind(fo.win, "sg_del", fo_on_delete, (void *)0);
    fo.title = widget_lookup(fo.win, "label_title", 1);
    fo.big = widget_lookup(fo.win, "sg_title", 1);
    fo.fade = widget_lookup(fo.win, "img_nb_fade", 1); /* optional */
    fo.view = widget_lookup(fo.win, "view_grid", 1);
    fo.sv = widget_lookup(fo.win, "folders_scrollview", 1);
    fo.status = widget_lookup(fo.win, "label_status", 1);
    fo.st_title = widget_lookup(fo.win, "label_row_title", 1);
    fo.st_sub = widget_lookup(fo.win, "label_row_sub", 1);
    fo.bar = widget_lookup(fo.win, "sg_bar", 1);
    if (!fo.back || !fo.np || !fo.btn_more || !fo.btn_select || !fo.btn_selall || !fo.btn_play || !fo.btn_shuffle ||
        !fo.btn_add || !fo.btn_del || !fo.title || !fo.big || !fo.view || !fo.sv || !fo.status || !fo.st_title ||
        !fo.st_sub || !fo.bar) {
        navigator_back(); /* an asset that is not ours */
        return -2;
    }
    if (vs_bind(&fo.vs, fo.win, fo_on_item, fo_on_scrim, fo_offers())) {
        navigator_back(); /* an asset that is not ours */
        return -2;
    }
    vs_dated(&fo.vs, 1u << 1); /* only Date Modified reads Newest First / Oldest First */
    {
        int c = set_read(FOLDERS_SORT_FILE, '0');
        fo.sort = c >= '0' && c <= '2' ? c - '0' : c >= 'a' && c <= 'c' ? c - 'a' : 0;
        fo.rev = c >= 'a' && c <= 'c';
    }
    m1_centre_pill(fo.btn_play, SG_PILL_W);
    m1_centre_pill(fo.btn_shuffle, SG_PILL_W);
    m1_sel_init(&fo.sel, fo.win, fo.back, fo.title, fo.btn_selall, fo.bar, fo.btn_add, fo.btn_del, fo_can,
                (void *)0); /* the marks: all or none */
    rowmenu_bind(&fo.rm, fo.win); /* the long press sheets (an asset without them: no long press) */
    fo.chev = m1_make_chevron();
    for (i = 0; i < FO_ICONS; ++i) fo.ic[i] = fo_bitmap(fo.win, FO_ICON_NAME[i]);
    fo.noscroll = grid_scroll_bind(fo.sv, fo_on_scroll, fo.title, &fo.title_on);
    fs_dirty(); /* (Now Playing's own star changes the favourites without calling us) */
    widget_on(fo.win, EVT_WINDOW_TO_FG, fo_on_fg, (void *)0);
    widget_on(fo.win, EVT_WINDOW_TO_BG, fo_on_bg, (void *)0);
    widget_on(fo.view, EVT_POINTER_DOWN, fo_on_down, (void *)0);
    widget_on(fo.view, EVT_POINTER_MOVE, fo_on_move, (void *)0);
    widget_on(fo.view, EVT_POINTER_UP, fo_on_up, (void *)0);
    widget_on(fo.view, EVT_POINTER_ABORT, fo_on_abort, (void *)0);
    widget_on(fo.view, EVT_AFTER_PAINT, fo_on_paint, (void *)0);
    if (!grid_init(&fo.g, fo.win, GRID_TILES, FO_COVER, 0)) {
        grid_free(&fo.g);
        m1_show(fo.view, 0);
        m1_show(fo.status, 1);
        widget_set_tr_text(fo.status, "Not enough memory");
        return 0;
    }
    grid_shape(&fo.g, FO_COVER, LIST_R,
               1); /* the covers: LIST_R corners cut in the alpha (used with stock's Folder cover switch on) */
    folder_enter(-1, 0); /* as the stock folder_page_init: the root list of storages, layer 1 */
    *(int *)G_CLASS_TYPE = FO_CLASS; /* as folder_page_init leaves it (@0x5350b4: 1) */
    fo_load(0);
    return 0;
}

/* The M1+ Music menu's Folders row. A window that will not open leaves the stock folder page, through the Home dispatcher. 0 once something is requested. */
int folders_open(int home) {
    int r = fo_open_page();
    if (r == -1 && !fo.win && home >= 0) return pod_home_open(home);
    return r;
}

/* ---------------------------------------------------------------------------
 * Home pins of folders (patch/folders.h, patch/pins.c kind f, docs/modules/pins.md "Folder pins"): the page opened at a path, and the folder's direct audio files without the page.
 */
/* The length of `dir` when it is path or the folder path is in (a prefix that ends at a component), else 0. */
static unsigned fo_under(const char *path, const char *dir) {
    unsigned n = 0;
    while (dir[n] && path[n] == dir[n]) ++n;
    return !dir[n] && n && (!path[n] || path[n] == '/') ? n : 0;
}

/* 1 when the folder is positively not there: no card for a path on it, or open() says ENOENT / ENOTDIR (any other failure, EIO or a busy card, lets the walk find out). */
static int fo_gone(const char *path) {
    int fd, e;
    if (fo_under(path, "/mnt/mmc") && !so_card()) return 1;
    fd = open(path, O_RDONLY, 0);
    if (fd >= 0) {
        close(fd);
        return 0;
    }
    e = *__errno_location();
    return e == 2 || e == 20; /* ENOENT, ENOTDIR */
}

/* The record of the level (any, dot names too) that is a folder called name (len bytes, compared in place: any length a pinned path holds); -1 when there is none. */
static int fo_find_dir(const char *name, unsigned len) {
    unsigned i, k;
    if (!fo_valid()) return -1;
    for (i = 0; i < fo.count; ++i) {
        const char *s = fo_name((int)i);
        if (fo_type((int)i) != T_DIR) continue;
        for (k = 0; k < len && s[k] == name[k]; ++k) {
        }
        if (k == len && !s[len]) return (int)i;
    }
    return -1;
}

/* Walks the stock state from the root to path: the storage whose url is the longest prefix of it, then each component as the folder record of that name in the level's list, each by the stock enter (fo_enter).
 * Reaching the end sets pin_layer. A storage or a folder that cannot be entered has said why (fo_enter's toast); a component the level lacks says "Not found". The page stays on the deepest level reached. */
static void fo_walk(const char *path) {
    unsigned i, best = 0;
    int rec = -1;
    const char *p;
    if (!fo_valid() || !fo_root()) return;
    for (i = 0; i < fo.count; ++i) {
        unsigned n;
        if (fo_type((int)i) != T_SD && fo_type((int)i) != T_OTG) continue;
        n = fo_under(path, fo_url((int)i));
        if (n > best) rec = (int)i, best = n;
    }
    if (rec < 0) {
        pod_toast(TR("Not found"));
        return;
    }
    p = path + best;
    if (!fo_enter(rec)) return;
    while (*p == '/') {
        unsigned len = 0;
        ++p;
        while (p[len] && p[len] != '/') ++len;
        rec = fo_find_dir(p, len);
        if (rec < 0) {
            pod_toast(TR("Not found"));
            return;
        }
        if (!fo_enter(rec)) return;
        p += len;
    }
    fo.pin_layer = *(int *)FOLDER_LAYER;
}

int folders_open_pin(const char *path) {
    if (fo_gone(path) || fo_open_page() < 0) return -1;
    fo_walk(path);
    return 0;
}

void *folders_pin_files(const char *path, unsigned *n) {
    void *d = fo_listed_files(path, n);
    if (fo.win && fo.view &&
        fo.g.tiles) { /* the page is open (behind another window): the listing replaced the tools deque the stock Delete and Add read, so the level is read again, as fo_files does */
        folder_reload();
        fo_load(1);
    } /* closed: the stock folder state is cleared (layer 0) and the tools deque is scratch every query refills; the listing touched nothing else, so there is nothing to restore */
    return d;
}

int folders_play_pin(const char *path, int shuffle) {
    if (folders_open_pin(path) < 0) return -1;
    if (!fo.pin_layer) return 0; /* the walk stopped short and said why */
    if (fo.first_file < 0)
        pod_toast(TR("No music in this folder"));
    else if (shuffle)
        fo_shuffle();
    else
        fo_play(fo.first_file, SO_IN_ORDER);
    return 0;
}
