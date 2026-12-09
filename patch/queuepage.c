/* M1+ Music Queue page: the play queue, our own page in place of the stock queue drawer (docs/modules/queue.md has the design and the geometry).
 *
 * Copyright (c) 2026 Xin. MIT licence (see LICENSE).
 *
 * One page, ui/m1plus_queue.bin (tools/pod_ui.py build_queue_page): the stock list (list_view > scroll_view) holding ONE content view, view_queue, that is the window's whole
 * 450 px with the glass Back floating over it. The content view holds the header's widgets (the playing track's title and artist, the icon-only Shuffle and Repeat buttons,
 * the "Queue" line with its Clear button, the "No upcoming songs" line) and paints the rest itself in its EVT_AFTER_PAINT: the playing track's rounded cover and the rows (cover, title, artist, press fill,
 * hairline).
 *
 *   entry     queue_open(), called by Now Playing's queue button (a click handler bound after the stock init, patch/nowplaying.c: RET_STOP when this page opened, else the stock drawer
 *             opens as before). An empty queue, a stream (mclGetPlayType 2, 3, 0xf0, 0xf1: the stock drawer's own offline test) and a window that will not open leave
 *             the stock drawer.
 *   queue     the stock play queue, the deque at PLAY_QUEUE (stSongInfo rows start_player copied) and the play position mclGetPlayPos, exactly what the stock drawer reads
 *             (@0x47af00, row bind @0x47a7ac). Rows are read from it while painting; the page notices a queue that was replaced (another pointer, size or first record).
 *   rows      Up Next: the tracks after the play position, in queue order (the real order, shuffled or not: Shuffle reorders the queue itself, patch/shuffle.c); the playing track is only in the header.
 *   folder    folder playback of a local file (play type 1, the playing track neither a podcast episode nor an audiobook part): the tracks before the play position are rows above the header, under the
 *             folder's name (QP_HIST_TOP, QP_HIST_HEAD; qp.h px, the header's widgets moved down by it), the page opens scrolled to the header so they are out of view, and the "Queue" line shows the position
 *             ("5 of 17") in Clear's slot. A tap on an earlier row plays it as an Up Next row does (start_playqueue with its queue index).
 *   history   every other local music queue (not folder playback, a stream, a podcast episode, an audiobook part or a server track) has History in the same block: the songs played before, newest next to the
 *             header (qhist_load: patch/qhist.c, docs/modules/qhist.md), under a "History" heading with "Clear" at its right (drawn, hit-tested here: qhist_clear, no confirmation); the playing song is left out. A tap
 *             on one: in the queue it plays from there (start_playqueue), else the library's row is put after the playing song (Play Next, upnext_add) and played. No History, no block.
 *   play      a row tap: start_playqueue(queue index) (the stock drawer's row handler, @0x47a6d8), then force_refreshflag; the page stays, Now Playing below follows.
 *   modes     Shuffle (the payload's flag, pod_set_shuffle) and Repeat (stock's mode 0, 3, 1: pod_set_repeat) are independent: Shuffle toggles the flag; Repeat cycles off, all, one whatever the flag is.
 *   edit      each Up Next row ends with the row lists' grey "..." (patch/rowmenu.c, docs/modules/queue.md "Row edit") while Clear is offered and the play type is not folder playback; a tap on it
 *             opens the three-row sheet (Play Next, Play After, Remove from Queue) that calls pod_queue_move / pod_queue_remove, then the page reads the queue again.
 *   clear     the Clear button (btn_qclear, right of the "Queue" line, shown while songs follow): pod_clear_upnext removes the tracks after the play position, the page reads the queue again.
 *   covers    the Cover Flow cache file of the row's artist and album, else the file of the library album of that name (cc_cmap_*: a collab), one per tick on the page's timer, none while the list
 *             moves (the Songs page's loader); else the placeholder. The first miss builds the cover map (ONE getAllAlbum query, no file opened); an album's file is looked
 *             at once, when first asked for, and the answer kept (2 bits an album, 8 bytes an album kept, at most 4096 albums).
 *             A podcast episode is never looked up as an album: its show folder's picture (pc_show_cover, the Podcasts page's choice), else the placeholder.
 *             An audiobook part (a path under Audiobooks/) is never looked up as an album: its book's cover, the Audiobooks page's (bk_art_cover: the book's cover.* / folder.* file, else its art
 *             cache file when the page has made it, never started from here), read once per book while the page is open, else the placeholder.
 *             A server track (its REC_ID is in the queue map) is never looked up as an album either: its cover is the source's file, the one Now Playing draws (sba_rec_cover; asked for when it
 *             is not cached, the tile waits and the page's tick looks again), else the placeholder. A server queue is this page's: its play type is a list's, not a stream's (qp_stream).
 * No hook of its own; everything runs from the page's widgets and timers.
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
#include "podcasts.h"
#include "books.h"
#include "sbapi.h"
#include "entries.h"
#include "rowmenu.h"
#include "favset.h"
#include "songops.h"
#include "upnext.h"
#include "qhist.h"
#include "nextalbum.h"
#include "palette.h"

#define ROW LIST_ROW_H
#define QP_AHEAD 2 /* rows kept beyond the view in the scroll direction */
#define QP_MORE_MS 16

static struct {
    void *win, *view, *sv, *status;
    void *back, *btn_shuffle, *btn_repeat, *btn_clear;
    void *st_title, *st_sub; /* hidden labels whose styles are the rows' title and artist */
    void *htitle, *hartist, *empty,
        *head; /* the header's labels, and the line shown when nothing follows; the "Queue" line */
    void *list; /* the stock play queue the page is of (*PLAY_QUEUE when valid) */
    void *first; /* its first record: with the size, tells a queue that was replaced */
    unsigned count; /* the queue's size */
    int base; /* the queue index of the first row (the play position + 1) */
    unsigned n; /* the rows */
    int row; /* the playing row, -1 for none */
    int fold; /* folder playback of a local file: the earlier tracks sit above the header and the "Queue" line shows the position */
    int hist; /* the earlier tracks' rows above the header (the play position when fold, else 0) */
    int h; /* the block's height above the header (0 without it): every y of the page is this far down */
    int hok; /* the playing track is one History is kept for (a local music queue) */
    int hs; /* History is the block's source (qp.hist rows of qp.he, newest first) */
    qh_entry *he; /* the loaded History without the playing song (one heap block, freed by qhist_free) */
    int hdown; /* a press began on History's Clear (its text shows its pressed colour) */
    int posw; /* the position text's width (px) */
    unsigned hd[GRID_TEXT], pos[GRID_TEXT]; /* the folder's name and "5 of 17", wide, cut to their room (qp_texts) */
    int mode, accent; /* what the pills show: repeat mode, Shuffle flag and active accent */
    unsigned hkey; /* the cover key of the header's track */
    int press; /* the row under the finger, + 1 */
    int down; /* the row a press began on, + 1 */
    m1_tap_t tap; /* and where */
    int dir, seen; /* the scroll direction (+1 down), and the offset it was last read at */
    int noscroll; /* the scroll events could not be registered: the loader runs from its own timer only */
    int clear_on; /* the Clear button is shown */
    int edit_on; /* the rows show their "..." (Clear's condition and not folder playback); the texts end before it */
    int down_more; /* the press began in a row's "..." zone */
    unsigned
        mid; /* the identity of the row the sheet is open for: its path string (rows move with their strings, patch/shuffle.c queue_edit) */
    rowmenu_t rm; /* the "..." sheet (patch/rowmenu.c, three rows) */
    int fg; /* 1 from the page's start and EVT_WINDOW_TO_FG, 0 after EVT_WINDOW_TO_BG */
    unsigned more_timer, stale_timer, tick_timer;
    unsigned tick_ms;
    cc_cmap_t
        *map; /* the library's album name -> cover key map (qp_key), built by the first miss; freed with the page */
    int map_tried; /* the map was asked for (built or not): never built twice in the page's life */
    int hpend; /* the header's server cover is on its way: the tick looks again */
    unsigned pshow; /* the show (pc_show_of) whose picture purl is, 0 for none looked at yet */
    int purl_ok; /* purl holds that show's picture */
    char purl[408]; /* "file://" and the picture's path */
    unsigned pbook; /* the book (bk_book_of) whose cover burl is, 0 for none looked at yet */
    int burl_ok; /* burl holds that book's cover */
    char burl[BK_FILE * 2 + 60]; /* "file://" and the cover's path (folder and file name BK_FILE each) */
    grid_t hg; /* the header's cover: one tile, QP_COVER px with QP_COVER_R px corners cut in the alpha */
    grid_t g; /* the rows' covers and texts: the ring */
} qp __attribute__((section(".scratch")));

static int qp_on_stale(const void *unused);
static int qp_on_load(const void *unused);
static int qp_stream(void);

static int qp_off(void) { return grid_sv_off(qp.sv); }

/* The index is of the stock queue `list` as long as that queue is still the player's, as big, and starts with the same record. */
static int qp_valid(void) {
    void *cur = *(void **)PLAY_QUEUE;
    return grid_list_same(cur, qp.list, qp.count, qp.first);
}

/* The play position in the queue the page is of, -1 for none. */
static int qp_playing_row(void) {
    int pos = mclGetPlayPos();
    return pos >= 0 && (unsigned)pos < qp.count ? pos : -1;
}

/* ---------------------------------------------------------------------------
 * Geometry: the header is QP_TOP high, then one ROW per queued track and QP_BOTTOM of air. In folder playback the earlier tracks are above the header: qp.h px of air, the folder's name
 * and one row each (QP_HIST_TOP, QP_HIST_HEAD); every y below is qp.h further down, and the page is opened scrolled to qp.h. A row is numbered a: 0.. the Up Next rows, -hist .. -1 the earlier
 * ones (qp_idx gives its queue index); a row id kept in qp.press / qp.down is qp_enc(a), 0 for none.
 */
#define QP_NONE (-0x7fffffff) /* no row under a point */
static int qp_hist_y(void) { return QP_HIST_TOP + QP_HIST_HEAD; } /* the first earlier row */
static int qp_row_y(int a) { return a < 0 ? qp_hist_y() + (a + qp.hist) * ROW : qp.h + QP_TOP + a * ROW; }
static int qp_content(void) { return qp.h + QP_TOP + (int)qp.n * ROW + QP_BOTTOM; }
static int qp_idx(int a) { return a < 0 ? qp.row + a : qp.base + a; } /* the queue index of row a */
static int qp_enc(int a) { return a == QP_NONE ? 0 : a + qp.hist + 1; }
static int qp_dec(int id) { return id ? id - 1 - qp.hist : QP_NONE; }

/* The page's height: the header and the rows (the header alone is the window), and with the earlier tracks at least the block and a window, so the page opens at the header. */
static int qp_total(void) {
    int h = qp.n ? qp_content() : qp.h + QP_WIN_H;
    return qp.h && h < qp.h + QP_WIN_H ? qp.h + QP_WIN_H : h;
}

static int qp_max_scroll(void) {
    int m = qp_total() - QP_WIN_H;
    return m > 0 ? m : 0;
}

/* The text end of a row: before the "..." zone while the rows show it, else the old end. The hairline keeps its length either way. */
static int qp_room(void) { return (qp.edit_on ? rowmenu_text_end(RM_MORE_RIGHT, 0) : QP_TEXT_END) - LIST_TEXT_X; }

/* The row under content point y, QP_NONE for the header, the block's air and name, and the air below the last row. */
static int qp_at(int y) {
    int i;
    if (y >= qp.h + QP_TOP) {
        i = (y - qp.h - QP_TOP) / ROW;
        return i >= (int)qp.n ? QP_NONE : i;
    }
    return qp.hist && y >= qp_hist_y() && y < qp.h ? (y - qp_hist_y()) / ROW - qp.hist : QP_NONE;
}

/* The rows [*r0, *r1] that touch the view (r1 < r0 for none). */
static void qp_span(int *r0, int *r1) {
    int s = qp_off(), e = s + QP_WIN_H - 1, n = (int)qp.n, top = qp.h + QP_TOP;
    *r0 = s >= qp.h          ? (s <= top ? 0 : (s - top) / ROW)
          : s <= qp_hist_y() ? -qp.hist
                             : (s - qp_hist_y()) / ROW - qp.hist;
    *r1 = e < qp_hist_y() ? -qp.hist - 1
          : e < qp.h      ? (e - qp_hist_y()) / ROW - qp.hist
          : e < top       ? -1
                          : (e - top) / ROW;
    if (*r1 > n - 1) *r1 = n - 1;
}

/* The rows the tiles are kept for: those in view and QP_AHEAD beyond them in the scroll direction. */
static void qp_window(int *lo, int *hi) {
    int r0, r1;
    qp_span(&r0, &r1);
    if (qp.dir < 0)
        r0 -= QP_AHEAD;
    else
        r1 += QP_AHEAD;
    if (r0 < -qp.hist) r0 = -qp.hist;
    if (r1 > (int)qp.n - 1) r1 = (int)qp.n - 1;
    *lo = r0, *hi = r1;
}

/* The text of a track as the stock drawer shows it (@0x47a83c): the file name for a CUE track, else the title, else the file name. */
static const char *qp_text(void *rec) {
    const char *t;
    if (I(rec, REC_CUE_START) > 0 || I(rec, REC_CUE_END) > 0) return cc_str(rec, REC_NAME);
    t = cc_str(rec, REC_TITLE);
    return *t ? t : cc_str(rec, REC_NAME);
}

/* Opt-in log (the file /mnt/mmc/m1plus-log turns it on, as the Home log): what building the cover map cost, once per build, to measure it on the device. The time is the query
 * and the build only (the stock records read, hashed, sorted and cleared; no cover file is opened); the existence checks of the covers come later, one per album when it is first asked for. */
static void qp_log(const cc_cmap_stat_t *st, unsigned ms) {
    char line[120];
    int fd, n;
    if (access(LOG_ENABLE, F_OK)) return;
    fd = open(LOG_FILE, O_WRONLY | O_APPEND | O_CREAT, 0644);
    if (fd < 0) return;
    n = snprintf(line, sizeof line, "queue: cover map %u ms, %u albums, %u kept, %u ambiguous, %u queued\n", ms,
                 st->rows, st->kept, st->ambiguous, qp.count);
    if (n > 0 && n < (int)sizeof line) write(fd, line, (unsigned)n);
    close(fd);
}

/* The cover key of a queued track: its own file (cc_album_key, the artist and album of the record), else the file of the library album of that name (a collab "A; B" or a
 * feature has no file under its own artist: the cache is keyed by the album's row, which stock lists under one track's artist). The albums come from the cover map
 * (cc_cmap_build, ONE getAllAlbum query that leaves *pdeq_showlist alone: cc_albums would replace it, and the page under Now Playing draws from it), started by the page's FIRST
 * miss and kept until it closes. The one query of the page's life: map_tried is set before it runs, so a query that fails, an empty library, no memory and a full map are
 * never retried; later misses use the map as it is (none: the own key, the placeholder). A queue with a cover for every track pays nothing, a shuffled library of thousands pays
 * one pause (the query and the map, no file opened) however many rows miss, and scrolling back asks nothing. Whether the album's file exists is looked at by cc_cmap_key the first
 * time the album is asked for and remembered (an album with no picture answers the placeholder without another look); a tile shown again after it was evicted still opens and
 * decodes its image in grid_art, only that existence check is not repeated. Called by the loader and the header, never by paint. */
static unsigned qp_key_of(unsigned own, const char *name) {
    unsigned key, t0;
    char url[80];
    if (cc_url(url, own)) return own;
    if (!qp.map_tried) {
        cc_cmap_stat_t st;
        qp.map_tried = 1;
        t0 = (unsigned)time_now_ms();
        qp.map = cc_cmap_build(&st);
        qp_log(&st, (unsigned)time_now_ms() - t0);
    }
    key = cc_cmap_key(qp.map, name);
    return key ? key : own;
}

static unsigned qp_key(void *rec) {
    unsigned own = cc_album_key(rec);
    char album[256];
    const char *name = cc_str(rec, REC_ALBUM);
    if (!*name) { /* a folder queue's record has no tags until it plays: the library's track at its path (the Folders page's lookup) names the album. Only there: a list queue's records are the library's own, and one with no album has none */
        char url[80];
        if (cc_url(url, own) || !qp.fold || !fo_album_of(cc_str(rec, REC_PATH), 0, album, sizeof album)) return own;
        name = album;
    }
    return qp_key_of(own, name);
}

/* The cover key of a History entry: the key it was written with, else the file of the library album of its album name (a collab "A; B" has no file under its own artist). */
static unsigned qp_hkey(const qh_entry *e) { return *e->album ? qp_key_of(e->ckey, e->album) : e->ckey; }

/* An episode's cover: its show folder's picture (pc_show_cover, the Podcasts page's), the folder read once per show while the page is open (a queue of one show reads it once).
 * NULL for a track that is not an episode, or a show with no picture (the placeholder). */
static const char *qp_ep_url(void *rec) {
    const char *path = cc_str(rec, REC_PATH);
    unsigned show = pc_show_of(path);
    if (!show) return (const char *)0;
    if (show != qp.pshow) qp.pshow = show, qp.purl_ok = pc_show_cover(path, qp.purl, sizeof qp.purl) != (const char *)0;
    return qp.purl_ok ? qp.purl : (const char *)0;
}

/* An audiobook part's cover: its book's, the one the Audiobooks page shows (bk_art_cover: the book's cover.* / folder.* file, else its art cache file), read once per book while the page
 * is open. Never the cover worker's job from here: no file yet is the placeholder. NULL for a track that is not in an audiobook, or a book with no cover (the placeholder). */
static const char *qp_book_url(void *rec) {
    const char *path = cc_str(rec, REC_PATH);
    unsigned book = bk_book_of(path);
    if (!book) return (const char *)0;
    if (book != qp.pbook) qp.pbook = book, qp.burl_ok = bk_art_cover(path, qp.burl, sizeof qp.burl) != (const char *)0;
    return qp.burl_ok ? qp.burl : (const char *)0;
}

/* A server track's record (streamed or downloaded)? Its cover is the source's file by the record's REC_ID, never a key of the library. */
static int qp_srv(void *rec) { return rec && sba_rec_track(I(rec, REC_ID))[0] != 0; }

/* A server track's cover for a tile: its file when it is there (the tile decodes it), the placeholder when the server has none, and a wait (1) when it was asked for and is on its way. */
static int qp_srv_art(grid_t *g, grid_tile_t *t, void *rec) {
    char url[120];
    int r;
    memcpy(url, "file://", 8);
    r = sba_rec_cover(rec, url + 7, sizeof url - 7);
    if (r == 0) return 1;
    grid_art_url(g, t, r == 1 ? url : (const char *)0);
    return 0;
}

/* History's entry of the earlier row a (-1 next to the header: the newest). */
static const qh_entry *qp_hent(int a) { return &qp.he[-a - 1]; }

/* An entry's title, else its file name. */
static const char *qp_htext(const qh_entry *e) {
    const char *name = strrchr(e->path, '/');
    return *e->title ? e->title : name ? name + 1 : e->path;
}

/* The tile of row a (cover key and the two texts), made from the stock record (the caller has checked qp_valid) or, above the header in History, from its entry. */
static grid_tile_t *qp_tile(int a) {
    int lo, hi, fresh;
    grid_tile_t *t;
    qp_window(&lo, &hi);
    t = grid_tile(&qp.g, a + qp.hist, lo + qp.hist, hi + qp.hist,
                  &fresh); /* (the ring is keyed from 0: the first earlier row) */
    if (fresh) {
        if (qp.hs && a < 0) {
            const qh_entry *e = qp_hent(a);
            grid_set(t, qp_htext(e), e->artist, e->ckey);
        } else {
            void *rec = deque_at(qp.list, (unsigned)qp_idx(a));
            grid_set(t, qp_text(rec), cc_str(rec, REC_ARTIST), cc_album_key(rec));
        }
    }
    return t;
}

/* ---------------------------------------------------------------------------
 * Paint: the header's cover, and the rows, in one EVT_AFTER_PAINT of the content view. Coordinates are the window's (its top is 0): the scroll_view
 * has moved the canvas up by yoffset, which the paint adds back (CANVAS_OY) for its duration, as the Songs page does.
 */
/* The y of History's Clear: centred on the heading as Clear is on the "Queue" line. */
#define QP_HCLEAR_Y (QP_HIST_TOP + QP_CLEAR_Y - QP_HEAD_Y)

/* The block's heading: the folder's name (folder playback) or "History" over the earlier rows, and the line's right text in Clear's style, right aligned: the position ("5 of 17") in
 * Clear's slot in folder playback, History's own "Clear" on the heading. */
static void qp_paint_folder(void *canvas, int off) {
    int rect[4], n;
    if (qp.hist && QP_HIST_TOP + QP_HEAD_H > off && QP_HIST_TOP < off + QP_WIN_H) {
        for (n = 0; qp.hd[n]; ++n) {
        }
        widget_prepare_text_style(qp.st_title, canvas);
        rect[0] = SG_HDR_X, rect[1] = QP_HIST_TOP - off, rect[2] = 310 - SG_HDR_X, rect[3] = QP_HEAD_H;
        if (n) canvas_draw_text_in_rect(canvas, qp.hd, (unsigned)n, rect);
    }
    for (n = 0; qp.pos[n]; ++n) {
    }
    widget_prepare_text_style(qp.btn_clear, canvas);
    rect[0] = 310 - qp.posw, rect[1] = (qp.hs ? QP_HCLEAR_Y : qp.h + QP_CLEAR_Y) - off, rect[2] = qp.posw,
    rect[3] = QP_CLEAR_H;
    if (n) canvas_draw_text_in_rect(canvas, qp.pos, (unsigned)n, rect);
}

/* The room the star of a favourite takes from row a's title (docs/modules/favset.md): FS_STAR_ROOM for a music track in the favourites set. An episode or a book part is not in the set; a server
 * track's record has no favourite flag here (it would take a network call), so it has no star. */
static int qp_star_w(int a) {
    void *rec = deque_at(qp.list, (unsigned)qp_idx(a));
    return !qp_srv(rec) && fs_has_rec(rec) ? FS_STAR_ROOM : 0;
}

static void qp_paint(void *canvas) {
    int r0, r1, r, pass, off = qp_off(), room = qp_room(), hair = QP_TEXT_END - LIST_TEXT_X;
    grid_tile_t *h = qp.hg.tiles ? grid_find(&qp.hg, 0) : (grid_tile_t *)0;
    if (h) grid_blit(canvas, &qp.hg, h, QP_COVER_X, qp.h + QP_COVER_Y - off, QP_WIN_H);
    qp_span(&r0, &r1);
    for (r = r0; r <= r1; ++r) {
        grid_tile_t *t = qp_tile(r);
        int y = qp_row_y(r) - off;
        if (qp.press == qp_enc(r)) az_fill_h(canvas, 0, y, y + ROW - 1, QP_ROW_W, LIST_PRESS, QP_WIN_H);
        grid_blit(canvas, &qp.g, t, LIST_ART_X, y + LIST_ART_Y, QP_WIN_H);
        az_fill_h(canvas, LIST_TEXT_X, y + ROW - 1, y + ROW, hair, LIST_HAIR, QP_WIN_H);
        if (r >= 0 && qp.edit_on)
            rowmenu_paint(canvas, &qp.rm, RM_MORE_RIGHT, 0, y, ROW, QP_WIN_H); /* (no "..." on the block's rows) */
    }
    for (
        pass = 0; pass < 2;
        ++pass) { /* titles, then artists: one text style at a time; the scroll_view's clip cuts a text at the window's edges, as a cover */
        widget_prepare_text_style(pass ? qp.st_sub : qp.st_title, canvas);
        for (r = r0; r <= r1; ++r) {
            grid_tile_t *t = qp_tile(r);
            int y = qp_row_y(r) - off, fw = pass || (qp.hs && r < 0) ? 0 : qp_star_w(r); /* (History's rows: no star) */
            if (!pass && t->favw != fw) { /* the star's room changed: the title is cut again from the record */
                void *rec = deque_at(qp.list, (unsigned)qp_idx(r));
                t->favw = fw;
                grid_set(t, qp_text(rec), cc_str(rec, REC_ARTIST), cc_album_key(rec)), t->fit = 0;
            }
            grid_text(canvas, t, pass, LIST_TEXT_X, y + (pass ? LIST_SUB_Y : LIST_TITLE_Y), (r < 0 ? hair : room) - fw,
                      pass ? LIST_SUB_H : LIST_TITLE_H, 0);
            if (fw) fs_star_after(canvas, qp.win, t, LIST_TEXT_X, y + LIST_TITLE_Y, LIST_TITLE_H, QP_WIN_H);
        }
    }
    if (qp.fold || qp.hs) qp_paint_folder(canvas, off);
}

static int qp_on_paint(void *ctx, void *e) {
    void *canvas = e ? *(void **)((char *)e + EVENT_PAINT_CANVAS) : (void *)0;
    int off = qp_off();
    (void)ctx;
    if (!canvas || !qp.view || !qp.g.tiles) return RET_OK;
    if (qp.list &&
        !qp_valid()) { /* the player's queue was replaced: nothing of it is read; the page reads it again when it is on top */
        if (!qp.stale_timer) qp.stale_timer = timer_add(qp_on_stale, (void *)0, 100);
        return RET_OK;
    }
    I(canvas, CANVAS_OY) += off;
    qp_paint(canvas);
    I(canvas, CANVAS_OY) -= off;
    return RET_OK;
}

/* ---------------------------------------------------------------------------
 * The loader: one cover per tick on the page's own timer, none while the scroll_view moves (the Songs page's)
 */
static int qp_next_load(void) {
    int lo, hi, a, best = QP_NONE, bd = 0x7fffffff, s = qp_off();
    if (!qp.g.tiles || (!qp.n && !qp.hist) || !qp_valid()) return QP_NONE;
    qp_window(&lo, &hi);
    for (a = lo; a <= hi; ++a) {
        grid_tile_t *t = grid_find(&qp.g, a + qp.hist);
        int top = qp_row_y(a) - s, d;
        if (t && (t->art || t->load)) continue; /* (load: a server cover on its way, the tick clears it) */
        d = m1_abs(top + ROW / 2 - QP_WIN_H / 2);
        if (top >= QP_WIN_H || top + ROW <= 0) d += 100000; /* ahead of the view */
        if (d < bd) bd = d, best = a;
    }
    return best;
}

static void qp_kick(void) {
    if (!qp.more_timer && qp.view && (qp.noscroll || qp_next_load() != QP_NONE))
        qp.more_timer = timer_add(qp_on_load, (void *)0, QP_MORE_MS);
}

static int qp_on_load(const void *unused) {
    int a;
    (void)unused;
    qp.more_timer = 0;
    if (!qp.view) return RET_OK;
    grid_dir(qp_off(), &qp.seen, &qp.dir);
    if (grid_moving(qp.sv)) { /* nothing is decoded while it moves: look again next tick */
        qp_kick();
        return RET_OK;
    }
    a = qp_next_load();
    if (a != QP_NONE) {
        grid_tile_t *t = qp_tile(a);
        int top = qp_row_y(a) - qp_off();
        void *rec =
            qp.hs && a < 0 ? (void *)0 : deque_at(qp.list, (unsigned)qp_idx(a)); /* (qp_next_load checked qp_valid) */
        if (!rec) {
            t->ckey = qp_hkey(qp_hent(a)), grid_art(&qp.g, t); /* History's entry: its key, else its album's file */
        } else if (pc_is_path(cc_str(rec, REC_PATH)))
            grid_art_url(&qp.g, t, qp_ep_url(rec)); /* an episode: no album to look up */
        else if (bk_is_path(cc_str(rec, REC_PATH)))
            grid_art_url(&qp.g, t, qp_book_url(rec)); /* an audiobook part: its book's cover, no album to look up */
        else if (qp_srv(rec))
            t->load = qp_srv_art(&qp.g, t, rec);
        else
            t->ckey = qp_key(rec), grid_art(&qp.g, t);
        if (top < QP_WIN_H && top + ROW > 0) grid_sv_redraw(qp.sv);
    }
    qp_kick();
    return RET_OK;
}

static int qp_on_scroll(void *ctx, void *e) {
    (void)ctx;
    (void)e;
    if (!qp.view) return RET_OK;
    grid_dir(qp_off(), &qp.seen, &qp.dir);
    qp_kick();
    return RET_OK;
}

/* ---------------------------------------------------------------------------
 * The header: the playing track's cover, title and artist, and the song count
 */
/* The header's cover for track rec (NULL: none, the placeholder): an episode's show picture (keyed by the show), an audiobook part's book cover (keyed by the book), else the album's cache file. */
static void qp_cover(void *rec) {
    grid_tile_t *t = qp.hg.tiles ? grid_find(&qp.hg, 0) : (grid_tile_t *)0;
    unsigned show = rec ? pc_show_of(cc_str(rec, REC_PATH)) : 0, book = rec ? bk_book_of(cc_str(rec, REC_PATH)) : 0,
             srv = qp_srv(rec),
             key = show   ? show
                   : book ? book
                   : srv  ? (unsigned)I(rec, REC_ID) | 1u
                   : rec  ? qp_key(rec)
                          : 0;
    if (!t || key == qp.hkey) return;
    qp.hkey = key;
    grid_free_art(t);
    t->ckey = show || book || srv ? 0 : key;
    qp.hpend = 0;
    if (show)
        grid_art_url(&qp.hg, t, qp_ep_url(rec));
    else if (book)
        grid_art_url(&qp.hg, t, qp_book_url(rec));
    else if (srv)
        qp.hpend = qp_srv_art(&qp.hg, t, rec);
    else
        grid_art(&qp.hg, t);
    if (!qp.hg.placeholder && t->art != 1) grid_placeholder(&qp.hg);
}

static void qp_header(void) {
    void *t = qp.list && qp.row >= 0 ? deque_at(qp.list, (unsigned)qp.row) : cc_playing();
    widget_set_text_utf8(qp.htitle, t ? qp_text(t) : "");
    widget_set_text_utf8(qp.hartist, t ? cc_str(t, REC_ARTIST) : "");
    qp_cover(t);
}

/* ---------------------------------------------------------------------------
 * The pills: one stock play mode shown as two switches (a pill that is on is lighter; Repeat's glyph is repeat-1 for Repeat one)
 */
static void qp_pill(void *btn, int on, const char *icon) {
    static const char *const state[4] = {"normal", "over", "pressed", "focused"};
    unsigned v[4]; /* value_t: type at 0, the uint32 at 8 */
    char name[40], picture[24];
    int i;
    snprintf(picture, sizeof picture, on ? "%s_on" : "%s",
             icon); /* the dark glyph on the light fill, the white one on the dark fill */
    for (i = 0; i < 4; ++i) {
        memset(v, 0, sizeof v);
        value_set_uint32(v, on       ? pal_control_fill(i == 2 ? QP_PILL_ON_DOWN : QP_PILL_ON, i == 2)
                            : i == 2 ? QP_PILL_OFF_DOWN
                                     : QP_PILL_OFF);
        snprintf(name, sizeof name, "%s:bg_color", state[i]);
        widget_set_style(btn, name, v);
        snprintf(name, sizeof name, "style:%s:icon", state[i]);
        widget_set_prop_str(btn, name, picture);
    }
}

static int qp_mode(void) { return mclGetPlayMode() | (pod_shuffle_on() ? 0x100 : 0); }

static void qp_pills(void) {
    int mode = mclGetPlayMode();
    qp.mode = qp_mode();
    qp.accent = pal_accent();
    qp_pill(qp.btn_shuffle, pod_shuffle_on(), "sg_shuffle");
    qp_pill(qp.btn_repeat, mode == MODE_REPEAT_ALL || mode == MODE_REPEAT_ONE,
            mode == MODE_REPEAT_ONE ? "sg_repeat1" : "sg_repeat");
    widget_invalidate_force(qp.btn_shuffle, (void *)0);
    widget_invalidate_force(qp.btn_repeat, (void *)0);
}

static void qp_load(int keep);
static void qp_hclear_end(void);

/* Clear: shown only while songs follow, not in folder playback (play type 1: stock rebuilds the queue from the folder at its end, so a cleared Up Next came back on Next; upnext_add
 * refuses it too) and the engine can run (libcstl as pinned, no DLNA service). Read again on the page's tick, so it hides when the DLNA service starts or the play type changes under the
 * page. The rows' "..." follow it; a change moves the text end, so the texts are made again (a cut is made in the tile's own text) and an open sheet closes. */
static void qp_clear_sync(void) {
    int on = qp.n != 0 && !qp_stream() && mclGetPlayType() != 1 && pod_clear_ready(), edit = on && rowmenu_on(&qp.rm),
        was = qp.edit_on;
    if (on != qp.clear_on) {
        qp.clear_on = on;
        m1_show(qp.btn_clear, on);
    }
    if (edit == qp.edit_on) return;
    qp.edit_on = edit;
    if (was < 0) return; /* qp_load asks: it makes the tiles itself (a second placeholder here would leak the first) */
    if (!edit) rowmenu_close(&qp.rm);
    if (qp.g.tiles) { /* (a cut is made in the tile's own text: the tiles are made again, as the Songs page does when its text end moves) */
        grid_drop(&qp.g);
        grid_placeholder(&qp.g);
        qp_kick();
    }
    grid_sv_redraw(qp.sv);
}

/* The play mode changed (our buttons, the refresh tick finding another page's change): turning Shuffle on or off reorders the queue, so the rows are read again; a repeat change only touches the buttons. */
static void qp_mode_changed(void) {
    if (((qp.mode ^ qp_mode()) & 0x100) != 0)
        qp_load(0);
    else
        qp_pills();
}

static int qp_on_shuffle(void *ctx, void *e) {
    (void)ctx;
    (void)e;
    if (!qp.view) return RET_OK;
    pod_set_shuffle(!pod_shuffle_on());
    qp_mode_changed();
    return RET_OK;
}

static int qp_on_repeat(void *ctx, void *e) {
    int mode;
    (void)ctx;
    (void)e;
    if (!qp.view) return RET_OK;
    mode = mclGetPlayMode();
    pod_set_repeat(mode == MODE_REPEAT_ALL ? MODE_REPEAT_ONE : mode == MODE_REPEAT_ONE ? MODE_ORDER : MODE_REPEAT_ALL);
    qp_mode_changed();
    return RET_OK;
}

/* Clear: every track after the play position goes (patch/shuffle.c pod_clear_upnext); the playing track plays on. The page reads the queue again: the header stays, Up Next is empty. */
static int qp_on_clear(void *ctx, void *e) {
    (void)ctx;
    (void)e;
    if (!qp.view || !qp_valid()) return RET_OK;
    qp_clear_sync(); /* (the button's own condition, read now: the play type may have changed since the tick) */
    if (qp.clear_on != 1) return RET_OK;
    if (pod_clear_upnext() == 1) na_drop_source(); /* the queue now ends at the playing song: no next album */
    qp_load(0);
    return RET_OK;
}

/* ---------------------------------------------------------------------------
 * Reading the stock queue
 */
static void qp_size(void) {
    int h = qp_total();
    widget_resize(qp.view, QP_VIEW_W, h);
    widget_set_prop_int(qp.sv, "virtual_h", h);
}

/* Folder playback of a local file (the playing track is not a podcast episode or an audiobook part: one resumed at boot plays as type 1 and keeps the page as it is). */
static int qp_fold(void) {
    const char *path;
    if (qp.row < 0 || !qp.list || mclGetPlayType() != 1) return 0;
    path = cc_str(deque_at(qp.list, (unsigned)qp.row), REC_PATH);
    return !pc_is_path(path) && !bk_is_path(path);
}

/* History is kept for the playing track: a local music queue (not folder playback, a stream, a podcast episode, an audiobook part or a server track: History holds local songs only). */
static int qp_hshow(int fold) {
    void *rec;
    const char *path;
    if (fold || qp.row < 0 || !qp.list || qp_stream()) return 0;
    rec = deque_at(qp.list, (unsigned)qp.row);
    path = cc_str(rec, REC_PATH);
    return !pc_is_path(path) && !bk_is_path(path) && !qp_srv(rec);
}

static void qp_hfree(void) {
    if (qp.he) qhist_free(qp.he);
    qp.he = (qh_entry *)0;
}

/* The History to show: qhist_load's entries without the playing song (its path and CUE start; it is written at 3 s into the play but is not History while it plays), in qp.he. Their number. */
static int qp_hload(void) {
    void *rec;
    const char *path;
    int n, i, k, cue;
    if (!qp.hok) return 0;
    qp.he = qhist_load(&n);
    if (!qp.he) return 0;
    rec = deque_at(qp.list, (unsigned)qp.row);
    path = cc_str(rec, REC_PATH), cue = I(rec, REC_CUE_START);
    for (i = k = 0; i < n; ++i) {
        if (qp.he[i].cue == cue && !strcmp(qp.he[i].path, path)) continue;
        if (k != i) qp.he[k] = qp.he[i]; /* (the paths stay where they are, in the block) */
        ++k;
    }
    if (!k) qp_hfree();
    return k;
}

/* The first e chars of path are exactly dir. */
static int qp_is_dir(const char *path, unsigned e, const char *dir) {
    unsigned i;
    for (i = 0; dir[i] && i < e && path[i] == dir[i]; ++i) {
    }
    return !dir[i] && i == e;
}

/* The name of the folder a file is in: the last part of its directory ("SD" and "OTG" for the storages' own folders, as the Folders page lists them). */
static void qp_folder(const char *path, char *out, unsigned size) {
    unsigned e = (unsigned)strlen(path), p, n;
    const char *name;
    while (e && path[e - 1] != '/') --e;
    if (e) --e; /* the directory ends before its last slash */
    p = e;
    while (p && path[p - 1] != '/') --p;
    name = path + p, n = e - p;
    if (qp_is_dir(path, e, "/mnt/mmc")) name = "SD", n = 2;
    if (qp_is_dir(path, e, "/mnt/usb")) name = "OTG", n = 3;
    if (n > size - 1) n = size - 1;
    memcpy(out, name, n);
    out[n] = 0;
}

/* The UTF-8 text s as the wide string dst (GRID_TEXT chars), cut with an ellipsis until it is at most room px wide in widget w's style. Its width. */
static int qp_fit(void *w, unsigned *dst, const char *s, int room) {
    int len, cut = 0;
    tk_utf8_to_utf16_ex(s, strlen(s), dst, GRID_TEXT);
    for (len = 0; dst[len]; ++len) {
    }
    while (len > 1 && m1_text_w(w, dst) > room) {
        if (cut) --len;
        dst[len - 1] = ELLIPSIS, dst[len] = 0, cut = 1;
    }
    return len ? m1_text_w(w, dst) : 0;
}

/* The two texts folder playback paints: the folder's name over the earlier rows and the position, "5 of 17" (the playing row + 1 of the queue's size). */
static void qp_texts(void) {
    char s[200];
    qp.hd[0] = qp.pos[0] = 0, qp.posw = 0;
    if (qp.hs) { /* History: its heading and its Clear (the Queue line's text and style) */
        qp_fit(qp.st_title, qp.hd, TR("History"), QP_CLEAR_X - SG_HDR_X);
        qp.posw = qp_fit(qp.btn_clear, qp.pos, TR("Clear"), QP_CLEAR_W);
        return;
    }
    if (!qp.fold) return;
    if (qp.hist) {
        qp_folder(cc_str(deque_at(qp.list, (unsigned)qp.row), REC_PATH), s, sizeof s);
        qp_fit(qp.st_title, qp.hd, s, 310 - SG_HDR_X);
    }
    snprintf(s, sizeof s, TR("%d of %d"), qp.row + 1, (int)qp.count);
    qp.posw = qp_fit(qp.btn_clear, qp.pos, s, QP_CLEAR_W);
}

/* The header's widgets at their asset's y, qp.h further down (the earlier tracks are above them). */
static void qp_put(void *w, int y) { widget_move(w, I(w, W_X), y + qp.h); }

static void qp_place(void) {
    qp_put(qp.htitle, QP_TITLE_Y);
    qp_put(qp.hartist, QP_ARTIST_Y);
    qp_put(qp.btn_shuffle, QP_PILL_Y);
    qp_put(qp.btn_repeat, QP_PILL_Y);
    qp_put(qp.head, QP_HEAD_Y);
    qp_put(qp.btn_clear, QP_CLEAR_Y);
    qp_put(qp.empty, QP_TOP + QP_EMPTY_Y);
}

/* The queue again (the player's deque, the position and mode read) and the page rebuilt from it: the rows are the tracks after the play position, in queue order, and in folder playback the
 * tracks before it sit above the header. keep: the scroll offset stays where it was from the header (the block can change its height); else the page opens at the header, the block out of view. */
static void qp_load(int keep) {
    int at = keep ? qp_off() : 0, old = qp.h;
    void *list = *(void **)PLAY_QUEUE;
    if (qp.hdown)
        qp_hclear_end(); /* a press on History's Clear that a reload cut: no Clear at its release, the colour back */
    grid_drop(&qp.g);
    qp.list = qp.first = (void *)0, qp.count = 0, qp.press = qp.down = qp.down_more = 0;
    if (list) qp.count = deque_size(list);
    if (qp.count) qp.list = list, qp.first = deque_at(list, 0);
    qp.row = qp_playing_row();
    qp.base = qp.row + 1; /* -1 (no track): from the first */
    qp.n = qp.count > (unsigned)qp.base ? qp.count - (unsigned)qp.base : 0;
    qp_hfree();
    qp.fold = qp_fold();
    qp.hok = qp_hshow(qp.fold);
    qp.hist = qp.fold ? qp.row : qp_hload();
    qp.hs = qp.he != (qh_entry *)0;
    qp.h = qp.hist ? qp_hist_y() + qp.hist * ROW : 0;
    at = keep ? at - old + qp.h : qp.h;
    if (qp.h != old) qp_place();
    qp.hkey = 0;
    m1_show(qp.empty, qp.n == 0);
    qp.clear_on = qp.edit_on = -1; /* qp_clear_sync decides */
    rowmenu_close(&qp.rm); /* (a row of the sheet is an index of the queue that was read) */
    qp_clear_sync();
    qp_texts();
    qp_size();
    widget_set_prop_int(qp.sv, "yoffset", at < 0 ? 0 : at > qp_max_scroll() ? qp_max_scroll() : at);
    qp.seen = qp_off();
    grid_placeholder(&qp.g);
    qp_header();
    qp_pills();
    grid_sv_redraw(qp.sv);
    qp_kick();
}

/* The queue was replaced under a page that is on top (a paint found it): read it again. A page behind another reads it when it comes back. */
static int qp_on_stale(const void *unused) {
    (void)unused;
    qp.stale_timer = 0;
    if (qp.view && qp.g.tiles && !qp_valid() && m1_is_top(qp.win)) qp_load(1);
    return RET_OK;
}

/* What the player does under the page: another track (the header and the rows after it), another mode (the buttons), another queue. */
static void qp_sync(void) {
    int row;
    if (!qp.view || !qp.g.tiles) return;
    qp_clear_sync();
    if (!qp_valid()) {
        if (qp.fg && m1_is_top(qp.win)) qp_load(1);
        return;
    }
    row = qp_playing_row();
    if (qp_mode() != qp.mode)
        qp_mode_changed();
    else if (qp.accent != pal_accent())
        qp_pills();
    if (row != qp.row)
        qp_load(0);
    else if (qp_fold() != qp.fold ||
             qp_hshow(qp_fold()) != qp.hok) /* the play type changed under the page (folder playback began or ended) */
        qp_load(1);
}

/* Server covers that were asked for: their tiles (and the header) look again, once per tick, until the file is there or the source says there is none. */
static void qp_srv_retry(void) {
    int i, any = 0;
    if (qp.hpend) qp.hkey = 0, qp_header(), grid_sv_redraw(qp.sv);
    for (i = 0; qp.g.tiles && i < qp.g.n; ++i)
        if (qp.g.tiles[i].load) qp.g.tiles[i].load = 0, any = 1;
    if (any) qp_kick();
}

static int qp_on_tick(const void *unused) {
    unsigned want;
    (void)unused;
    if (!qp.view) return RET_OK;
    want = m1_screen_lit() ? QP_TICK_MS : POD_DARK_MS;
    if (qp.tick_timer && qp.tick_ms != want && timer_modify(qp.tick_timer, want) == RET_OK) qp.tick_ms = want;
    if (qp.fg) qp_sync();
    qp_srv_retry();
    return RET_REPEAT;
}

/* ---------------------------------------------------------------------------
 * Playing: the stock drawer's row handler (@0x47a570): start_playqueue(row); Now Playing below follows (force_refreshflag, as the handler sets it)
 */
/* A tap on a History row: a song that is in the queue (path and CUE start) plays from there. Else the library's row of that file (the CUE track of that start: a CUE image's tracks share one
 * path, so no limit 1) is put after the playing song, Play Next's way (upnext_add keeps Up Next after it and the Shuffle order in step), and that slot plays. A file the library does not list
 * (never scanned, or gone) is "Not found"; upnext_add's refusal is toasted as the row menus do. */
static void qp_play_hist(const qh_entry *e) {
    static const char head[] = "select * from songtable where fileurl=";
    unsigned i;
    int r, at = -1;
    char *sql;
    void *dq = (void *)0, *row = (void *)0, *one, *q;
    for (i = 0; i < qp.count && at < 0; ++i) {
        void *rec = deque_at(qp.list, i);
        if (I(rec, REC_CUE_START) == e->cue && !strcmp(cc_str(rec, REC_PATH), e->path)) at = (int)i;
    }
    if (at < 0) {
        sql = calloc(sizeof head + 2 * strlen(e->path) + 2, 1);
        if (!sql) {
            pod_toast(TR("Not enough memory"));
            return;
        }
        memcpy(sql, head, sizeof head - 1);
        *so_quoted(sql + sizeof head - 1, e->path) = 0;
        if (toolsQueryDbTable(STOCK_DB_PATH, sql, STOCK_SONG_ROW, 0) >= 0) dq = *(void **)PDEQ_TOOLS_TMP;
        free(sql);
        for (i = 0; dq && i < deque_size(dq) && !row; ++i)
            if (I(deque_at(dq, i), REC_CUE_START) == e->cue) row = deque_at(dq, i);
        one = row ? so_row_deque(row) : (void *)0;
        if (dq) deque_clear(dq);
        if (!row || !one) {
            pod_toast(TR(row ? "Not enough memory" : "Not found"));
            return;
        }
        r = upnext_add(one, 0);
        deque_destroy(one);
        if (r < 0) {
            rowmenu_upnext_toast(r, 0);
            return;
        }
        q = *(void **)PLAY_QUEUE;
        at = mclGetPlayPos() + 1;
        if (r != UPNEXT_ADDED || !q || (unsigned)at >= deque_size(q) ||
            I(deque_at(q, (unsigned)at), REC_CUE_START) != e->cue ||
            strcmp(cc_str(deque_at(q, (unsigned)at), REC_PATH),
                   e->path)) { /* (started a new queue, or not where Play Next puts it) */
            qp_load(0);
            return;
        }
    }
    start_playqueue(at);
    *(unsigned char *)FORCE_REFRESH = 1;
    qp_load(0);
}

static void qp_play_at(int at) {
    if (!qp_valid()) {
        qp_load(1);
        return;
    }
    if (qp.hs && at < 0) {
        qp_play_hist(qp_hent(at));
        return;
    }
    start_playqueue(qp_idx(at));
    *(unsigned char *)FORCE_REFRESH = 1;
    qp_load(0); /* the rows are the ones after the new track */
}

/* ---------------------------------------------------------------------------
 * Touch on the rows (the Songs page's: DOWN remembers, ABORT forgets, UP within the drag threshold on the same row acts)
 */
/* The row under the pointer event (qp_at). */
static int qp_item_of(void *e) {
    int pt[2];
    grid_ev_local(qp.view, e, pt);
    return qp_at(pt[1]);
}

/* The point is on History's Clear (the Queue line's Clear button's 100 x 40 px, centred on the heading). */
static int qp_in_hclear(void *e) {
    int pt[2];
    if (!qp.hs) return 0;
    grid_ev_local(qp.view, e, pt);
    return pt[0] >= QP_CLEAR_X && pt[0] < QP_CLEAR_X + QP_CLEAR_W && pt[1] >= QP_HCLEAR_Y &&
           pt[1] < QP_HCLEAR_Y + QP_CLEAR_H;
}

/* History's Clear is let go: its text back to the normal colour. */
static void qp_hclear_end(void) {
    qp.hdown = 0;
    widget_set_state(qp.btn_clear, "normal");
    grid_sv_redraw(qp.sv);
}

/* Clear History: the log emptied at once (no confirmation, as the Queue line's Clear), the page read again: the block goes. */
static void qp_on_hclear(void) {
    qhist_clear();
    qp_load(1);
}

/* The press or release is in a row's "..." zone. */
static int qp_in_zone(void *e) {
    int pt[2], x0;
    if (!qp.edit_on) return 0;
    grid_ev_local(qp.view, e, pt);
    x0 = rowmenu_zone_x(RM_MORE_RIGHT);
    return pt[0] >= x0 && pt[0] < x0 + RM_MORE_W;
}

/* The sheet's row was tapped (rowmenu.c, after the sheet closed): the track the sheet opened for must still be in its place (the same queue, the play position where it was, the same
 * path string at that index: a row keeps its strings when it moves, and a record a Play Next added has strings of its own); else nothing is done and the page reads the queue again.
 * The engine takes absolute indices and checks them again under its lock. Play Next goes to pos + 1 (the page's base), Play After to the last slot. DLNA says so; any other refusal
 * (the queue changed underneath) only reads the queue again. */
static void qp_on_menu(int row, int act) {
    int at = qp.base + row, r;
    if (!qp.view || !qp_valid() || mclGetPlayPos() + 1 != qp.base || row < 0 || row >= (int)qp.n ||
        (unsigned)I(deque_at(qp.list, (unsigned)at), REC_PATH) != qp.mid) {
        qp_load(1);
        return;
    }
    r = act == RMQ_NEXT    ? pod_queue_move((unsigned)at, (unsigned)qp.base)
        : act == RMQ_AFTER ? pod_queue_move((unsigned)at, qp.count - 1)
                           : pod_queue_remove((unsigned)at);
    if (r == POD_EDIT_DLNA) pod_toast(TR("Not available while DLNA is on"));
    if (act == RMQ_REMOVE && r == POD_EDIT_OK && qp.n == 1)
        na_drop_source(); /* the last Up Next row went: the page shows what Clear leaves */
    qp_load(1);
}

static void qp_open_menu(int a) {
    if (!qp_valid()) {
        qp_load(1);
        return;
    }
    qp_clear_sync(); /* (the DLNA service may have started since the tick) */
    if (!qp.edit_on) return;
    qp.mid = (unsigned)I(deque_at(qp.list, (unsigned)(qp.base + a)), REC_PATH);
    rowmenu_open_queue(&qp.rm, a, qp_on_menu);
}

/* A press held RM_LONG_MS on a row: its menu opens while the finger is still down; the press is forgotten, so the release does nothing. */
static void qp_on_hold(int row) {
    qp.down = qp.down_more = 0;
    grid_set_press(&qp.press, 0, qp.sv);
    if (qp.view && (unsigned)row < qp.n) qp_open_menu(row);
}

static int qp_on_move(void *ctx, void *e) {
    (void)ctx;
    if (qp.down && e) rowmenu_hold_move(&qp.tap, e);
    return RET_OK;
}

static int qp_on_down(void *ctx, void *e) {
    int a;
    (void)ctx;
    qp.down = qp.down_more = 0;
    if (!e || !qp.view || (!qp.n && !qp.hist) || !qp_valid()) return RET_OK;
    if (qp_in_hclear(e)) { /* History's Clear: pressed (the Queue line's Clear's colour) until it is let go */
        qp.hdown = 1, m1_tap_at(&qp.tap, e);
        widget_set_state(qp.btn_clear, "pressed");
        grid_sv_redraw(qp.sv);
        return RET_OK;
    }
    a = qp_item_of(e);
    qp.down = qp_enc(a), m1_tap_at(&qp.tap, e);
    qp.down_more = a >= 0 && qp_in_zone(e);
    if (!qp.down_more) grid_set_press(&qp.press, qp_enc(a), qp.sv); /* (no press fill on the "...") */
    if (a >= 0 && qp.edit_on) rowmenu_hold_start(a, qp_on_hold);
    return RET_OK;
}

static int qp_on_up(void *ctx, void *e) {
    int a = qp_dec(qp.down), more = qp.down_more;
    (void)ctx;
    if (qp.hdown) {
        qp_hclear_end();
        if (e && qp.view && m1_tap_near(&qp.tap, e) && qp_in_hclear(e)) qp_on_hclear();
        return RET_OK;
    }
    rowmenu_hold_stop();
    qp.down_more = 0;
    grid_press_end(&qp.down, &qp.press, qp.sv);
    if (a == QP_NONE || !e || !qp.view) return RET_OK;
    if (m1_tap_near(&qp.tap, e) && qp_item_of(e) == a) {
        if (more) {
            if (qp_in_zone(e)) qp_open_menu(a); /* (a press that began on the "..." and ended off it does nothing) */
        } else
            qp_play_at(a);
    }
    return RET_OK;
}

static int qp_on_abort(void *ctx, void *e) {
    (void)ctx;
    (void)e;
    if (qp.hdown) qp_hclear_end();
    rowmenu_hold_stop();
    qp.down_more = 0;
    grid_press_end(&qp.down, &qp.press, qp.sv);
    return RET_OK;
}

/* ---------------------------------------------------------------------------
 * The window
 */
static int qp_on_back(void *ctx, void *e) {
    (void)ctx;
    (void)e;
    navigator_back();
    return RET_OK;
}

static int qp_on_fg(void *ctx, void *e) {
    int i;
    (void)ctx;
    (void)e;
    fs_dirty(); /* (stock's Now Playing star may have changed the favourites while this page was away) */
    if (!qp.view || !qp.g.tiles) return RET_OK;
    qp.fg = 1;
    cc_cmap_retry_missing(qp.map);
    /* A missing cache file may have been produced on the page we just left. */
    for (i = 0; i < qp.g.n; ++i) {
        grid_tile_t *t = &qp.g.tiles[i];
        if (t->album && t->art == 2 && !t->load) t->art = 0;
    }
    if (!qp_valid())
        qp_load(1);
    else
        qp_sync();
    qp_kick();
    return RET_OK;
}

static int qp_on_bg(void *ctx, void *e) {
    qp.fg = 0;
    rowmenu_close(&qp.rm);
    return qp_on_abort(ctx, e);
}

static int qp_on_destroy(void *ctx, void *e) {
    (void)ctx;
    (void)e;
    m1_timer_stop(&qp.more_timer);
    m1_timer_stop(&qp.stale_timer);
    m1_timer_stop(&qp.tick_timer);
    grid_free(&qp.g);
    grid_free(&qp.hg);
    cc_cmap_free(qp.map);
    qp_hfree();
    rowmenu_free(&qp.rm);
    memset(&qp, 0, sizeof qp);
    return RET_OK;
}

/* A play type the page leaves to the stock drawer: a stream (the drawer refuses its rows while offline and plays them through the network state). */
static int qp_stream(void) {
    int t = mclGetPlayType();
    return t == QP_STREAM_A || t == QP_STREAM_B || t == QP_STREAM_C || t == QP_STREAM_D;
}

/* Open the page on the player's queue (Now Playing's queue button). 0 once the page is up; -1 when it was not tried (the stock drawer opens); -2 when the window did not open
 * or the asset is not ours (the stock drawer opens). */
int queue_open(void) {
    void *list = *(void **)PLAY_QUEUE;
    int fresh;
    if (qp.win || !list || !deque_size(list) || !cc_playing() || qp_stream()) return -1;
    memset(&qp, 0, sizeof qp);
    qp.win = window_open(QP_ASSET);
    if (!qp.win) {
        memset(&qp, 0, sizeof qp);
        return -2;
    }
    widget_on(qp.win, EVT_DESTROY, qp_on_destroy, (void *)0);
    qp.back = m1_bind(qp.win, "btn_return", qp_on_back, (void *)0);
    qp.btn_shuffle = m1_bind(qp.win, "btn_shuffle", qp_on_shuffle, (void *)0);
    qp.btn_repeat = m1_bind(qp.win, "btn_repeat", qp_on_repeat, (void *)0);
    qp.btn_clear = m1_bind(qp.win, "btn_qclear", qp_on_clear, (void *)0);
    qp.view = widget_lookup(qp.win, "view_queue", 1);
    qp.sv = widget_lookup(qp.win, "queue_scrollview", 1);
    qp.status = widget_lookup(qp.win, "label_status", 1);
    qp.st_title = widget_lookup(qp.win, "label_row_title", 1);
    qp.st_sub = widget_lookup(qp.win, "label_row_sub", 1);
    qp.htitle = widget_lookup(qp.win, "qp_title", 1);
    qp.hartist = widget_lookup(qp.win, "qp_artist", 1);
    qp.empty = widget_lookup(qp.win, "qp_empty", 1);
    qp.head = widget_lookup(qp.win, "qp_head", 1);
    if (!qp.back || !qp.btn_shuffle || !qp.btn_repeat || !qp.btn_clear || !qp.view || !qp.sv || !qp.status ||
        !qp.st_title || !qp.st_sub || !qp.htitle || !qp.hartist || !qp.empty || !qp.head) {
        navigator_back(); /* an asset that is not ours */
        return -2;
    }
    rowmenu_bind_queue(&qp.rm, qp.win); /* optional: no widgets means no "..." */
    qp.fg = 1;
    fs_dirty(); /* (Now Playing's own star changes the favourites without calling us) */
    widget_on(qp.win, EVT_WINDOW_TO_FG, qp_on_fg, (void *)0);
    widget_on(qp.win, EVT_WINDOW_TO_BG, qp_on_bg, (void *)0);
    qp.noscroll = !widget_on(qp.sv, EVT_SCROLL, qp_on_scroll, (void *)0) ||
                  !widget_on(qp.sv, EVT_SCROLL_END, qp_on_scroll, (void *)0);
    widget_on(qp.view, EVT_POINTER_DOWN, qp_on_down, (void *)0);
    widget_on(qp.view, EVT_POINTER_UP, qp_on_up, (void *)0);
    widget_on(qp.view, EVT_POINTER_MOVE, qp_on_move, (void *)0);
    widget_on(qp.view, EVT_POINTER_ABORT, qp_on_abort, (void *)0);
    widget_on(qp.view, EVT_AFTER_PAINT, qp_on_paint, (void *)0);
    if (!grid_init(&qp.hg, qp.win, 1, QP_COVER, QP_COVER_R) || !grid_init(&qp.g, qp.win, GRID_TILES, LIST_ART, 0)) {
        grid_free(&qp.hg);
        grid_free(&qp.g);
        m1_show(qp.view, 0);
        m1_show(qp.status, 1);
        widget_set_tr_text(qp.status, "Not enough memory");
        return 0;
    }
    grid_shape(&qp.hg, QP_COVER, QP_COVER_R, 1); /* the corners are cut in the alpha */
    grid_shape(&qp.g, LIST_ART, LIST_R, 1);
    grid_tile(&qp.hg, 0, 0, 0, &fresh);
    qp.tick_ms = QP_TICK_MS;
    qp.tick_timer = timer_add(qp_on_tick, (void *)0, QP_TICK_MS);
    qp_load(0);
    return 0;
}
