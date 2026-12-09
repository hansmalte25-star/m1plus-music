# Change recipes

Checklists for the common changes: every place a change touches, so you don't find them by
searching or from failing tests. Copy the named precedent; read only the feature's module doc.
Symbols, not line numbers: `grep -n` for them.

## Where things live

| What | Where |
|---|---|
| Page registry: `Page`, `Row`, `PAGE_ORDER`, `*_PAGE_INDEX`, `ACT_*`, `*_ACTIONS`, `VALUE_INIT`, `SETTING_FILES`, `INFO_*` | `tools/pod_pages.py` |
| Card and row geometry (`ROW_H`, `*_CARD_H`); card types to widgets | `tools/pod_settings.py`; `tools/pod_ui.py` |
| Page builder: `SOURCES`, `FUNCTIONS`, `DATA`, `POD_<X>_PAGE` macros (`gen_stock_h`), `--undefined=` (`compile_payload`), hook writes and `check_pins` (`patch_demo`), `hook_*` keys (`main`) | `tools/pod.py` |
| Pinned sites and words (`<X>_SITE`, `<X>_PINS`) | `tools/pod_pins.py` |
| Crossfade decoder calls, the kept output (`AO_SLOTS`, `UNINIT_CALLS`) | `patch/xfade.c`, `patch/xfsrc.c`, `tools/mod_player.py` `PINS`; [Crossfade](modules/crossfade.md) |
| Our strings, all languages (`_t('English', zh_CN, ...)`) | `tools/pod_i18n.py` |
| Row icons (label to Lucide name) | `tools/mod_icons.py` `CARD_GLYPHS` |
| Row dispatch (`acts.h` is generated from `pod_pages.py`): `on_row`, the `pod_switch` table, `open_page`, `pod_open_*` | `patch/m1plus.c` |
| Shared declarations: setting file paths (`*_FILE`), `pod_open_*` | `patch/home.h` |
| Payload entry points called across files, hook functions; stock offsets and shared C constants | `patch/entries.h`; `patch/offsets.inc` |
| Settings Files list (every persisted file) | `patch/setfiles.c` |
| Emulator harness and its stubbed stock calls | `test/pod/harness.py` |
| Settings layout tests, the full page list | `test/pod/settings.py` |
| Settings previews (`STATE` dict) | `tools/preview/preview_settings.py` |
| Theme thumbnail assets (render with built `default.ttf`; register with `added_rels`), native picker rows | `tools/theme_preview.py`, `tools/mod_icons.py` `add_matte_icons`, `tools/pod_ui.py` `cards_surface_row`, `tools/pod_settings.py` `SURFACE_*`; `test/theme_preview.py`, `test/theme_picker.py`; surface lifecycle: `patch/palette.c`, `minibar_surface_refresh`, `lockscreen_surface_refresh`, `vs_surface`; `test/theme_runtime.py`; exact Matte palette transforms and lock glyph aliases: `test/matte_palette.py`, `test/matte_player_runtime.py`, `tools/matte_assets.py`, `tools/palette.py`, `patch/palette.c` |
| Hook inventory (numbered); stock addresses table | [payload](modules/payload.md) "Hook sites"; [addresses](modules/addresses.md) |
| Stock-to-stock address map between two firmware builds | `tools/stockmap.py` |
| Multi-select on a list page (`m1_sel_*`); drag to reorder in an Edit mode (`m1_lift_*`) | `patch/selmode.c`, `patch/lift.c`; [select mode](modules/selmode.md) |
| Module doc index | [architecture](architecture.md) |

`uv run python -I tools/check.py --list` lists every test section; run the ones named below.

## Switch row (a persisted on/off setting)

Precedent: Now Playing > Track Position (`git show 2ef3283a`).

1. `tools/pod_pages.py`: new `ACT_<X> = <next unused id above the maximum>` with a comment saying
   where it is used. Add it to `SWITCH_ACTIONS` and a `Row('<Label>', ACT_<X>)` to the page's
   `layout`. If persisted, append its file name to `SETTING_FILES`, then increase `INFO_DUR` and
   `INFO_SFOLD` by one. The id is written only here: `tools/pod.py` generates `acts.h`.
2. `patch/m1plus.c`: add `{ACT_<X>, <x>_setting, <x>_toggle}` to the `pod_switch` table.
3. `patch/home.h`: `<X>_FILE` (`/mnt/data/m1plus/<name>`; state about library items goes on the
   card in `/mnt/mmc/.m1plus/`), plus the setter and getter declarations. Implement them in the
   feature's `.c` file with `home_write_atomic` or `home_set_digit` (temp file, then rename).
4. `patch/setfiles.c`: add `{<X>_FILE, K_CHAR}` and bump the count in the comment.
5. `tools/pod_i18n.py`: `_t(...)` for the label and any note; `tools/mod_icons.py`: the row icon.
6. Tests: the feature's module test, `settings/layout_tests`, `i18n`.
7. Docs: [settings](modules/settings.md) "Persisted choices", the module doc, `docs/settings-guide.md`.

## Value row and picker page

Precedent: Lyrics Text Size (`ACT_LYRSIZE`, `ACT_LYRSIZESET`).

- The value row's `ACT_` goes into `VALUE_ACTIONS` and `VALUE_INIT`; the picker's rows use a second
  `ACT_..SET` in `CHECK_ACTIONS`. The picker is its own `Page` (next recipe).
- `patch/m1plus.c`: add the pick definition that `pick_set_of` finds, and the value text.

## Own page (a new settings page)

Precedent: a plain list page is `m1plus_psmaxvol` or the Sleep Timer page; a page with its own
card type, the Volume page (`git show 5b68e831`).

1. `tools/pod_pages.py`:
   - `<X>_PAGE = Page('m1plus_<x>', 'm1plus_<x>_page', '<Title>', layout=[...])`.
   - Append `'m1plus_<x>'` at the END of `PAGE_ORDER`, so that no other page's number moves.
   - Add `<X>_PAGE_INDEX = page_index('m1plus_<x>')`.
   - Add the parent row `Row('<Title>', ACT_PAGE, <X>_PAGE_INDEX)`, or the feature's own `ACT_`.
2. `tools/pod.py`: add `'<X>'` to the macro tuple in `gen_stock_h` when C code needs
   `POD_<X>_PAGE`; new `.c` files go in the sources list, and cross-file payload symbols that
   nothing else references in `--undefined=`.
3. A new card type: a class in `pod_pages.py`, its widgets in `pod_ui.py`, its height in
   `pod_settings.py`, a branch in `test/pod/settings.py`'s layout walk (`isinstance(it, P.<Card>)`).
4. `patch/m1plus.c`:
   - A page that binds stock handlers or its own widgets: an `else if (index == POD_<X>_PAGE)`
     branch in `open_page` calling `<x>_opened(win)` (declared in `entries.h`).
   - Other code opens the page: `int pod_open_<x>(void)` (declared in `home.h`).
5. Strings: `tools/pod_i18n.py`; a term that stays English everywhere goes into `SAME_AS_ENGLISH`
   in `test/pod/i18n.py`.
6. `test/pod/settings.py` has the page keys: add the new one.
7. Preview: add a state to `STATE` in `tools/preview/preview_settings.py` and the page to its sheet.
   Run `uv run python -I tools/preview/preview_settings.py work/check/release/work/mod-release`,
   then crop with `tools/peek.py`.
8. Tests: a `test/pod/<x>.py` after the precedent's, plus `settings/layout_tests`, `i18n`,
   `assets`, `navbars`.
9. Docs: `docs/modules/<x>.md` with its row in [architecture](architecture.md), [settings](modules/settings.md)
   "Page tree", the user guide.

## Call-site hook (stock calls ours instead of a stock function)

Precedent: the Volume page's tap (`VOLUME_SITE`, hook 33, `git show 5b68e831`). Read
[safety](modules/safety.md) first. A boot-reachable site needs bounded work and must fall back
to stock.

1. `tools/pod_pins.py`: add `<X>_SITE = 0x...` and `<X>_PINS`: the site word, its delay slot, the
   instructions the hook relies on, and the prologue of every stock function it calls, each as
   `(addr, word, reason)`. Read words with `uv run python -I tools/stock.py addr ADDR [LEN]`
   (also `sym`, `callers`, `strings`; it finds the stock tree from a worktree too).
2. `tools/pod.py`:
   - `<X>_PINS` into the `check_pins(...)` sum in `patch_demo`.
   - The `struct.pack_into(... jal(ps['<fn>'], <X>_SITE))`.
   - The site into the hook-overlap tuple (`HOME_CLICK, HOME_INIT, ...`).
   - `--undefined=<fn>` and `'hook_<x>'` in `main`'s manifest.
   - Stock symbols the C code calls go in `FUNCTIONS` and `DATA`.
3. `patch/entries.h`: declare the hook with a `payload hook N` comment. On any failure it calls
   the stock function it replaced.
4. Tests that list every hook: `test/demo_diff.py` (`allow(...)` and its check),
   `test/pod/rows.py` (`allowed`), `test/pod/lyrics.py` (the manifest `hook*` keys), and the
   harness stub if the hook calls an unstubbed stock function.
5. Docs: a row in the [payload](modules/payload.md) "Hook sites" table (the next free number) and
   the [addresses](modules/addresses.md) row.

## New payload source file

1. Add `patch/<x>.c` to the sources list in `tools/pod.py` and declare its entry points in
   `patch/entries.h`.
2. Stock calls go through the `FUNCTIONS` table (it generates `stock.h`); grep `tools/pod.py`
   for a symbol before adding it.
3. Run `make format` after editing C.

## Rootfs binary patch (`tools/mod_<x>.py`)

Precedent: `tools/mod_bluealsa.py` (call-site hooks and a C payload in `bluealsa`).

1. `tools/mod_<x>.py`: pin the stock input by SHA-256 and exact offsets/bytes/ELF fields, raise
   `ValueError` on a mismatch, keep stock mode and mtime with `write_keep_mode`, leave the kernel
   `xImage` untouched.
2. `tools/build.py`: append `('mod_<x>', [])` to `STEPS` (a step that adds files implements `added_rels`).
3. `test/pod/<x>.py`: stock pin, determinism, mode/mtime, refusals on bad input, ELF/disasm
   checks, Unicorn execution of injected machine code.
4. Docs: `docs/modules/<x>.md` with rows in [architecture](architecture.md) and
   [pipeline](modules/pipeline.md); run `make test TEST=<x>,docs`.

## New stock firmware version

1. Put the package in `firmware/`, pin its SHA-256 in `tools/build.py`, set `STOCK_VERSION`, unpack
   it, then update the base steps and `DEMO_SHA` in `tools/mod_space.py`.
2. `tools/stockmap.py inventory`, `apply --write`, `verify`; `residual` lists the sites inside
   functions stock rewrote, which need reading.
3. The map cannot see these (each bit us): literals in the address range that are not addresses
   (colours; review every rewritten literal outside the verified pin tables), assembly text in `tools/pod.py`
   stubs (gp-relative offsets), stand-alone words (tool edits, displaced words, test
   expectations), GOT offsets poked by hand in test fixtures, jump tables relative to `$gp`, fake
   memory images sized for the old binary, machine-code blobs.
4. `hciplayer` (`tools/mod_player.py`; payload base against `.bss`) and `bluealsa`
   (`tools/mod_bluealsa.py`) are separate. Check each stock change against the hook's
   assumptions, not only the bytes. Pin each payload address (tests check).
5. Read stock's behaviour changes in the functions we call before trusting green tests, then `make dev`.

## Collateral to expect

- A page with a glass navbar capsule: set `m.nav_asset` to its built `ui/*.bin` in the page's test
  machine (precedent `test/pod/radio.py` `page_machine`).
- A new top-level icon PNG prefix goes into `NEW_IMAGES` in `test/pod/navbars.py`.
- A change to what stock `ui/*.bin` contains changes `test/navbars-stock.sha256`; regenerate it
  only when intended.
- User-visible changes update `docs/guide.md` and the other user guides.
