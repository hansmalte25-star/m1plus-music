/* M1+ Music Podcasts, the model: the shows and episodes on the card, the resume ring, the per-show speeds and the timer hook (pc_note).
 *
 * Copyright (c) 2026 Xin. MIT licence (see LICENSE).
 * The resume ring, the jump to a saved place a moment after an episode starts and the speed per folder follow q2-pod: its Resume and Podcasts sections. docs/modules/podcasts.md has the formats, the evidence and the approximations.
 *
 * One hook (pc_id3_path, below). Nothing else here runs by itself: the page (patch/podcasts.c) calls the model from its own events, and pc_note is called by the timers that already look at the
 * playing track (recent_note: Now Playing's tick, the mini player bar's, the Podcasts page's). So a place is saved only while one of those pages is in front.
 */
#include "offsets.inc"
#include "stock.h"
#include "covercache.h"
#include "common.h"
#include "i18n.h"
#include "home.h"
#include "podcasts.h"
#include "fnv.h"
#include "utf8.h"
#include "scrobble.h"

_Static_assert(sizeof(pc_ep_t) == PC_EP_SIZE, "pc_ep_t");
_Static_assert(sizeof(pc_show_t) == PC_SHOW_SIZE, "pc_show_t");
_Static_assert(
    __builtin_offsetof(pc_ep_t, hash) == PC_EP_HASH && __builtin_offsetof(pc_show_t, hash) == PC_SH_HASH &&
        __builtin_offsetof(pc_show_t, checked) == PC_SH_CHECKED && __builtin_offsetof(pc_show_t, feed) == PC_SH_FEED &&
        __builtin_offsetof(pc_show_t, image) == PC_SH_IMAGE && __builtin_offsetof(pc_ep_t, desc) == PC_EP_DESC &&
        __builtin_offsetof(pc_show_t, author) == PC_SH_AUTHOR && __builtin_offsetof(pc_show_t, category) == PC_SH_CAT &&
        __builtin_offsetof(pc_show_t, desc) == PC_SH_DESC && __builtin_offsetof(pc_show_t, newest) == PC_SH_NEWEST &&
        __builtin_offsetof(pc_show_t, modified) == PC_SH_MODIFIED,
    "offsets");

#define PM_ROOT "/mnt/mmc"
#define PM_STATE_DIR CARD_DIR "/podcasts"
#define PM_RING_FILE PM_STATE_DIR "/resume"
#define PM_SPEED_FILE PM_STATE_DIR "/speed"
#define PM_ORDER_FILE PM_STATE_DIR "/order"
#define PM_DNAME 11 /* struct dirent (32-bit, MIPS o32): d_ino, d_off, d_reclen (2), d_type (1), d_name at 11 */
#define PM_PATH 400
#define PM_MAX_FILES 400 /* files looked at in one show folder */
#define PM_ARCH_FILES \
    (PC_ALL_MAX + \
     PM_MAX_FILES) /* the same for a show with an archive: a file for every episode it lists, and as many again as a show without one may have */
#define PM_META_MAX 65536 /* bytes of a metadata file read */
#define PM_LINE_MAX 4096

/* ---------------------------------------------------------------------------
 * Small helpers
 */
static int pm_lc(int c) { return (unsigned)(c - 'A') < 26u ? c + 32 : c; }

/* The first n bytes of a and b equal, ASCII case aside (b is never shorter). */
static int pm_ieq_n(const char *a, const char *b, unsigned n) {
    unsigned i;
    for (i = 0; i < n; ++i)
        if (!a[i] || pm_lc((unsigned char)a[i]) != pm_lc((unsigned char)b[i])) return 0;
    return 1;
}

/* s (n bytes, or to its NUL when n < 0) into out of size bytes with a NUL, cut before a UTF-8 continuation byte; control bytes become spaces. */
static void pm_cpy_n(char *out, unsigned size, const char *s, int n) {
    unsigned len = 0, k;
    while ((n < 0 ? s[len] : len < (unsigned)n) && s[len]) ++len;
    if (len >= size) {
        len = size - 1;
        while (len && ((unsigned char)s[len] & 0xc0) == 0x80) --len;
    }
    for (k = 0; k < len; ++k) out[k] = (unsigned char)s[k] < 32 ? ' ' : s[k];
    out[len] = 0;
}

static void pm_cpy(char *out, unsigned size, const char *s) { pm_cpy_n(out, size, s, -1); }

/* out (size) ends with s appended; 0 when it does not fit. */
static int pm_cat(char *out, unsigned size, const char *s) {
    unsigned n = strlen(out), m = strlen(s);
    if (n + m + 1 > size) return 0;
    memcpy(out + n, s, m + 1);
    return 1;
}

/* The decimal number in s[0..n): its leading digits (0 when there are none), capped at 0xfffffffe. */
static unsigned pm_num(const char *s, unsigned n) {
    unsigned v = 0, i;
    for (i = 0; i < n && (unsigned)(s[i] - '0') < 10u; ++i) {
        if (v > 429496728u) return 0xfffffffeu;
        v = v * 10 + (unsigned)(s[i] - '0');
    }
    return v;
}

unsigned pc_hash(const char *s) {
    unsigned h = m1_fnv_fold(FNV_SEED, s);
    return h | !h;
}

static unsigned pm_fnv_n(const char *s, unsigned n) {
    unsigned h = FNV_SEED, i;
    for (i = 0; i < n; ++i) h = (h ^ (unsigned char)s[i]) * FNV_PRIME;
    return h | !h;
}

unsigned pc_guid_hash(const char *s, unsigned n) { return pm_fnv_n(s, n); }

/* fmt with its %d replaced by n (the translation tables allow one %d a text). */
void pc_fmt(char *out, unsigned size, const char *fmt, unsigned n) {
    char num[12];
    unsigned k = 0, o = 0, i;
    do num[k++] = (char)('0' + n % 10), n /= 10;
    while (n && k < sizeof num);
    for (; *fmt && o + 1 < size; ++fmt) {
        if (fmt[0] == '%' && fmt[1] == 'd') {
            for (i = k; i && o + 1 < size; --i) out[o++] = num[i - 1];
            ++fmt;
        } else
            out[o++] = *fmt;
    }
    out[o] = 0;
}

/* The minutes of an episode's remaining time ("35m left") and of a length ("48m"), rounded up: the pill, the Downloaded rows, Continue Listening, and a book's lines. */
void pc_left_text(char *out, unsigned size, unsigned secs) { pc_fmt(out, size, TR("%dm left"), (secs + 59) / 60); }
void pc_len_text(char *out, unsigned size, unsigned secs) { pc_fmt(out, size, TR("%dm"), (secs + 59) / 60); }

void pc_fmt2(char *out, unsigned size, const char *fmt, unsigned a, unsigned b) {
    char num[2][12];
    unsigned len[2], k, i, o = 0, which = 0, v[2];
    v[0] = a, v[1] = b;
    for (which = 0; which < 2; ++which) {
        unsigned n = v[which];
        k = 0;
        do num[which][k++] = (char)('0' + n % 10), n /= 10;
        while (n && k < sizeof num[0]);
        len[which] = k;
    }
    which = 0;
    for (; *fmt && o + 1 < size; ++fmt) {
        if (fmt[0] == '%' && fmt[1] == 'd') {
            for (i = len[which]; i && o + 1 < size; --i) out[o++] = num[which][i - 1];
            which = 1;
            ++fmt;
        } else
            out[o++] = *fmt;
    }
    out[o] = 0;
}

/* The date of an episode as Apple Podcasts writes it, in the language: "Just now", "Nm ago", "Nh ago", "Nd ago" (under 7 days), else "Oct 23" (this year) or "Oct 23, 2025".
 * now and pub are seconds since 1970 (UTC); the calendar is the local one the status bar clock keeps (localtime). A clock that was never set (before 2024) or a date more than a
 * minute ahead of it gives the absolute form. The month texts are keys with their one %d ("Oct %d": the order of month and day is the language's). */
static const char *pc_date_text(int english, const char *key) { return english ? key : TR(key); }

static void pc_when_format(unsigned pub, unsigned now, char *out, unsigned size, int english) {
    static const char *const mon[12] = {"Jan %d", "Feb %d", "Mar %d", "Apr %d", "May %d", "Jun %d",
                                        "Jul %d", "Aug %d", "Sep %d", "Oct %d", "Nov %d", "Dec %d"};
    long t = (long)pub, n = (long)now;
    int tm[9], i, year_now;
    const int *p;
    unsigned d;
    out[0] = 0;
    p = localtime(&n);
    year_now = p ? p[5] + 1900 : 0;
    if (year_now >= 2024 && pub <= now + 60) {
        d = pub >= now ? 0 : now - pub;
        if (d < 60)
            pm_cpy(out, size, pc_date_text(english, "Just now"));
        else if (d < 3600)
            pc_fmt(out, size, pc_date_text(english, "%dm ago"), d / 60);
        else if (d < 86400)
            pc_fmt(out, size, pc_date_text(english, "%dh ago"), d / 3600);
        else if (d < 7 * 86400)
            pc_fmt(out, size, pc_date_text(english, "%dd ago"), d / 86400);
        if (out[0]) return;
    }
    p = localtime(&t);
    if (!p) return;
    for (i = 0; i < 9; ++i) tm[i] = p[i]; /* (localtime's one buffer) */
    pc_fmt(out, size, pc_date_text(english, mon[tm[4] < 0 || tm[4] > 11 ? 0 : tm[4]]), (unsigned)tm[3]);
    if (tm[5] + 1900 != year_now) {
        char yr[24];
        unsigned o = strlen(out);
        pc_fmt(yr, sizeof yr, pc_date_text(english, ", %d"), (unsigned)(tm[5] + 1900));
        if (o + strlen(yr) + 1 <= size) memcpy(out + o, yr, strlen(yr) + 1);
    }
}

void pc_when(unsigned pub, unsigned now, char *out, unsigned size) { pc_when_format(pub, now, out, size, 0); }

void pc_when_english(unsigned pub, unsigned now, char *out, unsigned size) { pc_when_format(pub, now, out, size, 1); }

/* ---------------------------------------------------------------------------
 * The folder and the files
 */

/* Whether the extension of name is one the player takes for spoken audio. */
static int pm_audio(const char *name) {
    static const char *const ext[] = {"mp3", "m4a", "m4b", "aac", "ogg", "opus", "flac", "wav", "wma"};
    unsigned n = strlen(name), i, e;
    const char *dot = name + n;
    while (dot > name && dot[-1] != '.') --dot;
    if (dot == name || dot[-1] != '.' || dot == name + 1) return 0;
    for (i = 0; i < sizeof ext / sizeof *ext; ++i) {
        e = strlen(ext[i]);
        if (strlen(dot) == e && pm_ieq_n(dot, ext[i], e)) return 1;
    }
    return 0;
}

static int pm_part(const char *name) {
    unsigned n = strlen(name);
    return n > 5 && pm_ieq_n(name + n - 5, ".part", 5);
}

static const char *pm_name(char *ent) { return ent + PM_DNAME; }

/* A directory: opendir works. */
static int pm_is_dir(const char *path) {
    void *d = opendir(path);
    if (d) closedir(d);
    return d != (void *)0;
}

int pc_root(char *out) {
    void *d;
    char *ent;
    int found = 0;
    memcpy(out, PM_ROOT "/Podcasts", sizeof(PM_ROOT "/Podcasts"));
    if (pm_is_dir(out)) return 1;
    d = opendir(PM_ROOT);
    if (!d) return 0;
    while (!found && (ent = readdir(d)) != (char *)0) {
        const char *n = pm_name(ent);
        char path[PC_FILE + 20];
        if (strlen(n) != 8 || !pm_ieq_n(n, "podcasts", 8)) continue;
        memcpy(path, PM_ROOT "/", sizeof(PM_ROOT "/"));
        if (pm_cat(path, sizeof path, n) && pm_is_dir(path)) memcpy(out, path, strlen(path) + 1), found = 1;
    }
    closedir(d);
    return found;
}

/* The path of a show's file: root/dir/name into out. */
static int pm_join(char *out, unsigned size, const char *root, const char *dir, const char *name) {
    pm_cpy(out, size, root);
    return pm_cat(out, size, "/") && pm_cat(out, size, dir) &&
           (!name || (pm_cat(out, size, "/") && pm_cat(out, size, name)));
}

/* ---------------------------------------------------------------------------
 * The text formats
 */

static int pm_header(const char *buf, unsigned n, const char *magic, const char **after) {
    const char *stop = buf + n, *next;
    unsigned m = strlen(magic), len = m1_line(buf, stop, &next);
    if (len != m || !pm_ieq_n(buf, magic, m)) return 0;
    *after = next;
    return 1;
}

int pc_parse_eps(const char *buf, unsigned n, pc_ep_t *out, int max) {
    const char *p, *stop = buf + n, *next;
    int count = 0;
    if (!pm_header(buf, n, "M1PLUS-EPISODES 1", &p)) return 0;
    for (; p < stop && count < max; p = next) {
        unsigned len = m1_line(p, stop, &next), at = 0;
        pc_ep_t *e = &out[count];
        int any = 0;
        if (!len || p[0] == '#' || len > PM_LINE_MAX) continue;
        memset(e, 0, sizeof *e);
        e->state = PC_REMOTE;
        while (
            at <
            len) { /* tab separated key=value fields: g guid, p pubDate, d duration, l enclosure length, f file, t title (u url and x description are the subscribe phase's) */
            const char *f = p + at;
            unsigned flen = 0;
            while (at + flen < len && f[flen] != '\t') ++flen;
            if (flen >= 2 && f[1] == '=') {
                const char *v = f + 2;
                unsigned vlen = flen - 2;
                switch (f[0]) {
                case 'g':
                    e->guid = vlen ? pm_fnv_n(v, vlen) : 0, any |= vlen != 0;
                    break;
                case 'p':
                    e->pub = pm_num(v, vlen);
                    break;
                case 'd':
                    e->dur = pm_num(v, vlen);
                    break;
                case 'l':
                    e->length = pm_num(v, vlen);
                    break;
                case 'f':
                    if (vlen && vlen < PC_FILE) pm_cpy_n(e->file, PC_FILE, v, (int)vlen), any = 1;
                    break;
                case 't':
                    pm_cpy_n(e->title, PC_TITLE, v, (int)vlen), any |= vlen != 0;
                    break;
                case 'u':
                    any |= vlen != 0;
                    break;
                case 'x':
                    pm_cpy_n(e->desc, PC_DESC, v, (int)vlen);
                    break;
                default:
                    break;
                }
            }
            at += flen + 1;
        }
        if (any) ++count;
    }
    return count;
}

int pc_parse_show(const char *buf, unsigned n, pc_show_t *show) {
    const char *p, *stop = buf + n, *next;
    if (!pm_header(buf, n, "M1PLUS-SHOW 1", &p)) return 0;
    for (; p < stop; p = next) {
        unsigned len = m1_line(p, stop, &next);
        if (len >= 6 && pm_ieq_n(p, "title=", 6))
            pm_cpy_n(show->title, PC_TITLE, p + 6, (int)len - 6);
        else if (len >= 5 && pm_ieq_n(p, "feed=", 5))
            pm_cpy_n(show->feed, PC_URL, p + 5, (int)len - 5);
        else if (len >= 6 && pm_ieq_n(p, "image=", 6))
            pm_cpy_n(show->image, PC_URL, p + 6, (int)len - 6);
        else if (len >= 8 && pm_ieq_n(p, "checked=", 8))
            show->checked = pm_num(p + 8, len - 8);
        else if (len >= 9 && pm_ieq_n(p, "modified=", 9))
            show->modified = pm_num(p + 9, len - 9);
        else if (len >= 7 && pm_ieq_n(p, "author=", 7))
            pm_cpy_n(show->author, PC_AUTHOR, p + 7, (int)len - 7);
        else if (len >= 9 && pm_ieq_n(p, "category=", 9))
            pm_cpy_n(show->category, PC_CAT, p + 9, (int)len - 9);
        else if (len >= 5 && pm_ieq_n(p, "desc=", 5))
            pm_cpy_n(show->desc, PC_DESC, p + 5, (int)len - 5);
    }
    return 1;
}

/* ---------------------------------------------------------------------------
 * The shows
 */

/* A cover picture's name: the rank of the best (0 is best), or -1. */
static int pm_cover_rank(const char *name) {
    static const char *const names[] = {"cover.jpg",  "cover.png",  "cover.jpeg",
                                        "folder.jpg", "folder.png", "folder.jpeg"};
    unsigned i, n = strlen(name);
    for (i = 0; i < sizeof names / sizeof *names; ++i)
        if (strlen(names[i]) == n && pm_ieq_n(name, names[i], n)) return (int)i;
    return -1;
}

static pc_show_t *pm_sort_shows __attribute__((section(".scratch")));

/* The Shows page's order: the most recently updated first (newest episode, remote or local), ties by title. */
static int pm_show_cmp(unsigned a, unsigned b) {
    const pc_show_t *x = &pm_sort_shows[a], *y = &pm_sort_shows[b];
    int d;
    if (x->newest != y->newest) return x->newest > y->newest ? -1 : 1;
    d = cc_name_cmp(x->title, y->title);
    return d ? d : a < b ? -1 : a > b;
}

/* The largest p= (publication date) of the entries of a .episodes buffer: only a line that is an entry counts (as pc_parse_eps reads it: one of g, f, t, u has a value), at most
 * PC_MAX_EPS entries (the newest come first in the file the refresh writes). 0 when there is none. */
static unsigned pm_newest_pub(const char *buf, unsigned n) {
    const char *p, *stop = buf + n, *next;
    unsigned best = 0;
    int entries = 0;
    if (!pm_header(buf, n, "M1PLUS-EPISODES 1", &p)) return 0;
    for (; p < stop && entries < PC_MAX_EPS; p = next) {
        unsigned len = m1_line(p, stop, &next), at = 0, pub = 0;
        int any = 0;
        if (!len || p[0] == '#' || len > PM_LINE_MAX) continue;
        while (at < len) {
            const char *f = p + at;
            unsigned flen = 0;
            while (at + flen < len && f[flen] != '\t') ++flen;
            if (flen >= 2 && f[1] == '=') {
                unsigned vlen = flen - 2;
                if (f[0] == 'p')
                    pub = pm_num(f + 2, vlen);
                else if (f[0] == 'f')
                    any |= vlen && vlen < PC_FILE;
                else if (f[0] == 'g' || f[0] == 't' || f[0] == 'u')
                    any |= vlen != 0;
            }
            at += flen + 1;
        }
        if (any) {
            ++entries;
            if (pub > best) best = pub;
        }
    }
    return best;
}

/* One show folder's summary into *s: its audio files (and how many are new), the best cover, the show file, the newest episode's date. 1 when it is a show (it has an audio file or a metadata file). */
static int pm_summary(const char *root, pc_show_t *s) {
    char path[PM_PATH];
    void *d;
    char *ent;
    int best = 99, meta = 0, has_eps = 0;
    char *buf;
    unsigned n, file_newest = 0;
    s->count = s->fresh = s->newest = 0;
    s->cover[0] = 0;
    s->hash = pc_hash(s->dir);
    pm_cpy(s->title, PC_TITLE, s->dir);
    if (pm_join(path, sizeof path, root, s->dir, ".episodes") &&
        (buf = m1_read_file(path, PM_META_MAX, &n)) != (char *)0) {
        s->newest = pm_newest_pub(
            buf, n); /* the entries' dates: a downloaded file's own date is the download's, not the episode's */
        has_eps = s->newest != 0; /* (entries with no date: the files' dates, as the merge takes them) */
        free(buf);
    }
    if (!pm_join(path, sizeof path, root, s->dir, (const char *)0) || !(d = opendir(path))) return 0;
    while ((ent = readdir(d)) != (char *)0) {
        const char *name = pm_name(ent);
        char full[PM_PATH];
        int rank;
        if (!*name) continue;
        if (name[0] == '.') { /* the metadata files; any other dot file is not ours */
            if (!strcmp(name, ".episodes") || !strcmp(name, ".show")) meta = 1;
            continue;
        }
        if (strlen(name) >= PC_FILE) continue;
        rank = pm_cover_rank(name);
        if (rank >= 0 && rank < best) best = rank, pm_cpy(s->cover, PC_FILE, name);
        if (!pm_audio(name)) continue;
        ++s->count;
        if (pm_join(full, sizeof full, root, s->dir, name)) {
            unsigned pos, len;
            if (pc_state(pc_hash(full), &pos, &len) == PC_NEW) ++s->fresh;
            if (!has_eps) { /* no metadata: the episodes are the files, dated by them (one stat each) */
                unsigned st[40];
                memset(st, 0, sizeof st);
                if (__xstat(3, full, st) == 0 && st[0x40 / 4] > file_newest) file_newest = st[0x40 / 4];
            }
        }
    }
    closedir(d);
    if (!has_eps) s->newest = file_newest;
    if (pm_join(path, sizeof path, root, s->dir, ".show") && (buf = m1_read_file(path, 4096, &n)) != (char *)0) {
        pc_parse_show(buf, n, s);
        free(buf);
    }
    return s->count > 0 || meta;
}

int pc_any_episode(void) {
    char root[PC_FILE + 20];
    void *d, *sd;
    char *ent, *sent;
    int found = 0;
    if (!pc_root(root) || !(d = opendir(root))) return 0;
    while (!found && (ent = readdir(d)) != (char *)0) {
        const char *name = pm_name(ent);
        char path[PM_PATH];
        if (!*name || name[0] == '.' || strlen(name) >= PC_FILE) continue;
        if (!pm_join(path, sizeof path, root, name, (const char *)0) || !(sd = opendir(path))) continue;
        while (!found && (sent = readdir(sd)) != (char *)0) {
            const char *f = pm_name(sent);
            found = f[0] != '.' && strlen(f) < PC_FILE && pm_audio(f);
        }
        closedir(sd);
    }
    closedir(d);
    return found;
}

int pc_scan_shows(pc_show_t *out, int max) {
    char root[PC_FILE + 20];
    void *d;
    char *ent;
    unsigned *order;
    int count = 0, i;
    if (!pc_root(root) || !(d = opendir(root))) return 0;
    while (count < max && (ent = readdir(d)) != (char *)0) {
        const char *name = pm_name(ent);
        char path[PM_PATH];
        pc_show_t *s = &out[count];
        if (!*name || name[0] == '.' || strlen(name) >= PC_FILE) continue;
        if (!pm_join(path, sizeof path, root, name, (const char *)0) || !pm_is_dir(path)) continue;
        memset(s, 0, sizeof *s);
        pm_cpy(s->dir, PC_FILE, name);
        if (pm_summary(root, s)) ++count;
    }
    closedir(d);
    order = count > 1 ? calloc((unsigned)count, sizeof *order) : (unsigned *)0;
    if (order) { /* sorted by title, a leading "The " aside; without memory the folders stay in the card's order */
        pc_show_t *copy = calloc((unsigned)count, sizeof *copy);
        if (copy) {
            memcpy(copy, out, (unsigned)count * sizeof *copy);
            for (i = 0; i < count; ++i) order[i] = (unsigned)i;
            pm_sort_shows = copy;
            cc_heapsort(order, (unsigned)count, pm_show_cmp);
            for (i = 0; i < count; ++i) memcpy(&out[i], &copy[order[i]], sizeof *copy);
            free(copy);
        }
        free(order);
    }
    return count;
}

int pc_show_find(unsigned hash, pc_show_t *out) {
    char root[PC_FILE + 20];
    void *d;
    char *ent;
    int found = 0;
    if (!hash || !pc_root(root) || !(d = opendir(root))) return 0;
    while (!found && (ent = readdir(d)) != (char *)0) {
        const char *name = pm_name(ent);
        char path[PM_PATH];
        if (!*name || name[0] == '.' || strlen(name) >= PC_FILE || pc_hash(name) != hash) continue;
        if (!pm_join(path, sizeof path, root, name, (const char *)0) || !pm_is_dir(path)) continue;
        memset(out, 0, sizeof *out);
        pm_cpy(out->dir, PC_FILE, name);
        found = pm_summary(root, out);
    }
    closedir(d);
    return found;
}

/* ---------------------------------------------------------------------------
 * The episodes: files on the card merged with the metadata, newest first
 */
typedef struct {
    char name[PC_FILE];
    unsigned mtime, hash; /* hash: pm_name_hash of the name (pm_find compares it first) */
} pm_file_t;

static pc_ep_t *pm_sort_eps __attribute__((section(".scratch")));

/* How pc_load_show sorts: pm_sort_name (a show of copied files only: by file name, digit runs by value, rather than by date) and pm_sort_old (oldest first: the exact reverse). */
static int pm_sort_name __attribute__((section(".scratch"))), pm_sort_old __attribute__((section(".scratch")));

/* Newest first: the date, then the file name (the later name first: a numbered series reads from its last; digit runs by value, so Ep 10 is later than Ep 2), the entry order last.
 * A show with no metadata (every episode a copied file) puts the name before the date, as the dates are only the copy order. Oldest first is the reverse of all that. */
static int pm_ep_cmp(unsigned a, unsigned b) {
    const pc_ep_t *x = &pm_sort_eps[a], *y = &pm_sort_eps[b];
    int d = 0;
    if (pm_sort_name) d = cc_key_cmp(y->file, x->file);
    if (!d && x->pub != y->pub) d = x->pub > y->pub ? -1 : 1;
    if (!d) d = cc_key_cmp(y->file, x->file);
    if (!d) d = a < b ? -1 : a > b;
    return pm_sort_old ? -d : d;
}

/* A title from a file name: the name without its extension. */
static void pm_title_of(char *out, const char *name) {
    unsigned n = strlen(name);
    char tmp[PC_FILE];
    pm_cpy(tmp, sizeof tmp, name);
    while (n && tmp[n - 1] != '.') --n;
    if (n > 1) tmp[n - 1] = 0;
    pm_cpy(out, PC_TITLE, tmp);
}

/* FNV-1a over a file name's bytes as they are (the names are compared exactly). */
static unsigned pm_name_hash(const char *s) {
    unsigned h = FNV_SEED;
    for (; *s; ++s) h = (h ^ (unsigned char)*s) * FNV_PRIME;
    return h;
}

/* (A show with an archive has thousands of entries and files: the hash keeps the merge from comparing every pair of names.) */
static int pm_find(const pm_file_t *files, int nf, const char *name) {
    unsigned h = pm_name_hash(name);
    int i;
    for (i = 0; i < nf; ++i)
        if (files[i].hash == h && !strcmp(files[i].name, name)) return i;
    return -1;
}

/* The merge (the one place a metadata entry and a file meet): eps[0..nm) are the metadata entries, files the folder's audio and .part files. A file with an
 * entry gives it PC_LOCAL (its file name matches the entry's f); an entry whose file is missing is PC_PART when name.part is there, else PC_REMOTE; a file with no entry is
 * a new PC_LOCAL episode (title from the name, date from the file). Returns the count (at most cap). */
static int pm_merge(pc_ep_t *eps, int nm, int cap, const pm_file_t *files, int nf, const char *root, const char *dir) {
    unsigned char *used = calloc((unsigned)(nf ? nf : 1), 1);
    int i, n = nm;
    char path[PM_PATH], part[PC_FILE + 8];
    for (i = 0; i < nm; ++i) {
        pc_ep_t *e = &eps[i];
        int j = e->file[0] ? pm_find(files, nf, e->file) : -1;
        if (j >= 0) {
            e->state = PC_LOCAL;
            if (used) used[j] = 1;
            if (!e->title[0]) pm_title_of(e->title, e->file);
            if (!e->pub) e->pub = files[j].mtime;
            if (pm_join(path, sizeof path, root, dir, e->file)) e->hash = pc_hash(path);
        } else {
            e->state = PC_REMOTE;
            if (e->file[0]) {
                pm_cpy(part, sizeof part, e->file);
                if (pm_cat(part, sizeof part, ".part") && pm_find(files, nf, part) >= 0) e->state = PC_PART;
            }
            e->hash = 0;
        }
    }
    for (i = 0; i < nf && n < cap; ++i) {
        pc_ep_t *e = &eps[n];
        if (!pm_audio(files[i].name) || (used && used[i])) continue;
        memset(e, 0, sizeof *e);
        pm_cpy(e->file, PC_FILE, files[i].name);
        pm_title_of(e->title, e->file);
        e->pub = files[i].mtime;
        e->state = PC_LOCAL;
        if (pm_join(path, sizeof path, root, dir, e->file)) e->hash = pc_hash(path);
        ++n;
    }
    free(used);
    return n;
}

/* The folder's files with their modification times: audio and .part files, at most max. */
static int pm_files(const char *root, const char *dir, pm_file_t *files, int max) {
    char path[PM_PATH];
    unsigned st[40]; /* struct stat (MIPS o32, 144 bytes): st_mtime at +0x40 */
    void *d;
    char *ent;
    int n = 0;
    if (!pm_join(path, sizeof path, root, dir, (const char *)0) || !(d = opendir(path))) return 0;
    while (n < max && (ent = readdir(d)) != (char *)0) {
        const char *name = pm_name(ent);
        char full[PM_PATH];
        if (!*name || name[0] == '.' || strlen(name) >= PC_FILE || !(pm_audio(name) || pm_part(name))) continue;
        pm_cpy(files[n].name, PC_FILE, name);
        files[n].hash = pm_name_hash(files[n].name);
        files[n].mtime = 0;
        memset(st, 0, sizeof st);
        if (pm_join(full, sizeof full, root, dir, name) && __xstat(3, full, st) == 0) files[n].mtime = st[0x40 / 4];
        ++n;
    }
    closedir(d);
    return n;
}

/* One file of a show folder: its modification time and its size in KB (struct stat, MIPS o32: st_size at +0x30, st_mtime at +0x40). 1 when it exists. */
int pc_stat(const char *root, const char *dir, const char *file, unsigned *mtime, unsigned *kb) {
    char full[PM_PATH];
    unsigned st[40];
    memset(st, 0, sizeof st);
    *mtime = *kb = 0;
    if (!pm_join(full, sizeof full, root, dir, file) || __xstat(3, full, st) != 0) return 0;
    *mtime = st[0x40 / 4];
    *kb = st[0x30 / 4] >> 10;
    return 1;
}

/* The audio files and .part files of a show folder, one callback each (the name, the audio's or .part's size in KB, 1 for a .part): the Shows page's totals. No .episodes is read. At most PM_ARCH_FILES files (a show with an archive may have that many). */
int pc_walk(const char *root, const char *dir, void (*cb)(void *ctx, const char *name, unsigned kb, int part),
            void *ctx) {
    char path[PM_PATH];
    unsigned st[40];
    void *d;
    char *ent;
    int n = 0;
    if (!pm_join(path, sizeof path, root, dir, (const char *)0) || !(d = opendir(path))) return 0;
    while (n < PM_ARCH_FILES && (ent = readdir(d)) != (char *)0) {
        const char *name = pm_name(ent);
        char full[PM_PATH];
        int part;
        if (!*name || name[0] == '.' || strlen(name) >= PC_FILE) continue;
        part = pm_part(name);
        if (!part && !pm_audio(name)) continue;
        memset(st, 0, sizeof st);
        if (pm_join(full, sizeof full, root, dir, name)) __xstat(3, full, st);
        cb(ctx, name, st[0x30 / 4] >> 10, part);
        ++n;
    }
    closedir(d);
    return n;
}

/* Whether the show has an archive (.archive: every item of the feed, written by the See All job). */
int pc_has_archive(const pc_show_t *show) {
    char root[PC_FILE + 20], path[PM_PATH];
    return pc_root(root) && pm_join(path, sizeof path, root, show->dir, ".archive") && !access(path, F_OK);
}

/* The room a list of the show needs (pc_load_show and pc_load_show_all): the PC_MAX_EPS entries of .episodes and every file the scan looks at that none of them names (PM_MAX_FILES; with an archive
 * PM_ARCH_FILES, which makes PC_LIST_MAX). A recent list always fits it, so it has every file and every entry of .episodes; a complete list is cut (pm_load) only when the archive, .episodes and
 * the files no entry names are more than PC_LIST_MAX episodes together. */
typedef char pm_list_max_is_the_recent_room[PC_LIST_MAX == PC_MAX_EPS + PM_ARCH_FILES ? 1 : -1];
int pc_all_cap(const pc_show_t *show) { return pc_has_archive(show) ? PC_LIST_MAX : PC_MAX_EPS + PM_MAX_FILES; }

/* A list of the show (all: the complete one) in a block of its own size (the caller frees it), *count entries; NULL without memory. */
pc_ep_t *pc_load_fit(const pc_show_t *show, int *count, int all) {
    int cap = pc_all_cap(show), n;
    pc_ep_t *list = calloc((unsigned)cap, sizeof *list), *fit;
    *count = 0;
    if (!list) return list;
    n = all ? pc_load_show_all(show, list, cap) : pc_load_show(show, list, cap);
    *count = n;
    if (n >= cap || !(fit = calloc((unsigned)(n ? n : 1), sizeof *fit))) return list;
    memcpy(fit, list, (unsigned)n * sizeof *fit);
    free(list);
    return fit;
}
pc_ep_t *pc_load_recent(const pc_show_t *show, int *count) { return pc_load_fit(show, count, 0); }

/* The archive's entries (at most room) parsed into eps after the nm entries of .episodes already there; one whose guid (or, with no guid, file name) a .episodes entry has is dropped, so the union holds an
 * episode once and the .episodes entry wins (it is the fresher, and keeps a started download's file name). Returns the entries now in eps (nm when the archive cannot be read). */
static int pm_add_archive(pc_ep_t *eps, int nm, int room, const char *path) {
    unsigned got;
    char *buf = m1_read_file(path, PC_ARCH_BYTES, &got);
    int na, i, j, n = nm;
    if (!buf) return nm;
    na = pc_parse_eps(buf, got, eps + nm, room);
    free(buf);
    for (i = 0; i < na; ++i) {
        const pc_ep_t *a = &eps[nm + i];
        int dup = 0;
        for (j = 0; j < nm && !dup; ++j)
            dup = a->guid ? eps[j].guid == a->guid : eps[j].file[0] && !strcmp(eps[j].file, a->file);
        if (!dup) {
            if (n != nm + i) memcpy(&eps[n], a, sizeof *a);
            ++n;
        }
    }
    return n;
}

/* The recent list of a show with an archive: a file (or .part) on the card that no .episodes entry names is an episode the refresh's window has passed (or one downloaded from the complete list), and its title, date,
 * description and url are in .archive. Those entries, and only those, are added after the nm entries of .episodes (room of them at most), so the recent list shows a downloaded old episode as it shows any other. The
 * archive is read only when such a file exists. Returns the entries now in eps. */
static int pm_add_archived_files(pc_ep_t *eps, int nm, int room, const pm_file_t *files, int nf, const char *path) {
    unsigned char *seen = calloc((unsigned)(nf ? nf : 1), 1);
    int i, j, need = 0, n = nm;
    unsigned got;
    char *buf;
    pc_ep_t *tmp;
    int na;
    if (!seen) return nm;
    for (i = 0; i < nm; ++i) {
        char part[PC_FILE + 8];
        if (!eps[i].file[0]) continue;
        if ((j = pm_find(files, nf, eps[i].file)) >= 0) seen[j] = 1;
        pm_cpy(part, sizeof part, eps[i].file);
        if (pm_cat(part, sizeof part, ".part") && (j = pm_find(files, nf, part)) >= 0) seen[j] = 1;
    }
    for (i = 0; i < nf; ++i) need |= !seen[i];
    if (!need || !(buf = m1_read_file(path, PC_ARCH_BYTES, &got))) {
        free(seen);
        return nm;
    }
    tmp = calloc(PC_ARCH_MAX, sizeof *tmp);
    na = tmp ? pc_parse_eps(buf, got, tmp, PC_ARCH_MAX) : 0;
    free(buf);
    for (i = 0; i < na && n < nm + room; ++i) {
        char part[PC_FILE + 8];
        int j1, j2 = -1, dup = 0;
        if (!tmp[i].file[0]) continue;
        j1 = pm_find(files, nf, tmp[i].file);
        pm_cpy(part, sizeof part, tmp[i].file);
        if (pm_cat(part, sizeof part, ".part")) j2 = pm_find(files, nf, part);
        if (!((j1 >= 0 && !seen[j1]) || (j2 >= 0 && !seen[j2]))) continue;
        for (j = 0; j < n && !dup; ++j)
            dup = tmp[i].guid ? eps[j].guid == tmp[i].guid : !strcmp(eps[j].file, tmp[i].file);
        if (!dup) memcpy(&eps[n++], &tmp[i], sizeof *eps);
    }
    free(tmp);
    free(seen);
    return n;
}

/* The list of a show: the .episodes entries (the newest PC_MAX_EPS) and the files on the card, merged and sorted in the show's order, the newest max kept. all: the complete list, the archive's entries too (the union
 * of .episodes and .archive, at most PC_LIST_MAX); otherwise the recent list, where a show with an archive adds from it only the entries of files on the card (pm_add_archived_files). out NULL: nothing is sorted or
 * copied and the count is returned (the number of episodes the complete list has). */
static int pm_load(const pc_show_t *show, pc_ep_t *out, int max, int all) {
    char root[PC_FILE + 20], path[PM_PATH];
    pm_file_t *files;
    pc_ep_t *work;
    unsigned *order, got;
    char *buf;
    int nf, nm = 0, n, i, arch = 0, wk, mf;
    if (!pc_root(root) || max <= 0) return 0;
    arch = pm_join(path, sizeof path, root, show->dir, ".archive") && !access(path, F_OK);
    mf =
        arch
            ? PM_ARCH_FILES
            : PM_MAX_FILES; /* (every episode of an archive can be a file on the card: a scan that stopped at PM_MAX_FILES left the rest as not downloaded) */
    files = calloc((unsigned)mf, sizeof *files);
    nf = files ? pm_files(root, show->dir, files, mf) : 0;
    wk = (all && arch ? PC_ALL_MAX + PC_MAX_EPS : PC_MAX_EPS) + nf +
         (!all && arch ? nf : 0); /* the entries .episodes holds, the archive's, the files found */
    work = calloc(
        1, (unsigned)wk *
               (sizeof *work +
                sizeof *order)); /* the entries, then the sort's index (one allocation: no list is returned unsorted) */
    if (!files || !work) {
        free(files);
        free(work);
        return 0;
    }
    if (pm_join(path, sizeof path, root, show->dir, ".episodes") &&
        (buf = m1_read_file(path, PM_META_MAX, &got)) != (char *)0) {
        nm = pc_parse_eps(buf, got, work, PC_MAX_EPS);
        free(buf);
    }
    if (arch && pm_join(path, sizeof path, root, show->dir, ".archive"))
        nm = all ? pm_add_archive(work, nm, PC_ARCH_MAX, path)
                 : pm_add_archived_files(work, nm, wk - nm - nf, files, nf, path);
    n = pm_merge(work, nm, wk, files, nf, root, show->dir);
    if (!out) {
        free(files);
        free(work);
        return n > max ? max : n;
    }
    order = (unsigned *)(work + wk);
    for (i = 0; i < n; ++i) order[i] = (unsigned)i;
    pm_sort_eps = work;
    pm_sort_name = nm == 0; /* no metadata entry: copied files only */
    pm_sort_old = show->hash ? pc_order_get(show->hash) : 0;
    cc_heapsort(order, (unsigned)n, pm_ep_cmp);
    /* More than max (pc_all_cap of room never cuts a recent list; a complete list only past PC_LIST_MAX episodes). Two things are kept before the rest. The newest episodes that are only in the
     * feed, up to PC_MAX_EPS of them (a refresh's window; half the room when max is smaller): a show with more files than the room would otherwise list no new episode at all, and Latest Episode
     * would be an old download. Then the episodes with a file on the card (downloaded, copied, a .part), so the newer ones that are not downloaded do not push a file out. The newest of each kind
     * first; the order changes the rows' order, never which are listed. */
    if (n > max) {
        int nloc = 0, nrem = 0, keep = PC_MAX_EPS < max / 2 ? PC_MAX_EPS : max / 2, m = 0;
        for (i = 0; i < n; ++i) nloc += work[i].state != PC_REMOTE;
        nrem = n - nloc;
        if (keep > nrem) keep = nrem;
        if (nloc > max - keep) nloc = max - keep;
        nrem = max - nloc;
        for (i = 0; i < n; ++i) { /* from the newest */
            unsigned *o = &order[pm_sort_old ? n - 1 - i : i];
            int *left = work[*o].state != PC_REMOTE ? &nloc : &nrem;
            if (*left)
                --*left;
            else
                *o = ~0u;
        }
        for (i = 0; i < n; ++i)
            if (order[i] != ~0u) order[m++] = order[i];
        n = m;
    }
    for (i = 0; i < n; ++i) memcpy(&out[i], &work[order[i]], sizeof *out);
    free(files);
    free(work);
    return n;
}

int pc_load_show(const pc_show_t *show, pc_ep_t *out, int max) { return pm_load(show, out, max, 0); }
int pc_load_show_all(const pc_show_t *show, pc_ep_t *out, int max) { return pm_load(show, out, max, 1); }
int pc_count_all(const pc_show_t *show) { return pm_load(show, (pc_ep_t *)0, PC_LIST_MAX, 1); }

static int pm_same(const char *a, const char *b, unsigned n) {
    while (n--)
        if (*a++ != *b++) return 0;
    return 1;
}

/* The entry of the file `name` in an .episodes text: the line whose f= field is exactly name, parsed into out (one pc_parse_eps record, through a copy of the line under the header). 1 when found. */
static int pm_find_file(const char *buf, unsigned n, const char *name, pc_ep_t *out) {
    static const char head[] = "M1PLUS-EPISODES 1\n";
    const char *p = buf, *stop = buf + n, *next;
    unsigned nl = strlen(name);
    while (p < stop) {
        unsigned len = m1_line(p, stop, &next), at = 0;
        for (; len && len <= PM_LINE_MAX && p[0] != '#' && at < len;) {
            const char *f = p + at;
            unsigned flen = 0;
            while (at + flen < len && f[flen] != '\t') ++flen;
            if (flen == nl + 2 && f[0] == 'f' && f[1] == '=' && pm_same(f + 2, name, nl)) {
                char *one = calloc(1, sizeof head + len + 1);
                int ok = 0;
                if (one) {
                    memcpy(one, head, sizeof head - 1);
                    memcpy(one + sizeof head - 1, p, len);
                    one[sizeof head - 1 + len] = '\n';
                    ok = pc_parse_eps(one, sizeof head + len, out, 1) == 1;
                    free(one);
                }
                return ok;
            }
            at += flen + 1;
        }
        p = next;
    }
    return 0;
}

int pc_ep_of(const char *path, pc_ep_t *out) {
    static const char *const files[] = {".episodes", ".archive"};
    const char *name = path, *q;
    char meta[PC_FILE * 2 + 40];
    unsigned dl, i, mtime = 0, kb = 0;
    memset(out, 0, sizeof *out);
    out->state = PC_LOCAL;
    if (!pc_is_path(path)) return 0;
    for (q = path; *q; ++q)
        if (*q == '/') name = q + 1;
    if (strlen(name) >= PC_FILE) return 0;
    dl = (unsigned)(name - path);
    if (dl + 10 >= sizeof meta) return 0;
    for (i = 0; i < 2; ++i) {
        unsigned got;
        char *buf;
        int hit;
        memcpy(meta, path, dl);
        pm_cpy(meta + dl, sizeof meta - dl, files[i]);
        buf = m1_read_file(meta, i ? PC_ARCH_BYTES : PM_META_MAX, &got);
        if (!buf) continue;
        hit = pm_find_file(buf, got, name, out);
        free(buf);
        if (hit) {
            pm_cpy(out->file, PC_FILE, name);
            if (!out->title[0]) pm_cpy(out->title, PC_TITLE, name);
            return 1;
        }
        memset(out, 0, sizeof *out);
        out->state = PC_LOCAL;
    }
    pm_cpy(out->file, PC_FILE, name);
    pm_cpy(out->title, PC_TITLE, name);
    memcpy(meta, path, dl - 1); /* the show folder: root up to its parent, then the folder's name */
    meta[dl - 1] = 0;
    for (q = meta, i = 0; *q; ++q)
        if (*q == '/') i = (unsigned)(q - meta);
    meta[i] = 0;
    if (pc_stat(meta, meta + i + 1, name, &mtime, &kb)) out->pub = mtime;
    return 0;
}

/* One line of an .episodes text read for the archive merge: whether it is an entry (as pc_parse_eps reads it), its guid hash (0: none), its file name's hash (0: none) and its date. */
static int pm_line_keys(const char *p, unsigned len, unsigned *guid, unsigned *file, unsigned *pub) {
    unsigned at = 0;
    int any = 0;
    *guid = *file = *pub = 0;
    if (!len || p[0] == '#' || len > PM_LINE_MAX) return 0;
    while (at < len) {
        const char *f = p + at;
        unsigned flen = 0;
        while (at + flen < len && f[flen] != '\t') ++flen;
        if (flen >= 2 && f[1] == '=') {
            unsigned vlen = flen - 2;
            if (f[0] == 'g')
                *guid = vlen ? pm_fnv_n(f + 2, vlen) : 0, any |= vlen != 0;
            else if (f[0] == 'p')
                *pub = pm_num(f + 2, vlen);
            else if (f[0] == 'f') {
                if (vlen && vlen < PC_FILE) *file = pm_fnv_n(f + 2, vlen), any = 1;
            } else if (f[0] == 't' || f[0] == 'u')
                any |= vlen != 0;
        }
        at += flen + 1;
    }
    return any;
}

#define PM_NEW_MAX 256 /* lines a refresh can add to the archive at once */

int pc_archive_merge(const char *eps, unsigned epsn, const char *old, unsigned oldn,
                     int (*put)(void *ctx, const char *data, unsigned n), void *ctx, int maxn, unsigned maxbytes) {
    const char *p, *stop, *next, *ep;
    const char *nl[PM_NEW_MAX];
    unsigned nlen[PM_NEW_MAX], npub[PM_NEW_MAX], *og, *of, bytes, nn = 0, no = 0, k, j;
    int lines = 0, emitted_new = 0;
    static const char head[] = "M1PLUS-EPISODES 1\n";
    if (!pm_header(old, oldn, "M1PLUS-EPISODES 1", &p) || !pm_header(eps, epsn, "M1PLUS-EPISODES 1", &ep)) return 0;
    og = calloc(2 * PC_ARCH_MAX, sizeof *og);
    if (!og) return -1;
    of = og + PC_ARCH_MAX;
    stop = old + oldn;
    for (; p < stop && no < PC_ARCH_MAX; p = next) { /* the archive's guids and file names */
        unsigned len = m1_line(p, stop, &next), g, f, d;
        if (pm_line_keys(p, len, &g, &f, &d)) og[no] = g, of[no] = f, ++no;
    }
    stop = eps + epsn;
    for (; ep < stop && nn < PM_NEW_MAX;
         ep = next) { /* the lines of the refreshed .episodes that the archive does not have */
        unsigned len = m1_line(ep, stop, &next), g, f, d;
        int dup = 0;
        if (!pm_line_keys(ep, len, &g, &f, &d)) continue;
        for (j = 0; j < no && !dup; ++j) dup = g ? og[j] == g : f && of[j] == f;
        for (j = 0; j < nn && !dup; ++j) { /* (a line twice in the refreshed text) */
            unsigned g2, f2, d2;
            pm_line_keys(nl[j], nlen[j], &g2, &f2, &d2);
            dup = g ? g2 == g : f && f2 == f;
        }
        if (dup) continue;
        for (k = nn; k > 0 && npub[k - 1] < d; --k) /* (newest first: an insertion sort, stable) */
            nl[k] = nl[k - 1], nlen[k] = nlen[k - 1], npub[k] = npub[k - 1];
        nl[k] = ep, nlen[k] = len, npub[k] = d, ++nn;
    }
    free(og);
    if (!nn) return 0;
    if (!put(ctx, head, sizeof head - 1)) return -1;
    bytes = sizeof head - 1;
    k = 0;
    stop = old + oldn;
    pm_header(old, oldn, "M1PLUS-EPISODES 1", &p);
    for (;; p = next) { /* the archive's lines, the new ones in front of the first older one */
        unsigned len = 0, g, f, d = 0;
        int entry = 0;
        if (p < stop) len = m1_line(p, stop, &next), entry = pm_line_keys(p, len, &g, &f, &d);
        while (k < nn && (p >= stop || (entry && npub[k] >= d)) && lines < maxn && bytes + nlen[k] + 1 <= maxbytes) {
            if (!put(ctx, nl[k], nlen[k]) || !put(ctx, "\n", 1)) return -1;
            bytes += nlen[k] + 1, ++lines, ++k, ++emitted_new;
        }
        if (p >= stop) break;
        if (entry) {
            if (lines >= maxn || bytes + len + 1 > maxbytes) break; /* (full: the oldest are dropped) */
            if (!put(ctx, p, len) || !put(ctx, "\n", 1)) return -1;
            bytes += len + 1, ++lines;
        }
    }
    return emitted_new;
}

/* ---------------------------------------------------------------------------
 * Paths, the cover picture
 */
int pc_is_path(const char *path) {
    static const char prefix[] = PM_ROOT "/podcasts/";
    const char *p;
    if (!pm_ieq_n(path, prefix, sizeof prefix - 1)) return 0;
    p = path + sizeof prefix - 1;
    while (*p && *p != '/') ++p;
    return *p == '/' && p[1] != 0 && p > path + sizeof prefix - 1;
}

int bk_is_path(const char *path) {
    static const char prefix[] = PM_ROOT "/audiobooks/";
    return pm_ieq_n(path, prefix, sizeof prefix - 1) && path[sizeof prefix - 1] && path[sizeof prefix - 1] != '/';
}

int pc_spoken_path(const char *path) { return pc_is_path(path) || bk_is_path(path); }

/* The book's key: pc_hash of "audiobooks/" and the book folder's name, or the loose file's name (a book of its own); never a podcast show's key. */
unsigned bk_book_of(const char *path) {
    static const char prefix[] = PM_ROOT "/audiobooks/", tag[] = "audiobooks/";
    const char *p;
    char name[sizeof tag + PC_FILE];
    unsigned n = 0;
    if (!bk_is_path(path)) return 0;
    p = path + sizeof prefix - 1;
    while (p[n] && p[n] != '/') ++n;
    memcpy(name, tag, sizeof tag - 1);
    pm_cpy_n(name + sizeof tag - 1, PC_FILE, p, (int)n);
    return pc_hash(name);
}

unsigned pc_show_of(const char *path) {
    static const char prefix[] = PM_ROOT "/podcasts/";
    const char *p;
    char name[PC_FILE];
    if (!pc_is_path(path)) return 0;
    p = path + sizeof prefix - 1;
    {
        unsigned n = 0;
        while (p[n] != '/') ++n;
        pm_cpy_n(name, sizeof name, p, (int)n);
    }
    return pc_hash(name);
}

/* The picture of an episode's show folder (the best of cover / folder .jpg .png .jpeg, the Shows page's choice) as "file://<path>" in url; NULL for a path that is not an
 * episode, a folder with no picture, one too big to decode (pc_cover_ok) or a url that does not fit. One readdir of the folder. */
const char *pc_show_cover(const char *path, char *url, unsigned size) {
    static const char prefix[] = PM_ROOT "/podcasts/";
    char dir[PM_PATH], best[PC_FILE];
    unsigned n = sizeof prefix - 1;
    int top = 99, rank;
    void *d;
    char *ent;
    if (!pc_is_path(path)) return (const char *)0;
    while (path[n] != '/') ++n;
    if (n >= sizeof dir) return (const char *)0;
    memcpy(dir, path, n), dir[n] = 0;
    if (!(d = opendir(dir))) return (const char *)0;
    best[0] = 0;
    while ((ent = readdir(d)) != (char *)0) {
        const char *name = pm_name(ent);
        if (strlen(name) >= PC_FILE) continue;
        rank = pm_cover_rank(name);
        if (rank >= 0 && rank < top) top = rank, pm_cpy(best, PC_FILE, name);
    }
    closedir(d);
    pm_cpy(url, size, "file://");
    if (!best[0] || !pm_cat(url, size, dir) || !pm_cat(url, size, "/") || !pm_cat(url, size, best) ||
        !pc_cover_ok(url + 7))
        return (const char *)0;
    return url;
}

static unsigned pm_be16(const unsigned char *b) { return (unsigned)b[0] << 8 | b[1]; }
static unsigned pm_be32(const unsigned char *b) {
    return (unsigned)b[0] << 24 | (unsigned)b[1] << 16 | (unsigned)b[2] << 8 | b[3];
}

int pc_pic_info(const char *path, unsigned *pw, unsigned *ph, unsigned *psof) {
    unsigned char b[32];
    unsigned w = 0, h = 0, sofm = 0;
    int kind = 0, steps = 0;
    void *f = fopen(path, "rb");
    *pw = *ph = *psof = 0;
    if (!f) return 0;
    if (fread(b, 1, 24, f) != 24) {
        fclose(f);
        return 0;
    }
    if (b[0] == 0x89 && b[1] == 'P' && b[2] == 'N' && b[3] == 'G') { /* PNG: IHDR's width and height at 16 and 20 */
        w = pm_be32(b + 16), h = pm_be32(b + 20), kind = 2;
    } else if (b[0] == 0xff && b[1] == 0xd8) { /* JPEG: the segments up to a start-of-frame */
        long at = 2;
        kind = 1;
        while (steps++ < 64) {
            unsigned len, marker;
            if (fseek(f, at, 0) || fread(b, 1, 4, f) != 4) break;
            if (b[0] != 0xff) break;
            marker = b[1];
            if (marker == 0xff) { /* fill byte */
                ++at;
                continue;
            }
            if (marker == 0xd8 || marker == 0x01 || (marker >= 0xd0 && marker <= 0xd7)) {
                at += 2;
                continue;
            }
            len = pm_be16(b + 2);
            if (marker == 0xd9 || marker == 0xda || len < 2) break;
            if (marker >= 0xc0 && marker <= 0xcf && marker != 0xc4 && marker != 0xc8 && marker != 0xcc) {
                unsigned char sof[5];
                if (fseek(f, at + 5, 0) || fread(sof, 1, 4, f) != 4) break;
                h = pm_be16(sof), w = pm_be16(sof + 2), sofm = marker;
                break;
            }
            at += 2 + len;
        }
    }
    fclose(f);
    *pw = w, *ph = h, *psof = sofm;
    return kind;
}

int pc_cover_ok(const char *path) {
    unsigned w, h, sof;
    pc_pic_info(path, &w, &h, &sof);
    return w && h && w <= 8192 && h <= 8192 && w * h <= PC_COVER_MAX_PX;
}

/* ---------------------------------------------------------------------------
 * The ring of places, on the card: PM_RING_FILE is "PCR1", the slot count (a word), then the slots, most recent first
 */
typedef struct {
    unsigned hash, pos, len, flags; /* flags: 1 = played */
} slot_t;

static struct {
    slot_t *s;
    unsigned n;
    int loaded, dirty;
    unsigned rev;
} pm __attribute__((section(".scratch")));

static struct {
    unsigned cur; /* ring key of the episode the player is on (0: not a podcast) */
    int pos, len; /* what the last look saw */
    int pend; /* a jump to pend_pos is due */
    unsigned pend_pos, pend_ms, hold_ms;
    unsigned
        again_ms; /* until then the player's second may still be the one of before a restart of the same episode (pc_restart) */
    unsigned save_ms;
    unsigned
        apply_ms; /* when the page last set the speed for an episode about to start (the music of before is seen playing until it does) */
    int book; /* the episode in cur is an audiobook part */
    int speed_on, orig; /* we changed playspeed_mode; the mode it was */
} pcs __attribute__((section(".scratch")));

static void pm_ring_load(void) {
    unsigned head[2];
    int fd;
    if (pm.loaded) return;
    pm.loaded = 1;
    pm.s = calloc(PC_RING_SLOTS, sizeof *pm.s);
    if (!pm.s) return;
    fd = open(PM_RING_FILE, O_RDONLY, 0);
    if (fd < 0) return;
    if (read(fd, head, 8) == 8 && head[0] == 0x31524350u && head[1] <= PC_RING_SLOTS && /* "PCR1" */
        read(fd, pm.s, head[1] * sizeof *pm.s) == (int)(head[1] * sizeof *pm.s))
        pm.n = head[1];
    close(fd);
}

void pc_flush(void) {
    unsigned head[2];
    if (!pm.dirty || !pm.s) return;
    head[0] = 0x31524350u, head[1] = pm.n;
    if (m1_card_write(PM_STATE_DIR, PM_RING_FILE, head, 8, pm.s, pm.n * (unsigned)sizeof *pm.s) == 0)
        pm.dirty = 0; /* a failed write is tried again with the next change */
    pcs.save_ms = time_now_ms();
}

static int pm_find_slot(unsigned hash) {
    unsigned i;
    for (i = 0; i < pm.n; ++i)
        if (pm.s[i].hash == hash) return (int)i;
    return -1;
}

/* The slot of hash at the front of the ring (made if it is not there: the oldest goes when the ring is full). */
static slot_t *pm_front(unsigned hash, int create) {
    int at = pm_find_slot(hash);
    slot_t keep;
    if (at < 0 && !create) return (slot_t *)0;
    if (at < 0) {
        memset(&keep, 0, sizeof keep);
        keep.hash = hash;
        if (pm.n < PC_RING_SLOTS) ++pm.n;
        at = (int)pm.n - 1;
    } else
        memcpy(&keep, &pm.s[at], sizeof keep);
    if (at > 0) memmove(&pm.s[1], &pm.s[0], (unsigned)at * sizeof *pm.s);
    memcpy(&pm.s[0], &keep, sizeof keep);
    return &pm.s[0];
}

int pc_state(unsigned hash, unsigned *pos, unsigned *len) {
    int at;
    pm_ring_load();
    at = pm.s ? pm_find_slot(hash) : -1;
    *pos = *len = 0;
    if (at < 0) return PC_NEW;
    *pos = pm.s[at].pos, *len = pm.s[at].len;
    if (pm.s[at].flags & 1) return PC_DONE;
    return pm.s[at].pos ? PC_PROGRESS : PC_NEW;
}

unsigned pc_rev(void) { return pm.rev; }

/* The place of an episode seen at pos of len seconds: near its end it is played, near its start nothing is kept, else the place. */
static void pm_set(unsigned hash, unsigned pos, unsigned len, int book) {
    slot_t *s;
    pm_ring_load();
    if (!pm.s) return;
    if (len && (pos + PC_EDGE_S >= len ||
                (!book &&
                 pos * 100u >=
                     len * 95u))) { /* played (a book part only within 30 s of its end: 5 % of a 10 h file is 30 min) */
        s = pm_front(hash, 1);
        if (s->flags == 1 && !s->pos && s->len == len) return;
        s->pos = 0, s->flags = 1, s->len = len;
    } else if (
        pos <
        PC_EDGE_S) { /* the first seconds are not a place: nothing is saved (one saved before stays: a jump to it may be due, or the episode was only restarted) */
        return;
    } else {
        s = pm_front(hash, 1);
        if (s->pos == pos && s->len == len && !s->flags) return;
        s->pos = pos, s->len = len, s->flags = 0;
    }
    pm.dirty = 1;
    ++pm.rev;
}

void pc_mark(unsigned hash, int played) {
    pc_mark_hold(hash, played);
    pc_flush();
}

void pc_mark_hold(unsigned hash, int played) {
    int at;
    pm_ring_load();
    if (!pm.s) return;
    at = pm_find_slot(hash);
    if (played) {
        slot_t *s = pm_front(hash, 1);
        s->pos = 0, s->flags = 1;
    } else if (at >= 0) { /* new again: the slot goes */
        memmove(&pm.s[at], &pm.s[at + 1], (pm.n - (unsigned)at - 1) * sizeof *pm.s);
        --pm.n;
    } else
        return;
    pm.dirty = 1;
    ++pm.rev;
}

static void pm_leave(void);

void pc_restart(unsigned hash) {
    int at;
    pm_ring_load();
    at = pm.s ? pm_find_slot(hash) : -1;
    if (hash && hash == pcs.cur) {
        /* The episode the player is on starts again: pc_note sees a new start (the jump). Its place is kept as a track change keeps it, but only over a place:
         * a played mark or no slot (marked new) is the listener's word since the last look, and the episode starts from the beginning. */
        if (at >= 0 && !(pm.s[at].flags & 1)) pm_leave();
        pcs.cur = 0;
        pcs.again_ms = time_now_ms() + PC_AGAIN_MS;
        at = pm.s ? pm_find_slot(hash) : -1;
    }
    if (at >= 0 && (pm.s[at].flags & 1)) pc_mark(hash, 0);
}

/* The episodes partly played, the most recently played first (the ring is kept in that order: every place noted moves its slot to the front): the Shows page's Continue Listening. The first PM_CONT_SCAN
 * places that are in progress (a place, not played) are looked for among the shows' files, one pc_load_show per show with a file, stopping when every candidate is found; one that is on no show
 * (its file is gone) is skipped. At most max items go to out. */
#define PM_CONT_SCAN 12
int pc_continue(const pc_show_t *shows, int nshows, pc_cont_t *out, int max) {
    pc_cont_t cand[PM_CONT_SCAN];
    char got[PM_CONT_SCAN];
    unsigned i, nc = 0, left;
    int s, k, n = 0;
    pm_ring_load();
    for (i = 0; pm.s && i < pm.n && nc < PM_CONT_SCAN; ++i) {
        const slot_t *t = &pm.s[i];
        if ((t->flags & 1) || !t->pos) continue;
        memset(&cand[nc], 0, sizeof cand[nc]);
        cand[nc].hash = t->hash, cand[nc].pos = t->pos, cand[nc].len = t->len;
        got[nc++] = 0;
    }
    if (!nc || max <= 0) return 0;
    left = nc;
    for (s = 0; s < nshows && left; ++s) {
        int cnt;
        pc_ep_t *
            all; /* (the recent list: every file of the show is in it, a downloaded old episode of an archive show too) */
        if (!shows[s].count || !(all = pc_load_recent(&shows[s], &cnt))) continue;
        for (k = 0; k < cnt && left; ++k) {
            if (all[k].state != PC_LOCAL || !all[k].hash) continue;
            for (i = 0; i < nc; ++i)
                if (!got[i] && cand[i].hash == all[k].hash) {
                    got[i] = 1, --left;
                    cand[i].show = s;
                    pm_cpy(cand[i].file, PC_FILE, all[k].file);
                    pm_cpy(cand[i].title, PC_TITLE, all[k].title);
                }
        }
        free(all);
    }
    for (i = 0; i < nc && n < max; ++i)
        if (got[i]) memcpy(&out[n++], &cand[i], sizeof *out);
    return n;
}

/* ---------------------------------------------------------------------------
 * Speed per show
 */
/* A small table of (show hash, value) pairs in a file on the card: magic, count, then the pairs. The speed table (PCS1) and the episode order table (PCO1) share the code and the slot count. */
typedef struct {
    int loaded;
    unsigned w[2 + PC_SPEED_SLOTS * 2]; /* magic, count, then the pairs (a magic of 0: no table) */
} pm_tab_t;

#define PM_TAB_SPEED 0
#define PM_TAB_ORDER 1
static pm_tab_t pm_tabs[2] __attribute__((section(".scratch")));

static unsigned pm_tab_magic(int k) { return k == PM_TAB_SPEED ? 0x31534350u : 0x314f4350u; } /* "PCS1", "PCO1" */
static const char *pm_tab_file(int k) { return k == PM_TAB_SPEED ? PM_SPEED_FILE : PM_ORDER_FILE; }

static void pm_tab_load(int k) {
    pm_tab_t *t = &pm_tabs[k];
    int fd;
    unsigned head[2];
    if (t->loaded) return;
    t->loaded = 1;
    fd = open(pm_tab_file(k), O_RDONLY, 0);
    if (fd < 0) return;
    if (read(fd, head, 8) == 8 && head[0] == pm_tab_magic(k) && head[1] <= PC_SPEED_SLOTS &&
        read(fd, t->w + 2, head[1] * 8) == (int)(head[1] * 8))
        t->w[0] = head[0], t->w[1] = head[1];
    close(fd);
}

/* The value kept for show, else -1 (a value of max or more is not one: the caller's default). */
static int pm_tab_get(int k, unsigned show, unsigned max) {
    pm_tab_t *t = &pm_tabs[k];
    unsigned i;
    pm_tab_load(k);
    if (t->w[0] != pm_tab_magic(k)) return -1;
    for (i = 0; i < t->w[1]; ++i)
        if (t->w[2 + 2 * i] == show) return t->w[3 + 2 * i] < max ? (int)t->w[3 + 2 * i] : -1;
    return -1;
}

/* Kept and saved at once; 0 when the card could not take it (the old table stays). A new show past the slot count pushes the oldest out. */
static int pm_tab_set(int k, unsigned show, unsigned value) {
    pm_tab_t *t = &pm_tabs[k];
    unsigned i, at;
    unsigned saved[2 + PC_SPEED_SLOTS * 2];
    pm_tab_load(k);
    memcpy(saved, t->w, sizeof saved);
    if (t->w[0] != pm_tab_magic(k)) t->w[0] = pm_tab_magic(k), t->w[1] = 0;
    for (at = 0; at < t->w[1] && t->w[2 + 2 * at] != show; ++at) {
    }
    if (at == t->w[1]) { /* a new show: the oldest goes when the table is full */
        if (t->w[1] < PC_SPEED_SLOTS)
            ++t->w[1];
        else
            for (i = 1; i < t->w[1]; ++i)
                t->w[2 + 2 * (i - 1)] = t->w[2 + 2 * i], t->w[3 + 2 * (i - 1)] = t->w[3 + 2 * i];
        at = t->w[1] - 1;
    }
    t->w[2 + 2 * at] = show, t->w[3 + 2 * at] = value;
    if (m1_card_write(PM_STATE_DIR, pm_tab_file(k), t->w, 8, t->w + 2, t->w[1] * 8) == 0) return 1;
    memcpy(t->w, saved, sizeof saved); /* not saved: the old table stays */
    return 0;
}

int pc_speed_get(unsigned show) {
    int v = pm_tab_get(PM_TAB_SPEED, show, PC_SPEEDS);
    return v < 0 ? 0 : v;
}

int pc_speed_set(unsigned show, int mode) {
    if (mode < 0 || mode >= PC_SPEEDS || !show) return 0;
    return pm_tab_set(PM_TAB_SPEED, show, (unsigned)mode);
}

/* The episode order of a show: 0 newest first (the default), 1 oldest first. */
int pc_order_get(unsigned show) {
    int v = pm_tab_get(PM_TAB_ORDER, show, 2);
    return v < 0 ? 0 : v;
}

int pc_order_set(unsigned show, int order) {
    if (order < 0 || order > 1 || !show) return 0;
    return pm_tab_set(PM_TAB_ORDER, show, (unsigned)order);
}

void pc_speed_apply(unsigned show) {
    int mode = pc_speed_get(show), cur = *(volatile int *)PLAYSPEED_MODE;
    if (!pcs.speed_on) pcs.orig = cur;
    if (mode != cur) {
        *(volatile int *)PLAYSPEED_MODE =
            mode; /* what the stock Multiple Speed page shows and config_mplayer sends at the next player set-up */
        mclSetPlaySpeed(mode);
    }
    pcs.speed_on = mode != pcs.orig;
    pcs.apply_ms = time_now_ms();
}

static void pm_speed_back(void) {
    if (!pcs.speed_on) return;
    pcs.speed_on = 0;
    *(volatile int *)PLAYSPEED_MODE = pcs.orig;
    mclSetPlaySpeed(pcs.orig);
}

/* Hook 42: save_memoryplay_info's mclGetPlayType (0x4e37b4). Spoken audio plays as the Songs class (0xf001, so the Queue page's Clear works), but boot's memeory_startplayer reloads
 * a class 1 track's folder from disk and, for 0xf001, runs getAllMusic, which never holds an episode or a book part. The saved record keeps type 1 for a spoken path. Bounded, no
 * allocation; any other type, and a track that is not spoken, saves stock's value. */
int pc_mem_type(void) {
    int t = mclGetPlayType();
    void *rec;
    if (t == CLASS_ALL_SONGS && (rec = cc_playing()) && pc_spoken_path(cc_str(rec, REC_PATH))) return 1;
    return t;
}

/* ---------------------------------------------------------------------------
 * The tag reader's hook (the one hook of Podcasts; docs/modules/podcasts.md). Stock get_id3info (0x4e05c4) fills playsong_id3info (0xa11ffc: album +0x404, artist
 * +0x504, title +0x684) from the FILE'S TAGS (toolsGetMusicInfo 0x5f0828, taglib; the record's own strings are used only when the CUE flag is set), then copies the parsed path
 * into the struct's cache key (`jalr strcpy` at 0x4e07b8) and, after it, builds song_name / song_artist from the struct: an empty title becomes the file name, an empty
 * artist "Unknown". Every fresh parse passes that strcpy. It is replaced by `jal pc_id3_path` (q2-pod's ID3_PATH, tools/build.py, ringnav_id3_path): the delay slot still loads
 * a1 = the record's path, a0 = the struct, s0 = the record. The function does exactly stock's strcpy and then, for a path under /mnt/mmc/Podcasts/ only, puts the episode and the
 * show where the tags were; stock's own code after the site copies them to song_name / song_artist, Now Playing and the mini bar show them.
 * Reachable at boot (Memory Playback starts a track): so a plain path costs the copy and one prefix test, and the kill switch is looked at only for a podcast path.
 */
static int pm_empty_or_unknown(const char *s) { return !*s || !strcmp(s, "Unknown"); }

__attribute__((noinline)) char *pc_id3_path(char *info, const char *path) {
    char *title = info + 0x684, *artist = info + 0x504, *album = info + 0x404, show[PC_FILE];
    void *rec;
    const char *s, *p;
    unsigned n = 0;
    while (n < 0x3ff && path[n])
        info[n] = path[n], ++n; /* stock: strcpy(info, path); the field is 0x400 bytes (the CUE start follows it) */
    info[n] = 0;
    if (!pc_is_path(path)) {
        scrobble_started(
            info,
            path); /* music: a track starts (patch/scrobble.c; the player is not asked, and a file is written only for the track before when it becomes a listen at its end) */
        return info;
    }
    if (home_off()) return info;
    p = path + sizeof PM_ROOT "/podcasts/" - 1;
    for (n = 0; p[n] != '/'; ++n) {
    }
    pm_cpy_n(show, sizeof show, p, (int)n);
    rec = cc_playing();
    if (rec && strcmp(cc_str(rec, REC_PATH), path))
        rec = (void *)0; /* (the record get_id3info read is the playing one; anything else is not trusted) */
    s = rec ? cc_str(rec, REC_ARTIST) : "";
    if (rec && *cc_str(rec, REC_TITLE) &&
        !pm_empty_or_unknown(s)) { /* our own record: the episode title from .episodes (else the file name), the show */
        pm_cpy(title, 0x200, cc_str(rec, REC_TITLE));
        pm_cpy(artist, 0x100, s);
        s = cc_str(rec, REC_ALBUM);
        pm_cpy(album, 0x100, *s ? s : artist);
        return info;
    }
    if (pm_empty_or_unknown(artist))
        pm_cpy(artist, 0x100, show); /* the tags as stock had them, the show for what they lack */
    if (!*album) pm_cpy(album, 0x100, artist);
    return info;
}

/* ---------------------------------------------------------------------------
 * The timer hook
 */

/* The episode that was playing is over (the track changed or stopped): what was last seen is its place; near the end it is played. */
static void pm_leave(void) {
    if (pcs.len > 0 && !pcs.pend) pm_set(pcs.cur, (unsigned)pcs.pos, (unsigned)pcs.len, pcs.book);
    pc_flush();
}

void pc_note(void *t) {
    const char *path = t ? cc_str(t, REC_PATH) : "";
    unsigned h = pc_spoken_path(path) ? pc_hash(path) : 0, now;
    int pos = 0, len = 0;
    if (!h && !pcs.cur && !pcs.speed_on) return; /* music, as before: nothing to look at */
    now = time_now_ms();
    if (h != pcs.cur) {
        if (pcs.cur) pm_leave();
        pcs.cur = h, pcs.pos = pcs.len = 0, pcs.pend = 0, pcs.book = bk_is_path(path);
        if (h) {
            unsigned p, l;
            pc_speed_apply(pcs.book ? bk_book_of(path) : pc_show_of(path));
            if (pc_state(h, &p, &l) == PC_PROGRESS && p >= PC_EDGE_S) pcs.pend = 1, pcs.pend_pos = p, pcs.pend_ms = now;
        }
    }
    if (!h) { /* music again: the speed we changed goes back, unless the page has just set one for an episode that has not started yet */
        if (pcs.speed_on && now - pcs.apply_ms > PC_SEEK_WAIT_MS) pm_speed_back();
        return;
    }
    if (get_playtimeandlength(&pos, &len) != 1 || len <= 0 || pos < 0) return;
    if (pcs.again_ms && (int)(now - pcs.again_ms) >= 0) pcs.again_ms = 0;
    if (pcs.again_ms && (!pcs.pend || (unsigned)pos >= pcs.pend_pos))
        return; /* the same episode was just started again: this second may be the old one until the player has restarted (not a place to record, not a reason to give the jump up) */
    if (pcs.pend) { /* the saved place: jump to it once, while the episode has just started and plays; meanwhile nothing is recorded (the first seconds would forget it) */
        if (now - pcs.pend_ms > PC_SEEK_WAIT_MS || (unsigned)pos >= pcs.pend_pos)
            pcs.pend = 0;
        else if (pos >= 1 && pos < PC_SEEK_MAX && mclGetPlayStatus() == MB_PLAYING) {
            seek_time((int)pcs.pend_pos);
            pcs.pend = 0;
            pcs.hold_ms = now + 2000;
        }
        if (pcs.pend) return;
    }
    if (pcs.hold_ms && (int)(now - pcs.hold_ms) < 0)
        return; /* just jumped: the player's second may still be the old one */
    pcs.hold_ms = 0;
    pcs.pos = pos, pcs.len = len;
    pm_set(h, (unsigned)pos, (unsigned)len, pcs.book);
    if (pm.dirty && (now - pcs.save_ms >= PC_SAVE_MS || mclGetPlayStatus() != MB_PLAYING)) pc_flush();
}

/* ---------------------------------------------------------------------------
 * Shuffle: a queue without the podcast files
 */
void *pc_strip(void *queue, int *idx) {
    unsigned n = queue ? deque_size(queue) : 0, i, any = 0;
    void *out;
    int at = -1;
    for (i = 0; i < n; ++i) any += pc_spoken_path(cc_str(deque_at(queue, i), REC_PATH));
    if (!any) return queue;
    out = _create_deque("stSongInfo");
    if (out) {
        deque_init(out);
        for (i = 0; i < n; ++i) {
            void *r = deque_at(queue, i);
            if (pc_spoken_path(cc_str(r, REC_PATH))) continue;
            if (at < 0 && (int)i >= *idx) at = (int)deque_size(out);
            _deque_push_back(out, r);
        }
        if (at < 0 && deque_size(out)) at = 0;
    }
    deque_destroy(queue);
    if (out && at < 0) {
        deque_destroy(out);
        out = (void *)0;
    }
    *idx = at < 0 ? 0 : at;
    return out;
}

/* ---------------------------------------------------------------------------
 * The Library query filter (docs/modules/payload.md hook 6). Every Library list (Songs, Albums, Artists, Genres, Composers, Hi-Res, Recently Added, the search, an album's and an
 * artist's songs, Cover Flow's source, Memory Playback's queue) is a `select ... from songtable ...` that stock formats with sprintf and runs through toolsQueryDbTable (0x5f29a4) or
 * toolsQueryDbTableAndSort (0x5f2bd4, the Songs title sorts). Both prologues are hooked (q2-pod's dbquery / sorted_query, ringnav_library_query); the podcast filter applies
 * BEFORE stock's grouping, so an album shared by music and an episode keeps the music row (its artwork) and untagged episodes add no Unknown rows. The filter is
 * on for every such query (q2-pod scopes it with a flag because its Cover Flow and Folders also read songtable; here nothing needs the episodes: our Podcasts pages and Folder play
 * list directories, the other tables (myfav, the recents, the playlists) are not songtable, and the scan's duplicate check is its own sqlite3_exec). The path test is SQLite's LIKE (case
 * insensitive for ASCII), bounded by the slash: '/mnt/mmc/Podcasts Extra/' and '/mnt/mmc/Music/Podcasts/' stay (and the same for Audiobooks). Anything that is not a plain songtable select, or does not fit, goes to stock
 * untouched; no file I/O, no allocation, a 1 KB buffer on the caller's stack. Album lists and an album's own tracks join the filter to their WHERE so the first track leads (below);
 * other statements read the table through a filtered subquery.
 */
#define PQ_BUF 1024
#define PQ_MUSIC \
    "ifnull(fileurl,'') not like '" PM_ROOT "/podcasts/%' and ifnull(fileurl,'') not like '" PM_ROOT "/audiobooks/%'"
static const char pq_head[] = " from (select * from songtable where " PQ_MUSIC ")";
/* An album list (getAllAlbum, getAlbumBy*, SearchAlbumByName): stock's text is "select <columns> from songtable[ where <condition>] group by album COLLATE NOCASE". */
static const char pq_where[] = " where ", pq_group[] = " group by album COLLATE NOCASE";
/* An album is its first track: lowest track number, an untagged one (NULL or <= 0) after the tagged, then the lowest path (NULL first, then BINARY). The list's one min() gives
 * the bare columns (id, songer, fileurl) the row of that minimum (SQLite's documented bare-column rule, checked on the device's 3.19.3 amalgamation); it sits in HAVING so the
 * column list, whose count stock's callbacks check (getAllAlbum's 0x4e9a08 wants 4, getAlbumByGenre's list has 5), stays stock's, and printf is never NULL, so no group is dropped.
 * The key is fixed width before the path: "%08x" of track + 2^31 sorts a signed 32-bit track numerically, which stock always stores (its INSERT formats track with %d).
 * One sort, the grouping's, instead of an ordered copy of the whole table. */
static const char pq_having[] = " having min(printf('%d%08x%d%s',ifnull(track,0)<=0,ifnull(track,0)+2147483648,"
                                "fileurl is not null,fileurl)) is not null";
/* An album's own tracks (getMusicByAlbum and the ...AndSonger/AlbumSonger/Composer/Genre variants: `where album=""`, `where album like '...'[ and ...]`), first track first */
static const char pq_album[] = "select * from songtable where ";
static const char pq_order[] = " order by (ifnull(track,0)<=0), ifnull(track,0), fileurl";

/* The Favourites list (getAllFav, 0x4eca9c: exactly "select * from myfav") is music only (no episodes, no book parts); the Saved page (patch/podcasts.c) asks for the same statement with pc_saved_scope set around its
 * loadLocalClassList(0xf00a) and gets the episodes only, the last saved first. Stock's own star adds and removes the episodes (myfav), so Saved is a view of that table. */
unsigned char pc_saved_scope __attribute__((section(".scratch")));
static const char pq_fav_sql[] = "select * from myfav";
static const char pq_fav_music[] = "select * from myfav where " PQ_MUSIC;
static const char pq_fav_saved[] =
    "select * from myfav where ifnull(fileurl,'') like '" PM_ROOT "/podcasts/%' order by id desc";

/* The genre split's per-tag queries (patch/genresplit.c gs_tracks) set this to the whole raw tag around its loadLocalClassList(0xff09): stock's `style like '<tag cut to 127 bytes>'` is
 * then asked as `style='<tag>' COLLATE NOCASE`, so a `_` or `%` in the tag is no wildcard and a long tag is not cut. NULL otherwise. */
const char *pc_genre_exact __attribute__((section(".scratch")));
static const char pq_genre_like[] = "select * from songtable where style like '";

/* 1 when the n bytes at a are b's */
static int pq_eq(const char *a, const char *b, unsigned n) {
    while (n && *a == *b) ++a, ++b, --n;
    return !n;
}

/* n bytes of s appended at *at; 0 when they would leave no room for the NUL */
static int pq_put(char *out, unsigned *at, const char *s, unsigned n) {
    if (n >= PQ_BUF - *at) return 0;
    memcpy(out + *at, s, n);
    *at += n;
    return 1;
}

/* sql with the podcast filter, in out; 0 when sql is not a songtable select or does not fit. The Favourites statement is replaced whole (above). */
static char *pq_filter(char *out, const char *sql) {
    static const char tbl[] = " from songtable", sel[] = "select ";
    unsigned i, n, at = 0, end, semi, g = sizeof pq_group - 1, w = sizeof pq_where - 1, a = sizeof pq_album - 1;
    const char *rest;
    int ok;
    if (!sql) return 0;
    for (i = 0; i < sizeof pq_fav_sql && sql[i] == pq_fav_sql[i]; ++i) {
    }
    if (i == sizeof pq_fav_sql) {
        if (pc_saved_scope)
            memcpy(out, pq_fav_saved, sizeof pq_fav_saved);
        else
            memcpy(out, pq_fav_music, sizeof pq_fav_music);
        return out;
    }
    if (!pq_eq(sql, sel, sizeof sel - 1)) return 0;
    if (pc_genre_exact && pq_eq(sql, pq_genre_like, sizeof pq_genre_like - 1)) {
        static const char head[] = "select * from songtable where style='", tail[] = "' COLLATE NOCASE and " PQ_MUSIC;
        const char *t = pc_genre_exact;
        ok = pq_put(out, &at, head, sizeof head - 1);
        for (; ok && *t; ++t) ok = pq_put(out, &at, t, 1) && (*t != '\'' || pq_put(out, &at, t, 1));
        if (!ok || !pq_put(out, &at, tail, sizeof tail)) return 0; /* (the NUL too: it fits or stock's text runs) */
        return out;
    }
    for (n = 0; sql[n]; ++n) {
        for (i = 0; i < sizeof tbl - 1 && sql[n + i] == tbl[i]; ++i) {
        }
        if (i == sizeof tbl - 1 && (sql[n + i] == 0 || sql[n + i] == ' ' || sql[n + i] == ';')) break;
    }
    if (!sql[n]) return 0;
    rest = sql + n + sizeof tbl - 1;
    end = strlen(rest);
    semi = end && rest[end - 1] == ';'; /* stock's trailing ';' stays last */
    end -= semi;
    for (i = 0; i < n && sql[i] != '('; ++i) {
    }
    if (i == n && end >= g && pq_eq(rest + end - g, pq_group, g) &&
        (end == g || (end > g + w && pq_eq(rest, pq_where, w)))) {
        /* select <columns> from songtable where [(<condition>) and ]<filter> group by album COLLATE NOCASE having min(<key>) is not null[;] */
        ok = pq_put(out, &at, sql, n + sizeof tbl - 1) && pq_put(out, &at, pq_where, w);
        if (end > g)
            ok = ok && pq_put(out, &at, "(", 1) && pq_put(out, &at, rest + w, end - g - w) &&
                 pq_put(out, &at, ") and ", 6);
        ok = ok && pq_put(out, &at, PQ_MUSIC, sizeof PQ_MUSIC - 1) && pq_put(out, &at, pq_group, g) &&
             pq_put(out, &at, pq_having, sizeof pq_having - 1);
    } else if (pq_eq(sql, pq_album, a) && pq_eq(sql + a, "album", 5) && sql[a + 5] != 's') {
        /* select * from songtable where (<condition>) and <filter> order by <first track first>[;] */
        ok = pq_put(out, &at, pq_album, a) && pq_put(out, &at, "(", 1) &&
             pq_put(out, &at, sql + a, n + sizeof tbl - 1 + end - a) && pq_put(out, &at, ") and ", 6) &&
             pq_put(out, &at, PQ_MUSIC, sizeof PQ_MUSIC - 1) && pq_put(out, &at, pq_order, sizeof pq_order - 1);
    } else {
        ok = pq_put(out, &at, sql, n) && pq_put(out, &at, pq_head, sizeof pq_head - 1) && pq_put(out, &at, rest, end);
    }
    if (!ok || !pq_put(out, &at, rest + end, semi)) return 0;
    out[at] = 0;
    return out;
}

__attribute__((noinline)) int pc_library_query(const char *db, const char *sql, void *row, int sort) {
    char buf[PQ_BUF];
    const char *s = pq_filter(buf, sql);
    return stock_dbquery_trampoline(db, s ? s : sql, row, sort);
}

__attribute__((noinline)) int pc_sorted_query(const char *db, const char *sql, void *row, int sort) {
    char buf[PQ_BUF];
    const char *s = pq_filter(buf, sql);
    return stock_sorted_query_trampoline(db, s ? s : sql, row, sort);
}

/* The place of a key in the resume ring: 0 the most recently played, 1 the one before, ...; -1 when the ring has none (Audiobooks: the part a book was last on). */
int pc_recent_rank(unsigned hash) {
    pm_ring_load();
    return pm.s ? pm_find_slot(hash) : -1;
}
