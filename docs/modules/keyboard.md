# Keyboard

**Sources:** `patch/keyboard.c`, `patch/keyboard.h` (API and geometry constants); the asset is
`build_keyboard_page` in `tools/pod_ui.py` (`ui/m1plus_keyboard.bin`), geometry in
`tools/pod_keyboard.py`, glyphs `KEYBOARD_IMAGES` (`qk_*`) in `tools/mod_icons.py`.

Our own on-screen keyboard, built from stock AWTK widgets. It replaces stock's T9 popup
(`ui/user_keyboard.bin`, laid out 640 px wide in a 320 px popup) wherever we use it, and types
English, French (AZERTY) and Chinese, as chosen in Settings > General > Keyboards. No hook, no new import, no
thread; one timer only while the delete key, an accent key or space is held.

## Layout

A page of stock widgets: the plain navbar (Back = cancel, Now Playing; a name entry, `KB_DONE`, has no Now Playing), a search field and a 180 px
pad at the bottom of the 450 px window, `#1C1C1E`. Neutral keys; active Shift follows the chosen accent.

- **Pad:** four rows at a 44 px pitch, keys 36 px high. Char keys 29 px wide with 3 px gaps, ten
  across; rows of nine and seven are centred. Third row: shift (40) left, delete (40) right. Bottom
  row: 123 / ABC (74), space (163), Search (74). Char keys `#4A4A4E`, function keys `#2E2E32`, rounded
  5 px, letters 20 px. 26 char key widgets (`kb_k0`..`kb_k25`) are moved, relabelled and hidden per
  page; function keys are `kb_shift`, `kb_shifton`, `kb_sym`, `kb_del`, `kb_mode`, `kb_space`,
  `kb_go`, `kb_lang`.
- **Pages:** lowercase, uppercase, **123** (digits, `- / : ; ( ) $ & @ "`, `. , ? ! '`) and **#+=**
  (`[ ] { } # % ^ * + =`, `_ \ | ~ < > € £ ¥ \``). Every printable ASCII character is typeable.
- **Shift** starts off in all text fields. One tap uppercases the next letter; two taps 80–320 ms
  apart lock capitals and underline the accent-coloured Shift key. Tap Shift again to unlock.
  Caps Lock survives a trip to the symbol pages but clears when hiding the pad or changing fields
  or languages. Pinyin retains its lowercase composer and separator. Space is ignored at the
  start and after a space (except in a password field or with `KB_LITERAL`).
- **Pop-up:** while a char key is down, `kb_stem` and `kb_pop` (46x50, `#6E6E73`) show the letter.
  Both are window children after the pad (it would clip them) and insensitive for life; only
  visibility changes. A key types when the finger lifts on it.
- **Delete** acts on touch down and repeats while held (80 ms ticks, first repeat after six). Its
  timer exists only between down and up, abort or background.
- **Field**: the rounded fill and magnifier are `kb_capsule` (300x36 at (10, 58), radius 10)
  under a transparent `kb_field` of the same box, which holds a grey placeholder, the
  text (18 px white), a 2x22 caret (not blinking) and a clear button (shown only with text). It
  must stay sensitive: stock's hit test skips an insensitive parent. The caret sits at the measured
  width of the text before it ("The caret" below) (`widget_measure_text`; 9 px a character if it cannot be measured).
  At most 63 bytes; the whole text is kept and returned.

## The caret

Letters, space, candidates and delete act at the caret (`kb.pos`, a byte offset at a character's
start); delete removes the whole UTF-8 character before it. A new text (opened, set, cleared)
puts the caret at its end.

- **Space held** `KB_ACC_MS` (500 ms) makes the pad a trackpad until the finger lifts. The caret
  floats: `KB_CARET_W` wide, `KB_FLOAT_UP` (3) px higher and lower, a px for every px of the
  finger's way (x only, `kb.fx`), over the text, wherever the finger goes (space grabs its touch;
  a gap touch resolved to space grabs it at the pad, as for an accent key). `kb.pos` is the
  character boundary nearest it, and the lift puts the caret down there. The way is counted from
  where the finger is when the hold is long enough. Where the text ends the caret stops, so
  turning back answers at once; where text is cut, `KB_TRK_STEP` (8) px past the last character
  that shows bring one more in (`kb_track_move`). The char keys are blank meanwhile
  (`kb_keys_text`). The lift types no space (`nclick`, as the accent strip). A quick tap is a
  space as before. With a pinyin pending, space takes the first candidate and arms no hold.
- **A trackpad move measures no text and sets none.** `kb_trk_table` measures what shows once,
  when the hold starts and when text comes in at an end: `kb.bx` holds the width left of every
  character start, and a move only looks the nearest one up and moves the caret widget. Stock
  hands a turn's events out for 20 ms, queues 20 and drops the rest
  ([coverflow](coverflow.md) "Scrubber"), and `widget_measure_text` walks the glyph cache for
  every character, so measuring per move (twice: the key's touch and the pad's bring the same
  move) left the caret behind the finger.
- **Stock's bottom zone.** Space lies across screen y 450, the top of stock's swipe-up-to-Home
  zone: a press there gets no moves while `beforechild_pressdown_y` (`BEFORE_PRESS_Y`) is 450 or
  more, and a release 50 px higher goes Home ([coverflow](coverflow.md) "Scrubber"). When the hold
  is long enough `kb_track` clears that word, so the moves come and the lift is no Home swipe.
  Until then the press is stock's: a swipe up from space still goes Home.
- **Where the caret stands** (`kb_caret_draw`). The text never moves for the caret. In this AWTK
  a glyph's bitmap starts at its pen (1 px before it for f, j, t) and may end at the next pen,
  the width `widget_measure_text` gives, and 1 px of spacing follows every glyph. After the text
  the caret is `KB_CARET_W` (2) px wide, `KB_CARET_GAP` (2) px right of the measured width.
  Between two letters it is 1 px, in the spacing column before the next pen: a 2 px caret lies on
  a stem either side. At the text's start it is 1 px, a px left of the text where the field has
  that px (a field that starts at its text's x: on the first px).
- **A tap in the field** while the pad is up puts the caret at the character boundary nearest the
  finger (`kb_on_field`, on `kb_field`'s down and up; a host without `kb_field` has no tap). A tap
  on the field of a hidden pad moves nothing: the page brings the pad back. Nothing while a pinyin
  is pending.
- **A text wider than the room** (228 px) shows the part around the caret, an ellipsis for what is
  cut at either end. `kb.off` is the first character shown: characters leave at the left until the
  caret is in the room and come back as soon as the rest fits, so typing at the end shows the
  text's end after an ellipsis. Left of the caret at least one character shows after the ellipsis.
- A caret move reports no change (`on_change` is `kb_refresh`'s) and takes the Chinese layer's
  offered words away; a tap, or a trackpad move that brings text in, draws the field (`kb_field`). Predictions use the characters before the
  caret.
- A masked field counts and shows a dot a character; the caret steps over dots.
- Background, hiding the pad, another field or the next key press end the trackpad (`kb_unpop`).

No magnifier and no drag in the field: the search field is at the top of its window (nothing can
be drawn above the finger) and a letter is about 9 px wide, so the finger works on the pad, where
it covers nothing.

## The gap rule

A touch on the pad that hits no key goes to the nearest key, as on an iPhone, so every key's touch
area effectively fills the 3 px gaps, the 8 px gaps between rows and the pad margins. On the device,
6% of taps missed, all in the 1 to 4 px gaps.

- AWTK sends a touch between keys to the pad (`kb_pad` is sensitive; down, up and abort are bound).
  `kb_down` measures it against the rectangles of the keys present now (`kb_rects`), by squared
  distance to each rectangle (0 inside); the first nearest wins. `nearest_key` in
  `tools/pod_keyboard.py` is the same model.
- The resolved key is pressed at once (pop-up, pressed look; delete deletes and starts repeating) and
  clicked when the finger lifts. Abort, background or destroy lets go without typing.
- The key and the pad may both see the same touch: only the first sighting counts, a touch inside a
  key's rectangle is never resolved by the pad, and if the two models disagree at an edge pixel the
  key wins.

## Keyboards setting and the language key

Three switch rows in Settings > General > Keyboards, in iOS order: English
(`/mnt/data/m1plus/keyboard-english`, `0` = off, default on), French (AZERTY) (`keyboard-french`)
and Chinese (Pinyin) (`keyboard-pinyin`) (`1` = on, default off) ([settings](settings.md)). Any of
them can be turned off except the last one on (`kb_toggle` keeps it; its row is dimmed).

- **One keyboard on:** that layer only, no language key, space 163 px. English alone is exactly the
  keyboard above, the dictionary and engine never touched; French alone opens on AZERTY; Chinese
  alone opens on the pinyin layer (no shift, so no capitals).
- **More than one on:** row four is `123 / ABC` (74), the language key `kb_lang` (40), space (120),
  Search. The key is on every page. A tap cycles the layers that are on in the order EN, FR, 中, EN
  and shows the layer the next tap goes to (`FR`, `中`, `EN`; not translated). Tapping it on the 123
  or #+= page also returns to the new layer's letters. If `gpinyin.dat` is missing the Chinese layer
  is not offered; if the engine will not open when its turn comes, the layer leaves the cycle for
  that keyboard and the tap goes on to the next one (the key goes away when one layer is left).
- **English fallback:** with no layer left (only Chinese on, and no dictionary or an engine that will
  not open) the keyboard is English.
- The layer the language key last chose is saved in `keyboard-last` (one digit, `L_EN` 0, `L_ZH` 1,
  `L_FR` 2; atomically, on each tap), so the next keyboard starts there, also after a restart.
  Nothing saved: the first keyboard on. A saved layer that is off or will not open starts the first
  one on and the file is removed; turning a keyboard off removes it too if it named that layer.
- A `KB_PASSWORD` field has one letter layer: English, or French when English is off (English when
  neither is on). It reads the saved layer but never removes it.

## Layers

A layer is a `struct kb_layer` of functions (`enter`, `leave`, `compose`, `backspace`, `flush`,
`pending`, `reset`, and the `tag` the key shows). English and French have none: letters type as they
are, with the same shift and capitals rules. The page tables, field, pop-up,
gap rule and delete repeat are shared, so another composer would plug in as a table entry.

**French (AZERTY)** has its own letter pages (`azertyuiop` / `qsdfghjklm` / `wxcvbn`, uppercase
likewise; 10 + 10 + 6 keys in the same 26 widgets, shift and delete on row three), the 123 and #+=
pages unchanged. The letter tables are per layer (`KB_LETTERS` in `patch/keyboard.c`, `FR_ROWS` in
`tools/pod_keyboard.py`); the char key geometry is re-placed when the letter layout changes (`kb.geo`).

### Long-press accents

On the English and French letter pages (lower and upper case; not the Chinese layer, not 123 / #+=),
holding a char key that has accents for 500 ms (`KB_ACC_MS`) replaces its balloon with a strip of
variants above the key; a quick tap is unchanged.

- **Table** (`KB_ACCENTS`, `ACCENTS` in `tools/pod_keyboard.py`; one for both layers, French-first as
  iOS French): e `éèêë`, a `àâæáäãå`, c `ç`, u `ùûüú`, i `îïìí`, o `ôœöòóõø`, y `ÿ`, n `ñ`. The upper
  page uses the capitals (`ÉÈÊË`, `Œ`, `Ÿ`...). Every glyph has ink in the shipped font.
- **Strip** (`kb_acc`, `#6E6E73`, radius 10, 44 px high, 4 px padding, 28 px cells, 8 px over the key):
  a left-half key grows it right from the key's left edge, a right-half key grows it left from the
  key's right edge with the slots reversed so the first variant stays nearest the key; clamped 1 px
  inside the screen (`acc_rect`). The highlight `kb_acc_h` is a `#3A3A3C` pill; variants are the
  pool `kb_a0`..`kb_a6` (24 px white). All are insensitive for life, part of `keyboard_pad_widgets()`
  (after `kb_pop`, so byte for byte equal in every host); only visibility, text and position change.
- **Selection:** the first variant starts highlighted; a finger move picks the slot under its x
  (`acc_pick`, clamped to the ends). Lifting types the highlighted variant (UTF-8, whole or not at
  all against the byte limit); abort, background or destroy types nothing. A shifted capital is used
  up like any letter.
- **Event order:** stock's `widget_dispatch` (0x6710c8) runs the widget's own `on_event` before the
  handlers bound with `widget_on`, and a button's `on_event` (0x6266ec) emits `EVT_CLICK` for a pointer
  up, so a key's **click arrives before its `EVT_POINTER_UP` handler**. Showing the strip sets `nclick`,
  so the click types nothing in either order and only the lift commits (once, `acc_on` is cleared
  by it); `kb_press` clears the flag on the next touch. A quick tap never shows the strip and types
  once.
- **Touch routing:** the key gets the timer through `kb_press`, so a touch the pad resolved by the gap
  rule gets it too. Moves and the lift are handled whichever of the key and the pad hears them
  (idempotent). A key grabs its touch itself (a button's pointer down calls `widget_grab`, 0x6267ec), so
  its moves and lift come wherever the finger goes. The pad does not: a gap touch on a key with
  accents calls `widget_grab(win, pad)` (`kb.grab`), released by `kb_ungrab` on the gap's lift or abort,
  the background and destroy, so a drag above the pad still reaches it. The timer is `kb.timer` (shared with delete's repeat: one key is held at a time),
  armed on down and stopped by `kb_unpop`.

### The Chinese layer

The Chinese layer has the English pages with these differences: lowercase only and **no shift** (the
pinyin separator `'` takes its place), and punctuation on 123 / #+= stays ASCII. The engine opens
when the layer is first used and closes with the page (the megabyte is returned); an engine someone
else initialised is used as it is and left open.

- **Composing:** a letter appends to the pinyin string (at most 39 letters, lowercased; `'` only
  after a letter and not twice), then the engine searches. Nothing goes into the field while
  composing.
- **The strip** (`kb_strip`, 36 px high just above the pad, `#2A2A2C`; hidden when empty) shows the
  pinyin as the engine segments it (`kb_py`, 16 px), a divider, then the candidates view `kb_cands`.
  Candidates are a pool of 12 label widgets reused by position (20 px white, item width = text + 12
  px a side, 36 to 230). Up to 100 candidates are read, 12 at a time, more as the row scrolls near
  its end.
- **Touch on the strip:** a press highlights the item; a 6 px move scrolls the row (no coasting, no
  overscroll) and the lift takes nothing; a lift without a move takes the item.
- **Taking a candidate** puts its text in the field; `im_choose` fixes it and the rest of the pinyin
  stays, searched fresh (the engine's fixed prefix and context are dropped on purpose, so delete and
  the strip have one simple state). When the pinyin is used up the strip shows predictions.
- **Space** commits candidate 0 (the best for everything left) and shows predictions; letters the
  engine cannot read are committed as typed. **Search** with pinyin pending does the same, then
  searches, so Search never loses what was typed. Back with pinyin pending cancels. 123 / ABC /
  #+= and the language key flush first.
- **Delete** removes the last pinyin letter first (an empty pinyin hides the strip), then text. With
  predictions showing, the first delete hides them and deletes the last character. Clear drops the
  pinyin too.
- **Predictions** (`zh_predict`): after a commit the strip offers `get_predicts` for the last up to
  seven Chinese characters of the field. A tap appends the word and asks again; a letter, space, 123
  or the language key removes them.
- **Limits:** 63 bytes of text (a commit that does not fit puts in whole characters only), 12
  widgets, 100 candidates, 4 KB of candidate text, 39 letters.

## API

```c
int keyboard_open(const char *title, const char *placeholder, const char *initial,
                  kb_done_fn on_done, kb_cancel_fn on_cancel, unsigned flags);   /* patch/keyboard.h */
int keyboard_busy(void);
```

`title` and `placeholder` are UTF-8 and already translated; NULL keeps the page's title or no hint.
Search (action key) with a non-empty trimmed text calls `navigator_back()` then `on_done(text)`;
an empty text does nothing and the page stays. Back (navbar or hardware) calls `on_cancel()`
(hardware Back: from the destroy event). Callbacks run on the UI thread with the page closing: use
only what they are given. One keyboard at a time: `keyboard_open` returns -1 while a previous page
is not destroyed (also from a callback) or when the asset is not ours; `keyboard_busy()` tells
which. Callers need nothing for Chinese.

| Flag | Effect |
|---|---|
| `KB_LONG` (4) | text limit 255 bytes instead of 63 (a feed address) |
| `KB_DONE` (2) | the action key reads **Done**; a name entry: `kb_capsule` (fill, magnifier) is hidden, `kb_card` (the Sign In card's one 48 px row at y 56, as Radio's Add by URL) is shown and `kb_name_row` moves the field onto it (text at x 24, 6 px down, text room 232, clear button at the row's right end); `KB_NAME_*` in `keyboard.h` mirror `NAME_*` in `tools/pod_keyboard.py` |
| `KB_PASSWORD` (8) | see below |
| `KB_LITERAL` | plain text, capital start, clear button, spaces typed as pressed |

### Embedded in another page

A page can host the pad on its own window so nothing opens or closes while the user types. The code
is shared: `keyboard_open` is `kb_init` (widgets by name, bindings, layers, first page) plus a page's
own window, title, Back and destroy handler. The asset side is `keyboard_pad_widgets()` in
`tools/pod_ui.py` (pad, strip, pop-up), byte for byte equal in the keyboard page and every host.

```c
int  keyboard_attach(void *win, const char *placeholder, int text_x, int text_w, int caret_y,
                     unsigned flags, kb_change_fn on_change, kb_go_fn on_go);
void keyboard_detach(void);          /* the page's destroy event */
void keyboard_show(int on);          /* pad and strip shown or hidden; held key and pop-up let go */
int  keyboard_shown(void);
void keyboard_set_mask(int on);      /* password field: one dot a character */
void keyboard_set_clear(const char *leave);  /* clear button leaves this text ("" = nothing), shown while
                                                the field differs from it; NULL = no button */
void keyboard_set_go(const char *key, int enabled);   /* action key label and whether it works */
void keyboard_go(void);              /* the action key as if pressed */
const char *keyboard_text(void);
int  keyboard_refocus(placeholder, text_w, flags, text, on_change, on_go);
int  keyboard_park(void);            /* set the embedded keyboard aside: keyboard_open works (0) */
void keyboard_unpark(void);          /* put it back once no keyboard page is up */
```

- The pad starts shown. The host window holds `kb_pad`, `kb_strip`, `kb_stem`, `kb_pop` and a field (`kb_field`, `kb_mag`,
  `kb_hint`, `kb_text`, `kb_caret`, `kb_clear`) by those names; `text_x`, `text_w`, `caret_y` give
  the field's inner geometry there.
- `on_change(text)` runs at the end of every refresh, so also when a layer or page switch refreshes
  the field (the caller ignores a repeat). A candidate still being composed is not in it.
- The action key commits what is pending and calls `on_go`; no page closes and there is no cancel.
- `keyboard_open` and `keyboard_attach` refuse while either exists; `keyboard_detach` frees it.
- `keyboard_park` (the Add to Playlist picker over Search, [picker](picker.md)) copies the embedded state and the Chinese layer's aside and clears them, so a
  keyboard page can open over a page above the host. A held key, a pop-up and a pinyin composition are dropped first; an open engine stays open (a keyboard
  page's layer uses it without owning it). `keyboard_unpark` restores the copy only when no keyboard is up. The host's `keyboard_detach` while it is aside
  drops the copy, and closes the engine it owned, or hands it to a keyboard page that is using it.
- `keyboard_refocus` (-1 when no embedded keyboard exists) lets another field of the same page take the pad: widgets and bindings stay; the
  flags, text room, placeholder, text and callbacks are replaced; pending composition, held key and
  pop-up are dropped; layers and first page are chosen again. An open Chinese engine stays open.

### Password mode

`KB_PASSWORD` (Wi-Fi password, [wifi](wifi.md)): one letter layer, English or French when English is off
(no language key, no strip, no engine); the letter page starts lowercase and uses the same Shift and Caps Lock as plain fields;
space is typed anywhere; the text is returned untrimmed; no clear button (the page has an eye); at
most `KB_PASS_MAX` 127 bytes. The field is masked by the keyboard (one `•` per character, caret
measured on what is shown), so the host renders nothing. `keyboard_set_go(key, 0)` dims the action
key and makes it insensitive; a touch the gap rule resolves to it does nothing.

### Consumers

| Consumer | Use |
|---|---|
| Library Search | embedded pad ([search](search.md)) |
| Radio > Search | embedded pad; `rp_on_go` fetches results ([radio](radio.md)) |
| Podcasts > Search | `keyboard_open` with `KB_LONG`, title `Apple Podcasts`, placeholder `Search Apple Podcasts`; the callbacks only record what happened, the page handles it when back in front ([podcasts](podcasts.md)) |
| Playlists > New playlist (also Rename Playlist, PEQ and 10-band names) | `keyboard_open` with `KB_DONE` (the card row, no magnifier), no cancel callback; `pl_named` makes the playlist ([playlists](playlists.md)). Limit 63 bytes (stock's edit allowed 127) |
| Tidal > Search | pad embedded in the stock page: [tidalkb](tidalkb.md) |
| Wi-Fi Join Network / password | one attach with `KB_LITERAL` or `KB_PASSWORD`, two fields served in turn by `keyboard_refocus`; the Security picker over it needs no keyboard, so the pad stays attached ([wifi](wifi.md)) |

## Pinyin engine

Stock's Google Pinyin engine (AOSP PinyinIME) gives the keyboard Chinese input from the payload, with
the dictionary stock already ships. Pins: `PINYIN_PINS` in `tools/pod_pins.py`; entry points
`FUNCTIONS` in `tools/pod.py`; [addresses](addresses.md) "Pinyin engine".

- **The dictionary** `/release/assets/default/raw/data/gpinyin.dat` is stock's and nothing names it,
  so we open it in place (`im_open_decoder` takes any path, but both the system and the user path
  are required: a NULL one fails). `tools/mod_space.py` must never list it in `REMOVE`.
- **Engine lifetime:** the C entry points work over one global `MatrixSearch*`. We open it only while
  one of our keyboards is up on the Chinese layer and close it with the page (about 1 MB, opens in
  76 ms; searches take 0.1 to 2.5 ms).
- **Predictions** use `MatrixSearch::get_predicts` (a member call with the global as `this`; no C
  entry point).
- **Candidates** are UTF-16LE; the layer converts to UTF-8 (surrogates included). After `im_choose`,
  candidate 0 is the whole text so far.
- **Quality:** jianpin (`nh` -> 你好), a syllable plus initials, a whole sentence with no separators
  (`woxihuantingboke` -> 我喜欢听博客), a half-typed last syllable and `'` all work. **No fuzzy
  matching** (z/zh, n/l, an/ang are literal).
- **No learning:** with an unreadable user path there is no user dictionary; with a creatable path
  four picks change no order. So nothing is re-ranked and nothing is saved. A user-dictionary path
  that can be neither read nor created is tolerated.
- **Stock's own Chinese input stays dead.** After any stock keyboard has been shown the global holds
  a dead object (`inited_` 0); `zh_enter` closes it before opening ours. Stock's text-entry windows call its init at every open,
  which replaces whatever is at the global (and leaves a dead object), and it asks for
  `/usr/dict_pinyin.dat`, which the rootfs lacks. Shipping that file would wake it in Wi-Fi and
  playlist-name entry for 1 MB of rootfs: not done.

### Hanzi to pinyin

For the library search ("zjl" finds 周杰伦) the same dictionary gives each character's readings
(`DictList::get_splids_for_hanzi`, then `SpellingTrie::get_spelling_str`, lowered): 周杰伦 is
`zhou jie lun`, 行 has `hang heng xing`. **Never call `get_splids_for_hanzi` for a character without
the `get_lemma_id` check**: it dereferences its binary-search result and crashes (Latin and fullwidth
letters, a rare Ext A character, an unassigned code point). The engine must be open: the search page
holds it through `pinyin_hold` / `pinyin_release`, which also stops the Chinese layer closing it under
the page. Used by `se_read_hanzi` ([search](search.md)).

## Limits

- No number-row variant (rejected), no accents on the Chinese layer or the symbol pages, no fullwidth punctuation on the Chinese layer, no Korean or Japanese
  layers.
- Stock's T9 popups in other stock windows are unchanged.
