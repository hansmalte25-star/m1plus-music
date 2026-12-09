# Daily Mix

**Sources:** `patch/dailymix.c`, `patch/menu.c` (`menu_daily`), `tools/pod_ui.py` (`daily()`,
`build_dailymix_page`), `tools/pod_pages.py` (`ACT_DAILY`, `ACT_REGEN`), `tools/mod_icons.py`
(`DAILY`), models `tools/pod_dailymix.py` and `tools/pod_mix.py`, constants `DM_*`, `MIX_*`, `DP_*`
in `offsets.inc`, texts in `pod_i18n.py`.

The Home menu shows a Daily Mix card above Recently Played. Its black frame, heading, English subtitle and three coloured tiles reproduce the supplied design at native display size. The **Playlist** tile opens the existing Add to Playlist picker for all available mix songs in mix order, **Shuffle** starts the current mix in random order, and **Remix** regenerates it in place. Tapping the rest of the card opens the detail page. The mix is a file of song paths; tracks are added to stock playlists only by explicit user action.

No new stock hook or boot work. Widget events and the existing Home timer drive the job.

## Layout

`pod_daily` is 310 x 142, hidden and insensitive until a mix exists and the switch is on. The 296 x 126 reference background `dm_home` sits at (12,8), with three 88 x 49 native buttons at section x 22, 116 and 210, y 74. The background and normal/pressed tile PNGs are kept in `assets/daily-home`, copied by `mod_icons.py` into the image asset set. The Home subtitle is a native English-only label; the three English tile labels remain in their original artwork. The detailed playlist page generates its own gradient from the stored tones and seed; Home never generates or reads a derived bitmap.

The refresh glyph pulses while the job runs, updating only that widget and only when its opacity changes. The fixed status row says “Updating…” while a refresh is running. After a successful manual refresh, a fixed, insensitive row below the tiles shows a green check and “Updated just now” in place of the stock toast. The row clears after three seconds or on leaving Home. It never changes the section size or shifts the shelf below it.

## Files

Everything lives on the card, so a mix follows its card:

- `CARD_DIR` `/mnt/mmc/.m1plus` (hidden) and `daily-mix/` in it hold `tracks`.
- **No card, no mix.** `m1_card_mounted` (`patch/common.c`) is checked before every read and write
  and before a job is wanted. With the card out the section stays hidden and nothing is written.
- A card swap shows that card's own mix, or makes one after `DM_START_MS`.
- All writes are `m1_card_write` (temp file, `fsync`, `rename`, directory `fsync`). The mix file is written in the last phase, so a dropped job writes nothing.
- **Nothing Daily Mix writes can be read by the stock playlist Import.** Import reads only
  `/mnt/mmc/_explaylist_data` and names ending in `.m3u8` / `.m3u`. Every payload file is under
  `/mnt/mmc/.m1plus/`, has no such ending and is in no `_explaylist_data`. Tests collect every path
  opened for writing, renamed or unlinked during a full job and assert it.

**`tracks`** (`MIX_FILE`; `tools/pod_mix.py` `dump_mix` / `parse_mix` is the model, `dm_load` the
strict reader):

```
M1X3\n
<day dec>\t<seed hex8>\t<art seed hex8>\t<regen dec>\t<songs dec>\t<made hex8>\n
rrggbb rrggbb [rrggbb [rrggbb]]\n                 (2..4 tones)
<artist>[\t<artist>[\t<artist>]]\n                 (1..3 names, UTF-8, < 96 bytes, no control byte)
<path>\n                                          (<songs> lines, 1..255 bytes each, no control byte, in play order)
```

- Day is days since 1970-01-01 of the local calendar day. Seed is `day * 2654435761 ^ regen *
  0x85EBCA6B` (never 0). `regen` counts how often today's mix was made again. Songs are 10..25.
  Made is the commit time, seconds since 1970 (the Updated line).
- **Old `M1X2` files** (no made time, the header ends after `<songs>`) are still read, with made 0.
  The next mix replaces the file; `dm_load` and the day branch of `dp_updated` keep the M1X2 read.
- At most `DM_FILE_MAX` 8192 bytes. Any deviation is "no mix": the section stays hidden.

An existing legacy `art` file is left untouched. It is not needed by this version. The
unchanged `tracks` record still contains the seed and tones, so the former firmware can
regenerate that old cache when rolling back.

**`/mnt/data/m1plus/home-daily-mix`** (`DAILY_SET_FILE`): the Settings switch. `0` or `0\n` is off,
anything else or no file is on. It stays on `/mnt/data` as a device preference.

## The art

The detail page uses `dm_blobs_wh` / `dm_field_wh` with integer arithmetic;
`test/pod/dmpage.py` compares its pixels with the model.

1. **Tones** (`dm_prep`): the mix's top albums' tones in integers (lightness `l2 = max + min`,
   chroma `d = max - min`). A colourful tone gets at least 0.55 saturation and a lightness in
   [0.30, 0.56]; a grey one a lightness in [0.25, 0.66]. Hue is kept, so pale covers do not wash
   the card out and dark ones do not vanish.
2. **Base:** the darkest prepared tone at 50%.
3. **Blobs:** n tones are n blobs in n horizontal sectors, centres jittered by an xorshift32 stream
   seeded with the art seed, radius 0.62..0.92 of the width, laid over the running colour with
   alpha = 240/256 x (1 - d^2 / R^2)^2 (no exp, no sqrt).
4. **Fade:** the detail art fades into the page tint.
5. **RGB565** with a 4 x 4 Bayer dither.

The art seed is `seed ^ FNV(path of the first song)`, so the card changes daily and on Regenerate,
not on each visit. Tones come from the three top albums by song count: the cover key of the
album's stock row, then the tone cache (`m1_tone_get`) or one cover decode per tick. A cover that
cannot be read adds no tone, and fewer than two tones are completed from a fixed palette (blue,
rose, teal, brown) starting at `seed % 4`.

The detail view first paints its text and rows on the final tint. The existing cover timer
then fills the background in bounded slices when it is on screen and the list is at rest.
Only the complete image is blitted; leaving the page pauses the work.

## The mix

Inputs come through the Songs page's `loadLocalClassList`: the library (`0xf001`), Most Played
(`0xf008`), Recently Played (`0xf007`, last 100) and Favourites (`0xf00a`). Songs match by path
hash. Caps: `DM_LIB_MAX` 12,288 library songs, `DM_OFT_MAX` 8,192, `DM_FAV_MAX` 4,096.

`score = MIX_W_PLAYS (4) x lg(plays, cap 200) + MIX_W_ARTIST (2) x lg(artist's plays, cap 4000) +
novelty (60 never played, 30 played once) + 50 if a favourite - 160 x (100 - position) / 100 for
a song among the last 100 played + a seeded jitter of 0..127`, with `lg(n) = 16 log2(1 + n)` in
fixed point.

- Selection is **25 songs: 5 known, 20 discovery**. Known means positive Most Played count, membership in Recently Played, or a favourite. Discovery means none of those signals. If one group has too few songs, fill from the other. The device's own history is the only evidence of prior listening. The existing per-artist and per-album limits loosen separately for each quota; the seeded shuffle and neighbour separation remain. Missing files are dropped by the existing copy phase, so the resulting shorter mix may deviate from the ratio.
- Manual Remix changes the seed and prefers tracks absent from the previous mix within each diversity-limit tier and quota. Repeated taps during a manual job are coalesced. The counter wraps after 255 rather than freezing.
- **Threshold:** a library under `MIX_MIN_LIB` (50) playable songs gets no mix and no card.
- **Thin libraries loosen:** when the limits leave the mix under 25, they go to 4 per artist and
  3 per album (`MIX_PER_ARTIST2`, `MIX_PER_ALBUM2`), then to no limit, so 300 songs by 3 artists
  still make 25. The side-by-side pass is best effort.
- An untagged artist or album is the song's folder (`dm_tag`), so an untagged library is not one
  capped "artist".
- Under `MIX_MIN_SONGS` (10) left after the files are checked on the card means no mix, and the
  day is not tried again.

## The job

Phases `dm_*` run one slice per tick of the Home page's timer (`DM_TICK_MS` 30 ms), never in paint
and never at boot:

| phase | one tick does |
|---|---|
| `OFT`, `REC`, `FAV` | load the list (the stock query), then `DM_SLICE` 1,536 records a tick hashed into our tables |
| `LIB` | hashes, plays, recent position, favourite, familiar count and artist totals; 768 songs a tick |
| `SCORE` | `2 x DM_SLICE` songs a tick |
| `PICK` | one pick a tick, then the shuffle |
| `COPY` | the picks copied with their strings from the library list, which is still the show list (read again only when another query came between, [libload](libload.md)); files not on the card dropped; names and top albums |
| `ALBUM` | cover keys from the stock album list once, then one tone a tick |
| `COMMIT` | atomically write and read back the mix file, then show the card |

- **Start:** the Home menu is in front, the switch is on, `DM_START_MS` (8 s, past the boot
  guard's 5 s window) have passed since it opened, and the local day has no mix yet or Regenerate
  asked for one. The previous mix stays on the card until the new one commits. A failed day is not
  tried again until tomorrow, a restart or Regenerate. A clock before 2020 makes no mix. While the
  screen is off the timer checks at most once per second; a mix due at midnight waits until the
  screen is on and Home is in front.
- **Busy mark:** `dm_busy` shows `pod_dm_busy` while the daily job or Regenerate is running.
- Every list is checked at every tick (handle, size, first and last record). Another list loaded
  in between ends the job. The menu going to the background drops it, and it restarts from the top.
- **Entry:** `home_menu_opened` calls `dailymix_start`, which reads the mix file and registers
  events. If no mix was loaded, the timer tries again when storage and the boot guard are ready, before any automatic generation. While Home is in front, a missing mount is checked once a second for 30 seconds and every ten seconds thereafter. Leaving Home stops the timer. The first check is after `DM_FIRST_MS`, and generation waits at least `DM_START_MS` from opening Home.
- Job tables are `calloc`ed and freed when the job ends or fails; a refused allocation ends the
  job and the day is not tried again.

## The mix as songs and as a queue

- **Storage:** the paths in the mix file; nothing in the stock `playlist` table except the page's
  Add disc copy.
- **The mix's rows only** (`dm_rows`; never the whole library): stock's song query with another
  SQL, `select * from songtable where fileurl in ('p1','p2',...)`, run through `toolsQueryDbTable`
  (`QUERY_PINS`) with `'` doubled. Its rows land in `*tools_pdeq_directory`, so `*pdeq_showlist` is
  not touched, and `dm_rows_done` clears the deque after use. The Library filter hook
  ([payload](payload.md) hook 6) leaves a statement over its 1 KB buffer as it is, which is as
  correct.
- **Finding the songs** (`dm_mix_find`): path hashes compared with the mix's, a hit verified with
  `strcmp`. A path that is in the mix more than once (two tracks of one CUE image: the builder
  limits by artist and album, not by path) takes the library's records that have it one by one,
  in the order of the query.
- **Queue** (`dm_play_at`, used by the disc, a row, Play and Shuffle): rows whose file is missing
  are left out. The start song is the wanted one, the first, or a random one with Shuffle. The
  kept rows are pushed in the mix's order into a small deque that `*pdeq_showlist` points at for
  one call, `loadSongList(queue, name, cue, 0xf001)` runs, and `pod_open_player` opens Now Playing
  at the wanted song (found by path and CUE start, as in `so_play_with`: `loadSongList` matches by
  name and CUE start, and neither a shared name nor a path shared by the tracks of one image is
  enough; the page's row passes its own CUE start). The queue gets class `0xf001`; the memory-playback record is
  left as before. There is no `classinfo[1]` or `NAV_TITLE` write, no `allmusic_page` and no
  `0xff13`. After a reboot the player resumes in library order (the memory-playback
  record is the library's). A missing wanted song shows "Storage unavailable".
- **Limit:** the mix file holds paths only, no CUE start. Two tracks of one image in a mix are
  kept as two entries and each row starts a different track, but which tracks they are is the
  query's order, not the builder's pick. Keeping the pick needs a CUE start beside each path in
  the mix file (a format change).

## Card taps

- Playlist copies the available mix records into the native Add to Playlist picker (`picker_open_list`), preserving mix order. A tap on the rest of the card opens the Daily Mix page. Dragging or an aborted press does not open it.
- Shuffle starts the mix in the existing stock Shuffle mode at a random song.
- Remix requests generation on the existing Home timer without opening another page or starting playback. It cancels an automatic job, shows the busy mark immediately and coalesces repeated taps during a manual job. The previous mix stays available until the replacement commits; an interrupted manual job resumes when Home returns. Success shows the inline confirmation; genuine failures retain an error message. The boot guard, storage and setting checks remain.

## Settings > Home Screen

Rows: **Recent Albums** and **Daily Mix** (switch, `ACT_DAILY`) in one card, then **Regenerate
Daily Mix** (action row without a chevron, `ACT_REGEN`) in a card of its own, last on the page.

- The switch shows or hides the section and stops or starts the job. With it off nothing is made,
  not even for Regenerate.
- **Regenerate** only asks (`dailymix_regen`, a counter that outlives the Home window). The Home
  menu makes the mix the next time it is in front. The Settings note tells the user where it runs; there is no confirmation popup. Two asks before Home is in front are one regeneration.
- If Home is covered or destroyed before a manual job commits, `dm_job_cancel` restores the
  request, and returning to Home restarts it with the next seed from the committed mix, even if that
  mix is already today's. Completing a job clears the request.
- **Regenerate is hidden while no mix can be made** (`dailymix_can_regen`: switch off, or the last
  job found fewer than `MIX_MIN_LIB` songs, the RAM flag `dm_small`). `regen_show` in
  `patch/m1plus.c` hides the row and its note (not visible, not sensitive), and the switch updates
  them in place. A hidden row's tap is refused too. Songs added to a small library are seen by the
  next day's job or a restart.
- Daily Mix Home and detail labels and dates are English under every system language; other pages still localize. The detail Add disc reflects success by changing to a check. New automatic names use “Daily Mix YYYY-MM-DD”; an old localized name is recognized in the active locale and left untouched.

## Safety

No new hook, no boot-path or main-loop code, and no generated art in Home paint. Every failure leaves the plain menu or yesterday's
mix: a missing widget, a refused `widget_on`, no timer, an unreadable or malformed file, no memory, no songs, a list changed under the job, a library
under 10 songs, the card not mounted, an unwritable file. A hidden section is hidden and
insensitive.

The job never calls a stock playlist function. The Home Playlist button delegates to the existing native picker; the page's Add disc directly calls
(`createPlayListItem`, `checkPlayListExist`, `getPlayListMaxId`, `addPlayList`, pinned in
`PLAYLIST_PINS` with the words of `batch_add_file` they mirror). `test/pod/dailymix.py` asserts
these names occur in no other function, see [playlists](playlists.md).

## The page

Reopening can reuse at most one mix of copied song metadata (no stock deque or bitmap retained).
Reuse requires the same mix paths, all files present, the same mounted SD filesystem identity
and matching size and modification timestamps for the database, WAL and journal. Missing rows
are never cached. A new mix or destruction of Home discards the cache.

An Apple-style playlist page ("Heavy Rotation"), opened by a tap on the card. Own window
`ui/m1plus_dailymix.bin`, no navbar, no hook, no boot-path code: the stock `list_view` >
`scroll_view` over the whole 450 px, one content view `view_dm` that paints the art, lines and
songs in its after-paint, a floating glass back disc (`btn_return`) and, inside the content view,
the Shuffle disc, the Play pill and the Add disc. Everything is freed on destroy. Window, list,
scroll view and content view get the same solid tint.

| part | geometry (window px, content scrolls) |
|---|---|
| art | 320 x 180 from y 0, RGBA bitmap, the last 60 rows (`DP_FADE`) fade into the tint. No text on it |
| back disc | 44 px touch square at (8, 8), 40 px glass chevron, the only control outside the list |
| title / subtitle / updated | centred in x 16..304, boxes 24 / 17 / 14 px high at y 193 / 218 / 239 |
| buttons | Shuffle disc, Play pill, Add disc, symmetric about x 160, at y 263 |
| Shuffle disc | 44 x 44 touch at (32, 263), 40 px drawn at x 34..74 (the album page's `ah_shuffle`) |
| Play pill | 148 x 44 touch at (86, 263), white 148 x 40, pressed `#D6D6D8`, 16 px glyph + 8 px + text centred, ink `#141414`; the widest "Play" is 88 px |
| Add disc | `btn_dp_add` 44 x 44 touch at (244, 263), 40 px drawn at x 246..286: Shuffle's disc (`#2A2A2A`, pressed `#444444`) with a `plus`, or a `check` once saved |
| description | up to 2 lines of 288 px at y 317 and 337 (15 px), the second ends in an ellipsis if longer. Rows start at 371 |
| rows | 64 px, the Albums list's numbers (`LIST_*`): cover 52 px at x 10 with 4 px corners, text at x 74 (234 wide: 21 px title, 18 px artist), hairline 13% white, pressed row 20% white. Content is 371 + n x 64 + 16 |

Vertical rhythm follows the album page's method (`tools/ah_ink.py`, asserted by the test): art
bottom to the title's capitals 16, title baseline to the subtitle's capitals 9, subtitle baseline
to the Updated digits 9, Updated baseline to the pill's top 16, the pill's bottom to the
description's capitals 16.

- **Tint:** the art's last row is averaged (the card's blob field at 320 x 180, same seed and
  tones, so the page looks like the card), its brightest channel lifted to 48, darkened until its
  luminance is at most 0.07, snapped to the 565 grid. White text is at least 8.8:1 and grey at
  least 5.15:1 over the tested palettes.
- **Status bar:** takes the colour of the art's top row (`dp.barc`, darkened until white glyphs
  keep 4.5:1) while the page is in front, with `m1_bar_tint` / `m1_bar_black`
  ([nowplaying](nowplaying.md) "Status bar"). Black returns on background and destroy, only while
  the bar is still the page's.
- **Art:** made once at open, row by row straight into the bitmap, 230 KB resident. It is
  pixel-identical to `pod_dailymix.page_art`; the card's generator is the same code at the card's
  size.
- **Songs:** the mix file's songs that are in the library and on the card, in the mix's order
  (`dp_songs`: one `dm_rows` query, `dm_mix_find`, `access`, each record copied by `dm_rec_copy`).
  No favourites star. Cover keys: the album's stock row matched by title, else the song's own
  artist + album. Covers load one per 16 ms tick, nothing while the list moves, no background
  cache build, a missing cache file shows the placeholder.
- **Playing:** a row tap, Play and Shuffle all go through `dm_play_at`. The library is read again
  and the mix found in it, the file is checked (missing shows the "Storage unavailable" toast and
  the page stays), then `pod_open_player` opens Now Playing. **Play** is in order from the first
  song (`pod_set_in_order`: Shuffle and Repeat one become List play, other modes are kept; a row tap
  keeps the mode). **Shuffle** is the stock Shuffle mode (`pod_set_mode`, see [shuffle](shuffle.md))
  and a random start; the queue is the whole mix.
- **No Regenerate disc:** the job runs on the Home page's timer and needs Home in front.
- **Updated line:** the made time against the clock, worded like the Podcasts dates (`pc_when`):
  `Updated just now` within a minute either way, `Updated 5m ago` / `3h ago` / `2d ago` under a
  week, else `Updated Oct 23` (`Oct 23, 2025` in another year; also for a made time over a minute
  ahead of the clock). An M1X2 file falls back to its day against today (`dm_today`): `Updated
  today`, `Updated yesterday`, else `Updated 2026-10-26`. Keys: `Updated today`, `Updated
  yesterday`, `Updated just now`, `Updated %s` (shared with the Podcasts captions), `Play`, and
  the description line. While the page is in front a timer (`dp_on_age`) fires just past the
  age's next whole minute and redraws the header only when the line reads differently; it stops at
  the back and is armed again in front.
- A page that cannot open does nothing: no song left shows "Storage unavailable", a missing
  widget goes back, no memory for bitmaps opens the page on its tint without art or covers.

### The Add disc

`dp_save`, `dp_on_add`, `dp_look`, `dp_mark`. One tap makes a new stock playlist, once per mix,
with no dialog. The name is the translated "Daily Mix" plus a space plus the mix's own day as
`YYYY-MM-DD` (at most 96 bytes), for example `Daily Mix 2026-10-29`.

1. The page's rows are checked again for a song record (`REC_TYPE` 8) and the file. None left
   shows "Storage unavailable" and makes no playlist.
2. The browsing class, `classinfo[0..1]` and `nagvation_title` are saved.
3. `loadLocalClassList(0xf00b)` reads the stock playlist list, then `createPlayListItem(list, name)`:
   -2 (exists) shows `msg_playlistexist` and the disc becomes a check; -1 (full, 100 playlists)
   shows `msg_playlistfull`; else the result is the playlist id.
4. The songs go in one by one in the mix's order, as stock's `batch_add_file` adds a row: a copy of
   the page's record, `checkPlayListExist` (1 skips), `getPlayListMaxId`, `REC_ID` = max(100, that)
   + 1, `REC_DISC` = the playlist id, `addPlayList`.
5. The saved globals are put back, then `msg_addplaylistsuccess`, or `msg_addfailed` when no row
   went in.

Why not `batch_add_file`: it walks the selection in library order, the mix needs its own, and it
needs a stock selection vector over the whole library deque. The mix file is not touched, and the
playlist is a row of `/mnt/data/database.db`.

**Saved is a check.** `dp_look` reads the stock playlist list when the page opens and each time it
returns to the front, and looks for a row whose `REC_TITLE` is exactly the name. Found, or made by
a tap, the disc shows `dp_added`, and another tap only shows `msg_playlistexist`. A full table
leaves the plus.

**Stock has no playlist rename**, so the only way to another name is a new playlist
([playlists](playlists.md)).
