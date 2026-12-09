#!/usr/bin/env python3
"""Shared page/entry definitions for the M1+ Music payload.

One source of truth, consumed by both:
  tools/pod_ui.py   builds the ui/*.bin assets (widget trees)
  tools/pod.py      emits the C row/page tables (pages.h) and the ACT_*/INFO_* ids (acts.h) for patch/m1plus.c

Keeping the rows here means the asset a page shows and the action the payload takes on a tap can
never drift apart: the row's widget name, its label and its handler all come from one record.

Entry point: the payload hooks the Home screen's icon click dispatcher and intercepts exactly one
Home icon, HOME_ENTRY: the "M1+ Music" icon patch/home.c adds to the stock grid (id 99, which stock never
uses). Tapping it opens the entry page (PAGES[0]); the kill-switch file and every other icon (Tidal
included) fall through to stock behaviour.
"""
import pcregion
from pod_roles import CAPTION_H

# Home item ids (must match patch/offsets.inc HOME_*). The entry icon and the destinations rows open.
HOME_TIDAL = 1
HOME_UPDATE = 2      # systemset/updatemusic_page: Update Library
HOME_FOLDER = 4
HOME_GENRE = 7
HOME_COMPOSER = 8
HOME_HIRES = 9
HOME_FAV = 10
HOME_MOST = 11
HOME_RECENT = 12
HOME_RECENTADD = 13
HOME_CDRIPPER = 15
HOME_PLAYSET = 16
HOME_SYSSET = 17

HOME_ENTRY = 99   # the id of the added "M1+ Music" grid icon (no stock id; the dispatcher's table ends at 17)

# Row actions (mirror the enum in patch/m1plus.c).
ACT_HOME = 0     # open a stock Home destination through the stock dispatcher (arg = HOME_* id)
ACT_PAGE = 1     # open another M1+ Music page (arg = page index in PAGES)
ACT_PLAYER = 2   # go to Now Playing (stock on_backtoplayer_onclick)
ACT_COVER = 3    # open Cover Flow (patch/coverflow.c; its own page, built at runtime)
ACT_SHUFFLE = 4  # shuffle the library and play it (patch/shuffle.c; arg = SHUFFLE_*)
ACT_ARTISTS = 8  # open the Artists list (patch/artists.c; rows built at runtime from the stock query); arg 0 Artists, HOME_GENRE / HOME_COMPOSER: Genres / Composers on the same page
ACT_ALBUMS = 11  # open Albums in the last-used view: the grid (patch/albums.c) or the stock list
ACT_GRID = 9     # show the stock Shanling grid for this session (patch/home.c)
ACT_STARTUP = 10 # switch row: the persistent "Boot to M1+ Music" setting (patch/home.c)
ACT_LANDSCAPE = 12  # switch row: Cover Flow opens in landscape (patch/coverflow.c)
ACT_SHOT = 14    # the Screenshot row (Settings): a 5 s countdown, then the screen is written to /mnt/mmc/screenshots (patch/shot.c)
ACT_REBUILD = 15 # the Rebuild Covers row (Settings > Cover Flow): a confirm dialog, then a request that Home's cover build acts on (patch/m1plus.c, patch/homecover.c)
ACT_SHELF = 16    # switch row: the Recently Played shelf on the Home menu (patch/recent.c)
ACT_PLAYLISTS = 17  # open the Playlists page: a grid of mosaics of each playlist's album covers (patch/playlists.c)
ACT_SONGS = 18      # open the Songs page: the library as one list with a large title, sections and a jump rail (patch/songs.c)
ACT_DAILY = 19   # switch row: the Daily Mix card on the Home menu (patch/dailymix.c)
ACT_REGEN = 20   # action row (no chevron, like the Shuffle rows): make today's Daily Mix again with a new seed (patch/dailymix.c)
ACT_LIST = 21    # open a stock song list on the Songs page (patch/songs.c songs_open_list; arg = its HOME_* tile, where a window that will not open falls back)
ACT_IPOD = 22    # open the Pod, the virtual iPod Classic page: a fullscreen window with a touch click wheel (patch/ipod.c ipod_open)
ACT_PODCASTS = 23   # open the Podcasts page: the shows in /mnt/mmc/Podcasts and their episodes (patch/podcasts.c podcasts_open)
ACT_RADIO = 50    # open the Radio page: Stations, Recently Played, Radio Browser (the directory's top stations, countries and genres, a station's search) (patch/radiopage.c radio_open)
ACT_SUBSONIC = 93 # the Navidrome root page (patch/ndroot.c)
ACT_SEARCH = 35   # open the library search page (patch/search.c search_open; the stock search_page where ours will not open), the Search item of the menu and Extras
ACT_KB_EN = 27  # switch row (Settings > General > Keyboards): English, on by default (patch/keyboard.c kb_en_toggle); the only keyboard on is dimmed and takes no tap (kb_only_on)
ACT_KB_ZH = 28  # switch row (Settings > General > Keyboards): Chinese (Pinyin), off by default; on gives the on-screen keyboard a language key and the pinyin layer (patch/keyboard.c kb_zh_toggle)
ACT_NPPOS = 192  # value row (Settings > Now Playing): Center Info, what shows between the times: Off (the default), Track Position (5/10) or Audio Quality (FLAC 24/96); opens its picker page (arg = the page index; patch/nowplaying.c np_pos_setting, /mnt/data/m1plus/nowplaying-position)
ACT_NPPOSSET = 228  # picker row (Center Info): choose Off (arg 0), Track Position (1) or Audio Quality (2); a check shows on the chosen row (patch/nowplaying.c np_pos_set)
ACT_NPSHRINK = 218  # switch row (Settings > Now Playing): Shrink on Pause, on by default: the cover shrinks while paused or stopped and springs back on play (patch/nowplaying.c np_shrink_toggle, /mnt/data/m1plus/nowplaying-shrink)
ACT_NPAWAKE = 226  # switch row (Settings > Now Playing > Display Mode): Keep Screen On, off by default; on resets stock's screen-off countdown while playing in a display mode (patch/bigcover.c idle_awake_toggle, /mnt/data/m1plus/nowplaying-awake)
ACT_KB_FR = 191  # switch row (Settings > General > Keyboards): French (AZERTY), off by default; on gives the keyboard a French layer (patch/keyboard.c kb_fr_toggle)
ACT_CTHEME = 24  # value row: the Cassette Mode theme, Normal, Chrome, Metal or Auto; opens its picker page (arg = the page index); the payload shows the saved theme (patch/tape.c tape_theme)
ACT_STOCK = 29   # open a stock page by name (arg = index in STOCK_PAGES; patch/m1plus.c navigator_to, no context); some show a value of the stock state at the right
ACT_THEMESET = 31  # picker row (Cassette Theme): choose the theme (arg 0 Normal, 1 Chrome, 2 Metal, 3 Auto); a check shows on the chosen row (patch/tape.c tape_theme_set)
ACT_PEQ = 57      # value row (Settings > Playback > EQ): what the equalizer plays (Off, the 10-Band EQ's curve or the preset's name); opens the Equalizer page (arg = its page index; patch/peq_ui.c)
ACT_INFO = 33     # an information row of the About page: a label and a grey value at the right, no chevron, not tappable (arg = INFO_*: where patch/m1plus.c reads the value; INFO_STATIC: the Row's own text)
ACT_PCDIR = 137    # value row (Settings > Library > Podcasts): Podcast Directory, Apple Podcasts (the default) or Podcast Index, where the search and the lookup of a show's id go; opens its picker page (arg = the page index; patch/podcasts.c pcdir_setting). Dimmed and inert while Podcast Discover is off. File /mnt/data/m1plus/podcast-directory
ACT_PCDIRSET = 138 # picker row (Podcast Directory): choose Apple Podcasts (arg 0) or Podcast Index (arg 1); a check shows on the chosen row (patch/podcasts.c pcdir_set)
ACT_PCSEARCH = 34  # switch row (Settings > Library > Podcasts): Podcast Discover, on by default; off hides Discover and the search level (patch/podcasts.c pcsearch_toggle, /mnt/data/m1plus/podcast-online-search)
ACT_BOOKS = 144   # open the Audiobooks page: the books in /mnt/mmc/Audiobooks and their parts (patch/bkpage.c books_open)
ACT_FOLDERS = 37  # open the Folders page: the card's folders and audio files in our list (patch/folders.c; arg = HOME_FOLDER, where a window that will not open falls back to the stock folder_page)
ACT_CLEARCACHE = 42  # action row (Settings > Developer > Tools): a confirm dialog, then every cached cover but Cover Flow's position is deleted in steps (patch/homecover.c homecover_clear)
ACT_CLEARDUR = 44  # action row (Settings > Developer > Cache): a confirm dialog, then the track durations table is deleted (patch/durations.c dur_clear); Home measures the songs again
ACT_CCLIST = 43    # value row (Settings > Developer > Cache: No art, Missing): a count, and when it is not zero a chevron and a tap that opens the plain list of those albums (arg = the INFO_CC_* of its count; patch/covlist.c)
ACT_BATTPCT = 36  # switch row (Settings > Battery): Battery Percentage, off by default; on shows the gauge's exact charge beside the battery outline (patch/battery.c battpct_toggle, /mnt/data/m1plus/battery-percentage)
ACT_VREC = 38     # value row (Settings > Now Playing > Vinyl Mode): the record colour, Black or Cover (tinted from the cover); opens its picker page (arg = the page index; patch/vinyl.c vinyl_record)
ACT_RECSET = 39   # picker row (Record): choose the colour (arg = its index in vinyl_art.RECORD_NAMES); a check shows on the chosen row (patch/vinyl.c vinyl_record_set)
ACT_VTHEME = 40   # value row (Settings > Now Playing > Vinyl Mode): the plinth theme, Graphite or White; opens its picker page (arg = the page index; patch/vinyl.c vinyl_theme)
ACT_VTHSET = 41   # picker row (Base): choose the theme (arg = its index in vinyl_art.THEME_NAMES); a check shows on the chosen row (patch/vinyl.c vinyl_theme_set)
ACT_UPDATE = 45   # link row (Settings > General): Software Update, our own page (patch/update.c update_open): check GitHub for a newer release, download it to the card, hand over to the stock TF card update
ACT_BG = 46       # value row (Settings > Appearance > Background): Black or Tinted; opens its picker page (arg = the page index); the payload shows the saved background (patch/palette.c pal_bg_mode)
ACT_BGSET = 47    # picker row (Background): choose the background (arg 0 Black, 1 Tinted); a check shows on the chosen row, and the choice applies at once (patch/palette.c pal_bg_set)
ACT_ACCENT = 48    # value row (Settings > Appearance > Accent): the accent's name; opens its picker page (arg = the page index); the payload shows the saved accent (patch/palette.c pal_accent_saved)
ACT_PEQ_SWITCH = 58  # the Equalizer page's rows (PEQ_PAGE.layout, not exported to the payload: patch/peq_ui.c binds them itself): stock's Equalizer switch ...
ACT_PEQ_PICK = 59    # ... and a picker row (10-Band EQ, a preset), a check on the one that plays
ACT_PEQ_AUTOEQ = 60  # ... and the Presets page's Download from AutoEq row (patch/autoeq.c autoeq_open)
ACT_PEQ_PRESET = 61  # a preset's picker row on the Equalizer page: the check (no chevron); a tap selects it
ACT_PEQ_PREAMP = 62  # the preset page's preamp row (PEQP_PAGE: a grey value, no chevron, no touch) ...
ACT_PEQ_BAND = 63    # ... and its band rows (two lines: the frequency and gain, the type and Q; no touch)
ACT_PEQ_PRESETS = 64  # the Equalizer page's last card: the link row Presets (a grey count of the preset files, the chevron; opens the Presets page: patch/peq_ui.c, patch/peqlib.c)
ACT_PEQ_LIB = 65      # a preset file's row on the Presets page: two lines (the name, a grey line), a chevron, 60 px (opens its Preset page: patch/peqlib.c)
ACT_PEQ_TENBAND = 67  # the Equalizer page's bottom card, first row: the link row 10-Band EQ (a grey curve name, the chevron; opens the 10-Band editor: patch/peq_ui.c, patch/tenband.c)
ACT_PEQ_TCURVE = 68   # the editor's Curve row (TENBAND_PAGE): a grey curve name and the chevron; opens the Curve page ...
ACT_PEQ_TPREAMP = 69  # ... its Preamp row (a grey "Auto · -5.0 dB" or "-3 dB", the chevron; opens the Preamp page) ...
ACT_PEQ_TRESET = 70   # ... and its Reset row (white, plain: no glyph, no chevron)
ACT_PEQ_CPICK = 71    # the Curve page's rows (a check on the current curve) ...
ACT_PEQ_PAUTO = 72    # ... and the Preamp page's Auto row (the cut Auto makes now in grey, then a check) ...
ACT_PEQ_PVAL = 73     # ... and its 0 dB .. -12 dB rows (the payload writes their text)
ACT_PEQ_DELETE = 66   # the Preset page's Delete Preset row: red, no glyph, no chevron (confirms, then unlinks the file: patch/peqpage.c, patch/peq_ui.c peq_delete)
ACT_PEQ_RENAME = 75   # the Preset page's Rename Preset row (white, plain: no glyph, no chevron), above Delete Preset in one card
ACT_LOCKON = 79   # switch row (Settings > Lock Screen > Enable): stock's lock screen switch, the byte screensaver_mode saved as [SYSSET] SCREENSAVER (patch/lockscreen.c lk_enabled_toggle)
ACT_LOCKSET = 88  # picker row (Lock Screen): choose the layout (arg 0 Large Cover, 1 Mini Player); a check shows on the chosen row; it applies the next time the lock screen opens (patch/lockscreen.c lk_layout_set)
ACT_VOLKEYS = 89  # switch row (Settings > Library > Cover Flow): Volume Buttons, off by default; on, the volume keys step our Cover Flow shelf (patch/coverflow.c cf_volkey)
ACT_PEQ_TSAVE = 76    # the 10-Band editor's Save as Preset row (white, plain, its own card at the bottom): the name entry, then a new preset file of the curve (patch/tenband.c tb_on_save)
ACT_ACCENTSET = 49 # picker row (Accent): choose the accent (arg = its index in ACCENT_VALUES); a check shows on the chosen row and the choice applies at once (patch/palette.c pal_accent_set)
ACT_SFDEL = 51    # information row of Settings Files (Settings > Developer > Tools): a setting file's label and its value, like ACT_INFO, but tappable while the file is there: a confirm, then the file is deleted (arg = INFO_SF + k; patch/setfiles.c setfiles_delete)
ACT_SFOLD = 52    # value row of Settings Files: Unsupported Files, the count of retired files (arg = INFO_SFOLD); a chevron and a tap that opens their list (patch/covlist.c kind 2) only while the count is not zero
ACT_SFDELALL = 53 # action row of Settings Files: Delete Unsupported Files, a confirm, then every retired file is deleted (patch/m1plus.c unsupported_delete_ask)
ACT_AZRAIL = 77   # switch row (Settings > Library): Index Rail, on by default; on shows the A-Z rail and its bubble on the A-Z lists (patch/azlist.c azrail_toggle, /mnt/data/m1plus/appearance-index-rail)
ACT_AZHEAD = 78   # switch row (Settings > Library): Section Headers, on by default; off drops the section letters and the pinned header and closes the rows up (patch/azlist.c azhead_toggle, /mnt/data/m1plus/appearance-headers)
ACT_RESETALL = 54 # action row of Developer > Tools: Reset All Settings, a confirm, then every settings file is deleted (patch/m1plus.c reset_all_ask, patch/setfiles.c setfiles_reset_all)
ACT_REGION = 55    # value row (Settings > Library > Podcasts): the Podcast Region, the storefront the podcast search and Discover use, or Automatic; opens its picker page (arg = the page index; patch/pcregion.c pcregion_value)
ACT_AREBUILD = 92  # action row (Settings > Library): Rebuild Artist Photos, a confirm dialog, then the request file Home's artist photo pass acts on (patch/m1plus.c arebuild_ask, patch/homecover.c)
ACT_REGIONSET = 56 # picker row (Podcast Region): choose Automatic (arg 0) or a storefront (arg = its index in pcregion.CODES + 1); a check shows on the chosen row (patch/pcregion.c pcregion_set)
ACT_NDVALUE = 94  # value row of the Navidrome Server page (patch/ndserver.c, tools/pod_ndserver.py): a grey value and the chevron, no glyph; that page binds its own rows, so no table of patch/m1plus.c has it
ACT_NDACT = 95    # action row of the Navidrome Server page: Sync Now, Sign Out (no accessory, no glyph)
ACT_CHGLIM = 80     # value row (Settings > Battery): Charge Limit, the saved limit ("80%" .. "100%"); opens its picker page (arg = the page index; patch/charging.c chg_limit)
ACT_CHGLIMSET = 81  # picker row (Charge Limit): choose the limit (arg = 80, 85, 90, 95 or 100, no limit); a check shows on the chosen row (patch/charging.c chg_set)
ACT_IDLE = 82       # value row (Settings > Now Playing > Idle Display): where Now Playing goes after ten seconds, Off, Album Cover, Cassette, Vinyl, Lyrics or VU Meter (the payload shows stock's Cover mode byte and the saved destination); opens its picker page (arg = the page index; patch/bigcover.c idle_choice)
ACT_LYRSIZE = 135   # value row (Settings > Now Playing > Lyrics Text Size): Small, Medium or Large (the saved file nowplaying-lyrics-size); opens its picker page (arg = the page index; patch/lyrics.c ly_size)
ACT_SCROBPAGE = 139 # value row (Settings > Library): Scrobbling, On or Off as the switch on its page; opens the Scrobbling page (arg = its page index; patch/scrobble.c scrobble_setting)
ACT_LYRSIZESET = 136 # picker row (Lyrics Text Size): choose Small (arg 0), Medium (1) or Large (2); a check shows on the chosen row (patch/lyrics.c ly_size_set)
ACT_IDLESET = 83    # picker row (Idle Display): choose Off (arg 0), Album Cover (1), Cassette (2), Vinyl (3), Lyrics (4) or VU Meter (5); a check shows on the chosen row (patch/bigcover.c idle_set)
ACT_LOCKWP = 84     # link row (Settings > Lock Screen): Wallpaper, our own picker page (patch/lockscreen.c lkwp_open).
ACT_LOCKSTYLE = 85  # value row (Settings > Lock Screen): Player Style, the saved layout (Large Cover / Mini Player); opens its picker page (arg = the page index; patch/lockscreen.c lk_layout)
ACT_LOCKINFO = 87   # link row (Settings > Lock Screen): Custom Wallpaper, the instructions on a Release Notes page of our own (patch/relnotes.c lockinfo_open)
ACT_NEXTALBUM = 90  # value row (Settings > Playback): Continue Playing, Off (the default) or Next Albums; opens its picker page (arg = the page index; patch/nextalbum.c na_setting). Next Albums plays the next album of the list an album was opened from when its queue ends (/mnt/data/m1plus/playback-next-album)
ACT_NASET = 91      # picker row (Continue Playing): choose the mode (arg = 0 Off, 1 Next Albums; 2 Auto Mix is planned); a check shows on the chosen row (patch/nextalbum.c na_set)
ACT_LOCKTIME = 86   # switch row (Settings > Lock Screen): Show Time, stock's lock screen clock switch, the byte screensaver_timeshow saved as [SYSSET] SSAVERTIMESHOW (patch/lockscreen.c lk_time_toggle)
ACT_LISTENS = 227   # switch row (Settings > Library): Listening Stats, on by default; the local songs' listens go to /mnt/mmc/.m1plus/listens/ (patch/scrobble.c listens_toggle, patch/listens.c, /mnt/data/m1plus/listening-history)
ACT_SCROBBLE = 96   # switch row (Settings > Library): the scrobble log, off by default; on, listens go to /mnt/mmc/.scrobbler.log (patch/scrobble.c scrobble_toggle, /mnt/data/m1plus/scrobbling)
ACT_LIGHT = 97      # value row (Settings > Display): Screen Timeout, stock's backlight time (Never, 15s, 30s, 1min, 5min: the word lighttime_index saved as [SYSSET] LIGHTTIME); opens its picker page (arg = the page index; patch/display.c disp_light)
ACT_LIGHTSET = 98   # picker row (Screen Timeout): choose the time (arg = stock's index, 0 Never .. 4 5min); a check shows on the chosen row (patch/display.c disp_light_set)
ACT_LED = 99        # value row (Settings > Display): LED Light, stock's lamp mode (Off, Green, Blue: the byte atmosphereled_mode saved as [SYSSET] ATMOSPHERELEDMODE); opens its picker page (arg = the page index; patch/display.c disp_led)
ACT_LEDSET = 100    # picker row (LED Light): choose the mode (arg = stock's value, 0 off, 1 green, 2 blue); a check shows on the chosen row (patch/display.c disp_led_set)
ACT_LEDFOLLOW = 101 # switch row (Settings > Display > LED Light): Follow Screen, stock's switch of the same name (the byte ledfollowscreen_flag saved as [SYSSET] LEDFOLLOWSCREEN; patch/display.c disp_follow_toggle)
ACT_KEYLOCK = 102     # value row (Settings > Buttons & Power): Button Lock, stock's key lock (Off, Volume, Buttons, Both: the byte keylock_flag saved as [SYSSET] LOCKFLAG and the word keylock_mode as LOCKMODE); opens its picker page (arg = the page index; patch/keyspower.c kp_lock)
ACT_KEYLOCKSET = 103  # picker row (Button Lock): choose Off (arg 0) or stock's mode (1 volume keys, 2 the other keys, 3 both); a check shows on the chosen row (patch/keyspower.c kp_lock_set)
ACT_TAPWAKE = 104     # value row (Buttons & Power): Tap to Wake (Off, Single, Double); opens its picker page (arg = the page index; patch/keyspower.c kp_tap)
ACT_STANDBY = 105     # switch row (Buttons & Power): Auto-Standby, stock's switch (the byte standbyflag saved as [SYSSET] STANDBYMODE; turning it on turns Auto-Shutdown off; patch/keyspower.c kp_standby_toggle)
ACT_SHUTDOWN = 106    # value row (Buttons & Power): Auto-Shutdown, stock's savepowermode (Off, 1min, 3min, 5min, 10min, 20min, 30min, 60min saved as [SYSSET] SAVEPOWERMODE; turning it on turns Auto-Standby off); opens its picker page (arg = the page index; patch/keyspower.c kp_shutdown)
ACT_SHUTDOWNSET = 107 # picker row (Auto-Shutdown): choose the word (arg = stock's savepowermode, 0 off .. 7 60min); a check shows on the chosen row (patch/keyspower.c kp_shutdown_set)
ACT_ASPAGE = 172      # value row (Settings > Library): Split Artists, On or Off as the switch on its page; opens the Split Artists page (arg = its page index; patch/artsplit.c as_setting)
ACT_ASPLIT = 173      # switch row (Split Artists page): Split Artists, off by default (patch/artsplit.c as_toggle, /mnt/data/m1plus/library-artist-split)
ASSEP_LABELS = (';', '/', '&', ',', 'feat.', 'vs.', 'x', '+', 'with', 'and')   # the splitter's separators in M1_SPLIT_* bit order (patch/common.h)
for _k in range(len(ASSEP_LABELS)): globals()[f'ACT_ASSEP{_k}'] = 174 + _k   # ACT_ASSEP0 .. ACT_ASSEP9: switch rows (Split Artists page, Separators): separator bit k, no glyph (patch/artsplit.c as_sep_toggle)
ASSEP_ACTIONS = tuple(174 + _k for _k in range(len(ASSEP_LABELS)))
ACT_GSPAGE = 197      # value row (Settings > Library): Split Genres, On or Off as the switch on its page; opens the Split Genres page (arg = its page index; patch/genresplit.c gs_setting)
ACT_GSPLIT = 198      # switch row (Split Genres page): Split Genres, off by default (patch/genresplit.c gs_toggle, /mnt/data/m1plus/library-genre-split)
GSSEP_BITS = (0, 1, 2, 3, 7)   # the separators a genre splits on: the punctuation ones (patch/genresplit.h GS_ALL); the words (feat., vs., x, with, and) join artists, not genres
GSSEP_LABELS = tuple(ASSEP_LABELS[_k] for _k in GSSEP_BITS)
for _k in GSSEP_BITS: globals()[f'ACT_GSSEP{_k}'] = 199 + _k   # ACT_GSSEP0 .. 3 and 7: switch rows (Split Genres page, Separators): separator bit k, no glyph (patch/genresplit.c gs_sep_toggle)
GSSEP_ACTIONS = tuple(199 + _k for _k in GSSEP_BITS)
ACT_RGBROW = 143      # value row (LED Light, a card of its own under the choices, shown only while Dynamic is chosen): Theme, the Dynamic lamp's theme name; opens the Theme page (arg = its page index; patch/tracklamp.c tl_theme)
ACT_RGBTHEME = 140    # picker row (Theme, opened by the LED Light page's Theme row): choose the theme (arg = 0 .. 5, patch/tracklamp.h TL_REFERENCE ..; patch/tracklamp.c tl_theme_set)
ACT_ROTATE = 153      # switch row (Settings > Display): Screen Rotation, stock's two choices of systemset/screenrotate_page as one switch (the word rotate_mode, 0 = 0 degrees, 1 = 180 degrees, saved as [SYSSET] ROTATEMODE, then tk_set_lcd_orientation; patch/display.c disp_rotate_toggle)
ACT_CARMODE = 154     # switch row (Settings > Buttons & Power): Car Mode, stock's row 6 of systemset/sysset_page (the byte car_mode saved as [SYSSET] CARMODE, then carmode_startflag cleared; patch/keyspower.c kp_car_toggle)
ACT_LB = 108       # value row (Settings > Library): ListenBrainz, the account's user name (Not Set, Invalid Token, or nothing until a check); opens the ListenBrainz page (arg = its page index; patch/scrobpage.c lb_row_text)
ACT_SCROBUP = 109  # action row (Settings > Library): Upload Scrobbles, the card's .scrobbler.log sent to ListenBrainz now (patch/scrobpage.c lb_upload_tap)
ACT_LF = 113       # value row (Settings > Library): Last.fm, the account's user name (Not Set, Sign-in Failed); opens the Last.fm page (arg = its page index; patch/scrobpage.c lf_row_text)
ACT_LBAUTO = 112   # switch row (Settings > Library, a card of its own under the Scrobbling card): Auto Upload, off by default; on, the log is uploaded by itself whenever the Wi-Fi is connected (patch/scrobble.c scrobble_auto_toggle, /mnt/data/m1plus/scrobble-auto)
ACT_PLAYMODE = 129    # value row (Settings > Playback Settings): Play Mode, the mode as shown (List Play, Repeat Track, Shuffle, Repeat All); opens its picker page (arg = the page index; patch/playset.c ps_playmode)
ACT_PLAYMODESET = 130 # picker row (Play Mode): choose the mode (arg = 0 .. 3 as shown, pod_set_mode; patch/playset.c ps_playmode_set)
ACT_GAPLESS = 133     # switch row (Playback Settings): Gapless, stock's switch (mclSetGaplessMode, saved as [PLAYSET] GAPLESS; patch/playset.c ps_gapless_toggle)
ACT_MEMPLAY = 134     # value row (Playback Settings): Memory Playback, stock's word memory_play (Off, Track, Location); opens its picker page (patch/playset.c ps_memplay)
ACT_MEMPLAYSET = 131  # picker row (Memory Playback): choose the word (arg = 0 .. 2; patch/playset.c ps_memplay_set)
ACT_FOLDERSKIP = 132  # switch row (Playback Settings): Folder Skip, stock's switch (mclSetJumpFolder, saved as [PLAYSET] JUMPFOLDER; patch/playset.c ps_folderskip_toggle)
ACT_GAIN = 114        # value row (Playback Settings): Gain, stock's gain mode (Low, High); dimmed and inert while Line Out is on; opens its picker page (patch/playset.c ps_gain)
ACT_GAINSET = 115     # picker row (Gain): choose the mode (arg = 0 low, 1 high; patch/playset.c ps_gain_set)
ACT_REPLAYGAIN = 116  # value row (Playback Settings): ReplayGain (Off, Track, Album); opens its picker page (patch/playset.c ps_replaygain)
ACT_RGSET = 117       # picker row (ReplayGain): choose the mode (arg = 0 .. 2; patch/playset.c ps_replaygain_set)
ACT_FILTERSET = 118   # picker row (Digital Filter, opened by a plain link row): choose the filter (arg = 0 .. 7, stock's order; patch/playset.c ps_filter_set)
ACT_DSD = 119         # value row (Playback Settings): DSD Output Mode (D2P, DOP, Native); opens its picker page (patch/playset.c ps_dsd)
ACT_DSDSET = 120      # picker row (DSD Output Mode): choose the mode (arg = 0 .. 2; patch/playset.c ps_dsd_set)
ACT_DIGITAL = 121     # switch row (Playback Settings): Digital Output, stock's switch (mclSetLineOut, saved as [PLAYSET] DIGITALMODE; patch/playset.c ps_digital_toggle)
ACT_USBVOL = 122      # value row (Playback Settings): USB Volume, stock's usbvol_mode (Fixed, Variable); opens its picker page (patch/playset.c ps_usbvol)
ACT_USBVOLSET = 123   # picker row (USB Volume): choose the mode (arg = 0 fixed, 1 variable; patch/playset.c ps_usbvol_set)
ACT_FOLDERCOVER = 124 # switch row (Settings > Library): Folder Album Cover, stock's switch (the byte foldercover_flag saved as [PLAYSET] FOLDERCOVER; patch/playset.c ps_foldercover_toggle)
ACT_MAXVOL = 125     # value row (Playback Settings): Max Volume, stock's max_volume (the number); opens its slider page (patch/playset.c ps_value_text)
ACT_BOOTVOL = 126    # value row (Playback Settings): Default Volume, Memory when boot_volflag is 1, else boot_volume; opens its page
ACT_BALANCE = 127    # value row (Playback Settings): Channel Balance, stock's balance as its page writes it (L3, 0, R2); opens its slider page
ACT_MONO = 145        # switch row (Playback Settings, Volume card): Mono Audio, ours (/mnt/data/m1plus/playback-mono; patch/stereoset.c stereo_mono_toggle)
ACT_XFEED = 146       # value row (Playback Settings, Volume card): Crossfeed (Off, Low, Medium, High); opens its picker page (patch/stereoset.c stereo_crossfeed)
ACT_XFEEDSET = 147    # picker row (Crossfeed): choose the level (arg = 0 .. 3; patch/stereoset.c stereo_crossfeed_set); a check shows on the chosen row
ACT_XFADE = 215       # value row (Playback Settings): Crossfade (Off, or N s); opens the Crossfade page (patch/xfadeset.c xfade_on, xfade_sec)
ACT_XFADESET = 216    # switch row (Crossfade page): Crossfade on or off, off by default (patch/xfadeset.c xfade_on_toggle); the page's other items show only while it is on
ACT_XFADEAUTO = 217   # switch row (Crossfade): Keep Albums Gapless, on by default (patch/xfadeset.c xfade_auto_toggle); dimmed and inert while Off
ACT_BOOTMEM = 128    # switch row (the Default Volume page): Volume Memory, stock's byte boot_volflag (saved as [PLAYSET] BOOTVOLFLAG; patch/playset.c ps_bootmem_toggle)
ACT_LANG = 150       # value row (Settings > General): Language, stock's language word (the language's own name; opens its picker page, arg = the page index; patch/language.c lang_get)
ACT_LANGSET = 151    # picker row (Language): choose the language (arg = stock's word 0 .. 12, the order of stock's language page); stock's click handler's changes, then Home (patch/language.c lang_set)
ACT_DTAUTO = 157      # switch row (Settings > General > Date & Time): Set Automatically, stock's switch (the byte auto_sync_nettime saved as [SYSSET] AUTOSYNCTIME, and the sync request sync_nettime_flag; patch/datetime.c dt_auto_toggle)
ACT_DTZONE = 158      # value row (Date & Time): Time Zone, the saved zone's label of our 43-zone table; opens its picker page (arg = the page index), always live, whatever Set Automatically says (patch/datetime.c dt_zone)
ACT_DTZONESET = 159   # picker row (Time Zone): choose the zone (arg = the saved index, [SYSSET] TIMEZONE; patch/datetime.c dt_zone_set)
ACT_DTDATE = 160      # value row (Date & Time): Date, the local date; opens the Date page (arg = the page index), dimmed while Set Automatically is on
ACT_DTTIME = 161      # value row (Date & Time): Time, the local time (12 or 24 hours as 24-Hour Time says); opens the Time page, dimmed while Set Automatically is on
ACT_DT24 = 162        # switch row (Date & Time): 24-Hour Time, stock's switch (the byte time24hflag saved as [SYSSET] TIME24H, the status bar clock's format; patch/datetime.c dt_24h_toggle)
ACT_DTFIELD = 163     # value row (the Date and Time pages): Year, Month, Day, Hour or Minute of the date being set; opens its picker page (arg = the page index; the field is the page's place among DTFIELD_PAGES)
ACT_DTSET = 164       # picker row (Year, Month, Day, Hour, Minute): choose a value of the date being set (arg = field * 4096 + value; patch/datetime.c dt_set)
ACT_DTAPPLY = 165     # action row (the Date and Time pages): Set Date / Set Time (arg 0 / 1): stock's set_systime, then back (patch/datetime.c dt_apply)
ACT_NETAIR = 166       # switch row (Settings > Network Services): AirPlay, stock's switch (the byte airplayflag, [SYSSET] AIRPLAY; patch/netservice.c ns_airplay_toggle)
ACT_NETDLNA = 167      # switch row (Network Services): DLNA, stock's switch (the byte dlnaflag, [SYSSET] DLNA; patch/netservice.c ns_dlna_toggle)
ACT_NETTRANS = 168     # link row (Network Services): Wi-Fi Transfer, our page (arg = its page index) unless Wi-Fi is off: then a toast (patch/netservice.c ns_transfer_open)
ACT_SLEEPSET = 170    # picker row (the Sleep Timer page, opened by Now Playing's More sheet and the Control Center tile): choose the time (arg = an index of SLEEP_VALUES, 0 off; stock's sleepflag byte and sleep_time word; patch/sleeptimer.c st_set)
ACT_SLEEPLEFT = 171   # information row (the Sleep Timer page, a card of its own under the choices, shown only while a timer runs): Time Left, H:MM rounded up to the minute (patch/sleeptimer.c st_left_text); no chevron, no touch
ACT_BATTHIST = 188     # switch row (Battery History page): Battery History, off by default; records the last 24 hours of battery level and use (patch/batthist.c bh_toggle, /mnt/data/m1plus/battery-history)
ACT_BHPAGE = 190      # value row (Settings > Battery): Battery History, On or Off as the switch on its page; opens the Battery History page (arg = its page index; patch/batthist.c bh_setting)
ACT_BTCODECSET = 184  # picker row (the Audio Codec page of the Bluetooth page): choose the preferred codec (arg = stock's btcoding 0 .. 7; patch/btpage.c bp_codec_set: the init guard, stock's confirm while a device is connected, then stock's Quality choice)
ACT_LUNOW = 193       # action row (Settings > Library > Update Library): Update Now, stock's scan dialog with no context, a full scan (patch/libupdate.c lu_update_now)
ACT_LUFOLDERS = 194   # link row (Update Library): Choose Folders: the card check, then our folder picker (patch/libupdate.c lu_folders, patch/lupick.c)
ACT_SWAPKEYS = 196    # switch row (Buttons & Power): Swap Prev / Next, off by default; on swaps the physical previous and next buttons (patch/keyspower.c kp_swap_toggle and kp_key_map, /mnt/data/m1plus/buttons-swap)
ACT_SEEKKEYS = 225    # switch row (Buttons & Power): Hold to Seek, on by default; long-press prev/next seeks anywhere including screen off (patch/keyspower.c kp_seek_toggle and kp_seek_boot, /mnt/data/m1plus/buttons-seek)
ACT_VOLTAP = 219      # switch row (Buttons & Power): Tap for Volume, on by default; off makes the status bar tap do nothing (patch/volume.c vol_tap_toggle and vol_tap_open, /mnt/data/m1plus/volume-tap)
ACT_COVNAME = 220     # switch row (the Cover page): Name on Cover, the playlist's PLC_FLAG_NAME (patch/plcpage.c plcpage_name; dimmed and inert while Albums is chosen)
ACT_CFSTART = 221     # value row (Settings > Library > Cover Flow > Start At): Playing Album (default), Last Position or First Album (the saved file /mnt/data/m1plus/coverflow-start); opens its picker page (arg = the page index; patch/coverflow.c coverflow_start)
ACT_CFBAR = 223       # switch row (Settings > Library > Cover Flow > Slider): on by default; off, the main Cover Flow page has no row of ticks (the saved file /mnt/data/m1plus/coverflow-slider; patch/coverflow.c coverflow_bar)
ACT_CFSTARTSET = 222  # picker row (Start At): choose Playing Album (arg 0), Last Position (1) or First Album (2); a check shows on the chosen row (patch/coverflow.c coverflow_start_set)
ACT_TAPWAKESET = 224  # picker row (Tap to Wake): choose Off (arg 0), Single Tap (1, stock DOUBLEWAKE) or Double Tap (2, screen-off software double tap in /mnt/data/m1plus/double-tap-wake); patch/keyspower.c kp_tap_set
ACT_CRRUN = 210       # action row (Settings > Developer > Tools > Card Script): Run Now, starts /usr/bin/m1plus-run (patch/cardrun.c cardrun_run); reads Stop during a run and then SIGTERMs it (cardrun_stop); 211 is unused
ACT_CRLOG = 212       # link row (Card Script): View Log, the log as a Release Notes page of our own (patch/relnotes.c cardlog_open)
ACT_CRSRC = 214       # link row (Card Script): View Script, the card's m1plus-run.sh as a Release Notes page of our own (patch/relnotes.c cardsrc_open)
ACT_LUAUTO = 195      # switch row (Update Library): Auto Update, stock's switch (the byte autoscan_flag saved as [SYSSET] AUTOSCAN; patch/libupdate.c lu_auto_toggle)
ACT_PDLABELS = 209    # switch row (Settings > Appearance): Control Labels, on by default; off hides the Control Center tile captions (patch/pulldown.c pd_labels_toggle, /mnt/data/m1plus/pulldown-labels)
ACT_SURFACE = 229
ACT_SURFACESET = 230
ACT_BATSTYLE = 231
ACT_BATSTYLESET = 232
_ACTS = [v for k, v in globals().items() if k.startswith('ACT_')]
assert len(set(_ACTS)) == len(_ACTS), 'two ACT_* share an id (patch/m1plus.c mirrors them)'
SWITCH_ACTIONS = (ACT_ASPLIT, ACT_GSPLIT) + ASSEP_ACTIONS + GSSEP_ACTIONS + (ACT_STANDBY, ACT_STARTUP, ACT_LANDSCAPE, ACT_SHELF, ACT_DAILY, ACT_KB_EN, ACT_KB_FR, ACT_KB_ZH, ACT_PCSEARCH, ACT_BATTPCT, ACT_PEQ_SWITCH, ACT_AZRAIL, ACT_AZHEAD, ACT_LOCKON, ACT_LOCKTIME, ACT_VOLKEYS, ACT_LEDFOLLOW, ACT_SCROBBLE, ACT_LBAUTO, ACT_GAPLESS, ACT_FOLDERSKIP, ACT_DIGITAL, ACT_FOLDERCOVER, ACT_BOOTMEM, ACT_MONO, ACT_BATTHIST, ACT_NPSHRINK, ACT_NPAWAKE)
SWITCH_ACTIONS += (ACT_ROTATE, ACT_CARMODE, ACT_NETAIR, ACT_NETDLNA, ACT_LUAUTO, ACT_SWAPKEYS, ACT_SEEKKEYS, ACT_VOLTAP, ACT_LISTENS, ACT_PDLABELS, ACT_XFADEAUTO, ACT_XFADESET, ACT_CFBAR)
NO_CHEVRON_ACTIONS = (ACT_PLAYER, ACT_SHUFFLE, ACT_REGEN)   # rows that play or act in place (a switch or a value row has none either)
VALUE_ACTIONS = (ACT_ASPAGE, ACT_GSPAGE, ACT_PCDIR, ACT_CTHEME, ACT_VREC, ACT_VTHEME, ACT_CCLIST, ACT_SFOLD, ACT_BG, ACT_ACCENT, ACT_REGION, ACT_PEQ, ACT_PEQ_PRESETS, ACT_PEQ_TENBAND, ACT_CHGLIM, ACT_BHPAGE, ACT_LOCKSTYLE, ACT_IDLE, ACT_LYRSIZE, ACT_CFSTART, ACT_NEXTALBUM, ACT_NDVALUE, ACT_LIGHT, ACT_LED, ACT_KEYLOCK, ACT_TAPWAKE, ACT_SHUTDOWN, ACT_LB, ACT_LF, ACT_SCROBPAGE, ACT_PLAYMODE, ACT_MEMPLAY, ACT_GAIN, ACT_REPLAYGAIN, ACT_DSD, ACT_USBVOL, ACT_MAXVOL, ACT_BOOTVOL, ACT_BALANCE, ACT_RGBROW, ACT_XFEED, ACT_XFADE, ACT_NPPOS)    # rows with a grey value at the right, left of the chevron (the widget pod_value<row>); they open a picker page (arg = its page index)
CHECK_ACTIONS = (ACT_PCDIRSET, ACT_THEMESET, ACT_RECSET, ACT_VTHSET, ACT_BGSET, ACT_ACCENTSET, ACT_LOCKSET, ACT_REGIONSET, ACT_CHGLIMSET, ACT_PEQ_PICK, ACT_PEQ_CPICK, ACT_PEQ_PAUTO, ACT_PEQ_PVAL, ACT_IDLESET, ACT_LYRSIZESET, ACT_CFSTARTSET, ACT_NASET, ACT_LIGHTSET, ACT_LEDSET, ACT_KEYLOCKSET, ACT_TAPWAKESET, ACT_SHUTDOWNSET, ACT_RGBTHEME, ACT_PLAYMODESET, ACT_MEMPLAYSET, ACT_GAINSET, ACT_RGSET, ACT_FILTERSET, ACT_DSDSET, ACT_USBVOLSET, ACT_XFEEDSET, ACT_SLEEPSET, ACT_NPPOSSET)   # picker rows: a check at the right of the chosen one (the image pod_check<row>), no icon
ACTION_ACTIONS = NO_CHEVRON_ACTIONS + (ACT_LUNOW, ACT_SHOT, ACT_REBUILD, ACT_AREBUILD, ACT_CLEARCACHE, ACT_CLEARDUR, ACT_SFDELALL, ACT_RESETALL, ACT_GRID, ACT_NDACT, ACT_SCROBUP)   # rows that act in place on a settings page: no chevron
VALUE_INIT = {ACT_ASPAGE: 'Off', ACT_GSPAGE: 'Off', ACT_PCDIR: 'Apple Podcasts', ACT_CTHEME: 'Normal', ACT_VREC: 'Black', ACT_VTHEME: 'Graphite', ACT_BG: 'Black', ACT_ACCENT: 'Neutral', ACT_REGION: 'Automatic', ACT_CHGLIM: '100%', ACT_BHPAGE: 'Off', ACT_LOCKSTYLE: 'Large Cover', ACT_IDLE: 'Album Cover', ACT_LYRSIZE: 'Large', ACT_CFSTART: 'Playing Album', ACT_NEXTALBUM: 'Off', ACT_NDVALUE: '', ACT_LIGHT: '30s', ACT_LED: 'Off', ACT_KEYLOCK: 'Off', ACT_TAPWAKE: 'Off', ACT_SHUTDOWN: 'Off', ACT_LB: 'Not Set', ACT_LF: 'Not Set', ACT_SCROBPAGE: 'Off', ACT_PLAYMODE: 'Repeat All', ACT_MEMPLAY: 'Location', ACT_GAIN: 'Low', ACT_REPLAYGAIN: 'Off', ACT_DSD: 'D2P', ACT_USBVOL: 'Variable', ACT_MAXVOL: '100', ACT_BOOTVOL: 'Memory', ACT_BALANCE: '0', ACT_RGBROW: 'Reference', ACT_XFEED: 'Off', ACT_XFADE: 'Off', ACT_NPPOS: 'Off'}   # what the asset's value label says before the payload sets it
VALUE_ACTIONS += (ACT_LANG, ACT_SURFACE, ACT_BATSTYLE)
CHECK_ACTIONS += (ACT_LANGSET, ACT_BTCODECSET, ACT_SURFACESET, ACT_BATSTYLESET)
VALUE_INIT[ACT_SURFACE] = 'Matte'
VALUE_INIT[ACT_BATSTYLE] = 'Solid'
VALUE_INIT[ACT_LANG] = ''   # the language's own name: the payload sets it as the page opens
SWITCH_ACTIONS += (ACT_DTAUTO, ACT_DT24, ACT_COVNAME)   # Settings > General > Date & Time (patch/datetime.c, docs/modules/datetime.md)
VALUE_ACTIONS += (ACT_DTZONE, ACT_DTDATE, ACT_DTTIME, ACT_DTFIELD)
CHECK_ACTIONS += (ACT_DTZONESET, ACT_DTSET)
ACTION_ACTIONS += (ACT_DTAPPLY,)
ACTION_ACTIONS += (ACT_CRRUN,)
VALUE_INIT.update({ACT_DTZONE: 'GMT+8 Shanghai', ACT_DTDATE: '', ACT_DTTIME: '', ACT_DTFIELD: '2026'})   # (the payload writes the date and the time)
# The stock pages ACT_STOCK opens: (the name navigator_to takes = ui/<name>.bin, the value the row shows at the right: the payload reads the stock state, patch/m1plus.c VK_*, or None).
# Each is a plain navigator_to(name) with no context in stock (docs/modules/settings.md "Stock pages"): the Settings list's rows, the Wi-Fi hub's two; Back returns to our page.
# (The EQ row is ACT_PEQ: our Equalizer page, docs/modules/peq.md; stock's playset/equalizer_page is retired: its one caller opens the 10-Band editor, tools/pod.py EQ_ROW.)
STOCK_WIFI, STOCK_BLUETOOTH, STOCK_USB, STOCK_SYNCLINK = range(4)
# (navigator path, value shown, window name): the window name is the asset's root widget name, which m1_open_stock restacks an opened window of instead of stacking a second one; None: always a new window.
# Only a page whose init does nothing that a restack would not redo has one (docs/modules/settings.md "Stock pages"); the two pages of the direct rows (USB Mode, SyncLink) have one (below). Wi-Fi: its init scans (wifi_scan) on every open and the foreground handler only rebuilds the list from the old results.
# Bluetooth: its background handler stops discovery (btStopSearch) and the foreground handler does not restart it, only init does.
# Stock's Display list (systemset/display_page) and its four pages are not linked: Settings > Display is our own page (DISPLAY_PAGE); they stay under All System Settings.
# The direct rows (USB Mode on Playback Settings, SyncLink on Network Services) are plain navigator_to rows too (STOCKROWS_PINS in tools/pod_pins.py). The pages whose init binds no EVT_WINDOW_TO_FG / TO_BG handler (usbset, synclink:
# read off the inits' widget_on calls, only EVT_CLICK) name their window: the top-right Now Playing button leaves such a page in the stack, and a restack of it is a plain bring-to-front, so a second tap does not stack a second window.
STOCK_PAGES = (('systemset/wifi_page', 'wifi', None), ('systemset/bluetooth_page', 'bluetooth', None),
               ('systemset/usbset_page', None, 'usbset_page'), ('systemset/synclink_page', None, 'synclink_page'))
STOCK_VALUES = ('wifi', 'bluetooth', 'eq')   # the VK_* of patch/m1plus.c, in this order ('eq': the EQ row's value, ACT_PEQ)

# ACT_SHUFFLE arguments (mirror the enum in patch/shuffle.c)
SHUFFLE_SONGS = 0    # every song, stock Shuffle play mode, from a random song
SHUFFLE_ALBUMS = 1   # albums in random order, each album's tracks in order
SHUFFLE_FOLDERS = 2  # folders in random order, each folder's files in order


class Row:
    def __init__(self, label, action, arg=0, rid=None, sub=None, value=None):
        self.label, self.action, self.arg = label, action, arg
        self.rid = rid       # a cards page: the number in the row's widget names (pod_row<rid>) when it is not the row's place among the rows (the Preset page's Edited and Rename rows: the band rows keep their numbers)
        self.sub, self.value = sub, value   # the preset page's Edited row: its static grey line and grey value (a band row's are the payload's)


WIDE_VALUE_ACTIONS = (ACT_PEQ_TCURVE, ACT_PEQ_TPREAMP)   # value rows of the 10-Band editor: the grey value has PREAMP_W (tools/pod_settings.py) so that "Auto · −12.0 dB" and Классическая fit


def row_kind(row):
    """How a settings row is drawn: 'switch', 'value' (a grey value and the chevron), 'check', 'info' (a grey value, no chevron, no touch), 'action' (no accessory) or 'link' (the chevron);
    the editor's 'wvalue' (a wide grey value and the chevron) and 'plain' (a white label alone), the Equalizer page's 'preset' (a check), the Presets page's 'lib' (two lines and a chevron, 60 px) and 'delete' (a red label), the preset page's 'preamp' (a grey value, no touch) and 'band' (two lines, no touch)."""
    if row.action in SWITCH_ACTIONS: return 'switch'
    if row.action == ACT_PEQ_PRESET: return 'preset'
    if row.action == ACT_PEQ_PREAMP: return 'preamp'
    if row.action in (ACT_PEQ_BAND,): return 'band'
    if row.action == ACT_PEQ_LIB: return 'lib'
    if row.action in (ACT_PEQ_DELETE,): return 'delete'
    if row.action in (ACT_PEQ_TRESET, ACT_PEQ_RENAME, ACT_PEQ_TSAVE): return 'plain'
    if row.action in WIDE_VALUE_ACTIONS: return 'wvalue'
    if row.action in VALUE_ACTIONS or (row.action == ACT_STOCK and STOCK_PAGES[row.arg][1]): return 'value'
    if row.action in CHECK_ACTIONS: return 'check'
    if row.action in (ACT_INFO, ACT_SFDEL, ACT_SLEEPLEFT): return 'info'
    if row.action in ACTION_ACTIONS: return 'action'
    return 'link'


class Hdr:
    """A section header of a cards page (grey text above a card)."""
    def __init__(self, text): self.text = text


class Note:
    """A grey note under a card; lines > 1: a wrapping label that tall (the Equalizer page's hint). center: a small (13 px) note centred across the page, always a wrapping label `lines` high
    (the Wi-Fi Transfer page's footer)."""
    def __init__(self, text, lines=1, center=False): self.text, self.lines, self.center = text, lines, center


class Hero:
    """A page's header block, centred: a rounded tile holding a white glyph (mod_icons HERO_ICONS), the page title in 22 px under it and a grey wrapping description of `lines` lines (tools/pod_pages.py WIFITRANSFER_PAGE,
    tools/pod_ui.py cards_hero). title and text are translated keys."""
    def __init__(self, glyph, title, text, lines=2): self.glyph, self.title, self.text, self.lines = glyph, title, text, lines


class BigCard:
    """A one-line card of large centred text (a card piece 60 px high, the text written by the payload as the page opens: the label pod_big<n>_t; the Wi-Fi Transfer page's address)."""


class QrCard:
    """A QR code the payload paints (patch/netservice.c wt_qr_paint, tools/qr.py), in a view as high as `hero`, the Hero it takes the place of: it starts hidden, and showing it hides the Hero,
    so nothing under them moves (the Wi-Fi Transfer page's address as a code)."""
    start_hidden = True
    def __init__(self, hero): self.hero = hero


class QrPill:
    """A small flat pill centred under the page's last item (a glyph and a grey label, the payload sizes it to the label): the Wi-Fi Transfer page's Show QR Code / Hide QR Code."""
    def __init__(self, text): self.text = text


class Sliders:
    """The 10-Band editor's card of ten vertical sliders (a view the payload paints: patch/tenband.c; tools/pod_settings.py SLIDERS_H high)."""


class Graph:
    """The preset page's frequency-response card (a view the payload paints a bitmap into; tools/pod_settings.py GRAPH_H high)."""


class HistChart:
    """A Battery History chart card (patch/bhpage.c; tools/pod_settings.py HIST_LEVEL_H / HIST_ACT_H high): a view the payload paints a bitmap into, with labels over it (the axis, the hour ticks, the legend). kind 'level' (48 bars of battery level) or
    'activity' (24 stacked hourly bars and a legend under the card)."""
    def __init__(self, kind): self.kind = kind


class HistSummary:
    """The Battery History Since Last Charge card (patch/bhpage.c; tools/pod_settings.py HIST_SUMMARY_H high): a view the payload paints a bitmap into (the card, the stacked bar of Screen On / Playing, Screen Off / Standby, the row marks and hairlines), with labels
    over it: the caption (when the charger was removed), the total on battery, the percent left and three rows' names and durations."""


class Segment:
    """The band page's Peak / Low shelf / High shelf control (a view the payload paints: patch/peqband.c; tools/pod_settings.py SEG_H high)."""


class Brightness:
    """The Display page's brightness card: a card of one row's height holding a stock slider between a small and a large sun (stock's own handlers are bound to it: patch/display.c)."""


class VolCard:
    """One of the three Playback Settings loudness pages' cards (patch/playset.c, docs/modules/playset.md "Loudness pages"), a card of one row's height holding stock's own widgets by stock's names: part 'value'
    the label stock's refresh writes (label_vol, "VOL: 80"; label_balance, "L3"), part 'slider' the - and + buttons (btn_dec, btn_add) and the slider (vol_slider, slider_balance) that stock's own handlers are bound to.
    kind: 'maxvol', 'bootvol' or 'balance'."""
    def __init__(self, kind, part): self.kind, self.part = kind, part


class XfadeCard:
    """The Crossfade page's duration card (patch/xfadeset.c, docs/modules/crossfade.md): 96 px high and the 20 px gap under it (the item), the duration as text ("5 seconds", pod_xf_val) over "1 s", the slider (pod_xf_slider, 1 .. 12, the Display page's look) and "12 s",
    and a row of twelve small dots, one per second, under the track (the image pod_xf_dots)."""


class VolumeCard:
    """The Volume page's card (patch/volume.c, docs/modules/volume.md): three rows high, holding stock's widgets by stock's names (vol_label hidden, vol_slider, btn_dec, btn_add) and ours (pod_volnum, pod_volinfo); the payload
    runs stock's volume handlers on them."""


class CoverCard:
    """The Cover page's thumbnail card (patch/plcpage.c, docs/modules/plcover.md "Cover page"): a transparent sensitive view the payload paints (six thumbnails in two rows of three and the selection ring) with the six style names under them as labels."""


class HSliders:
    """The band page's card of three horizontal sliders, Frequency, Gain and Q (a view the payload paints; tools/pod_settings.py HSL_H high)."""


GRAPH = Graph()
SLIDERS = Sliders()
SEGMENT = Segment()
HSLIDERS = HSliders()
SLIDER_TEXTS = ('31', '63', '125', '250', '500', '1k', '2k', '4k', '8k', '16k')   # the sliders' frequency labels: numbers, shown as they are in every language (Hz is the graph's unit)
HIST_AXIS = ('100%', '50%', '0%')   # the Battery History level chart's axis: numbers and a unit, shown as they are in every language (tools/pod_ui.py cards_hist)
GRAPH_TEXTS = ('+12', '0', '\u221212', '100', '1k', '10k', 'Hz')   # the graph card's labels: numbers and a unit, shown as they are in every language (the payload sets the scale's ends: +18 / +24)
REGION = 'region'   # in the 10-Band editor's layout: a box (REGION_H high) between the graph card and the slider card holding the grey region line pod_region, empty in the asset (patch/tenband.c writes the dragged band's region)
GAP = 'gap'   # in a cards page's layout: the space between two cards that have no header or note between them


PAGE_ORDER = [   # every page, in the order of its number: this table alone decides the numbers (PAGES[0] is the entry page)
    'm1plus_menu',
    'm1plus_cover',
    'm1plus_artists',
    'm1plus_shuffle',
    'm1plus_settings',
    'm1plus_extras',
    'm1plus_albums',
    'm1plus_mainmenu',
    'm1plus_library',
    'm1plus_homeset',
    'm1plus_playlists',
    'm1plus_songs',
    'm1plus_dailymix',
    'm1plus_extrascfg',
    'm1plus_developer',
    'm1plus_ipod',
    'm1plus_podcasts',
    'm1plus_tape',
    'm1plus_npset',
    'm1plus_keyboard',
    'm1plus_keyboards',
    'm1plus_tapetheme',
    'm1plus_about',
    'm1plus_search',
    'm1plus_album',
    'm1plus_vinyl',
    'm1plus_folders',
    'm1plus_queue',
    'm1plus_vinylrec',
    'm1plus_vinyl_white',
    'm1plus_vinyltheme',
    'm1plus_onlineart',
    'm1plus_cache',
    'm1plus_covlist',
    'm1plus_files',
    'm1plus_update',
    'm1plus_relnotes',
    'm1plus_background',
    'm1plus_accent',
    'm1plus_appearance',
    'm1plus_pulldown',
    'm1plus_radio',
    'm1plus_radionp',
    'm1plus_radioinfo',
    'm1plus_songinfo',
    'm1plus_podcastregion',
    'm1plus_wifi',
    'm1plus_wifiinfo',
    'm1plus_wifipass',
    'm1plus_wifiother',
    'm1plus_wifisec',
    'm1plus_peq',
    'm1plus_peqpage',
    'm1plus_peqlib',
    'm1plus_tenband',
    'm1plus_tencurve',
    'm1plus_tenpreamp',
    'm1plus_autoeq',
    'm1plus_peqband',
    'm1plus_battery',
    'm1plus_chargelimit',
    'm1plus_batthist',
    'm1plus_idleview',
    'm1plus_lockscreen',
    'm1plus_lockwall',
    'm1plus_lockstyle',
    'm1plus_lockinfo',
    'm1plus_nextalbum',
    'm1plus_ndlogin',
    'm1plus_ndserver',
    'm1plus_ndroot',
    'm1plus_ndfolders',
    'm1plus_display',
    'm1plus_lighttime',
    'm1plus_ledlight',
    'm1plus_keyspower',
    'm1plus_keylock',
    'm1plus_shutdown',
    'm1plus_pcfind',
    'm1plus_listenbrainz',
    'm1plus_lastfm',
    'm1plus_scrobbling',
    'm1plus_playset',
    'm1plus_psmode',
    'm1plus_psmem',
    'm1plus_psgain',
    'm1plus_psrg',
    'm1plus_psfilter',
    'm1plus_psdsd',
    'm1plus_psusb',
    'm1plus_psmaxvol',
    'm1plus_psbootvol',
    'm1plus_psbal',
    'm1plus_lyrsize',
    'm1plus_idlelyrics',
    'm1plus_podcastsettings',
    'm1plus_podcastdirectory',
    'm1plus_rgbtheme',
    'm1plus_artistsplit',
    'm1plus_books',
    'm1plus_psxfeed',
    'm1plus_language',
    'm1plus_datetime',
    'm1plus_timezone',
    'm1plus_dtdate',
    'm1plus_dttime',
    'm1plus_dtyear',
    'm1plus_dtmonth',
    'm1plus_dtday',
    'm1plus_dthour',
    'm1plus_dtminute',
    'm1plus_sleeptimer',
    'm1plus_vu',
    'm1plus_general',
    'm1plus_netservice',
    'm1plus_wifitransfer',
    'm1plus_bluetooth',
    'm1plus_btcodec',
    'm1plus_btdevice',
    'm1plus_psvolume',
    'm1plus_psoutput',
    'm1plus_volume',
    'm1plus_libupdate',
    'm1plus_lupick',
    'm1plus_genresplit',
    'm1plus_cardrun',
    'm1plus_cardlog',
    'm1plus_cardsrc',
    'm1plus_psxfade',
    'm1plus_plcover',
    'm1plus_cfstart',
    'm1plus_tapwake',
    'm1plus_dispmode',
    'm1plus_npcentre',
    'm1plus_surface',
    'm1plus_batstyle',
]
_PAGE_NUMBER = {k: i for i, k in enumerate(PAGE_ORDER)}
assert len(_PAGE_NUMBER) == len(PAGE_ORDER), 'PAGE_ORDER lists a page key twice: ' + ', '.join(sorted({k for k in PAGE_ORDER if PAGE_ORDER.count(k) > 1}))


def page_index(key):
    """The page's number, its place in PAGE_ORDER (and so in PAGES and in the C POD_PAGES table)."""
    if key not in _PAGE_NUMBER: raise KeyError(f'page_index({key!r}): no such page key in PAGE_ORDER')
    return _PAGE_NUMBER[key]


_REGISTRY = {}   # page key -> Page, filled by Page() as the pages below are built


class Page:
    def __init__(self, key, name, title, rows=(), kind='rows', layout=None):
        if key in _REGISTRY: raise ValueError(f'two pages share the key {key!r}')
        _REGISTRY[key] = self
        self.key = key          # asset basename under ui/ (ui/<key>.bin) and window resource name
        self.name = name        # root widget name property
        self.title = title      # navbar title text
        self.layout = list(layout) if layout is not None else None   # a cards page: the Rows, Hdrs, Notes and GAPs in order (tools/pod_settings.py places them)
        if layout is not None: kind, rows = 'cards', [x for x in layout if isinstance(x, Row)]
        self.rows = list(rows)
        self.kind = kind        # 'rows', 'cards' (a Settings page: layout), 'cover' (Cover Flow's own layout), 'artists' (the A-Z list page the payload
                                # fills: Artists, Genres, Composers) or 'grid' (the Albums grid)

    def wrap_notes(self):
        """Bit n set: the page's nth Note (pod_note<n>_t, in layout order) has lines > 1, a plain label whose wrap open_page turns on (patch/m1plus.c)."""
        notes = [x for x in (self.layout or ()) if isinstance(x, (Note, Hero))]   # (a Hero's description is numbered as a note, and always wraps; so is a centred Note)
        assert len(notes) <= 32
        return sum(1 << n for n, x in enumerate(notes) if isinstance(x, Hero) or x.lines > 1 or x.center)


# The M1+ Music menu, the Classic iPod main menu adapted to the 320x480 touch screen (q2-pod
# docs/ipod.md geometry). Nineteen customisable items (the nine menu items, the nine Extras tiles and Settings), then Extras,
# which is always shown, always last and not customisable. The asset holds every row in the default order (an item's id is its row
# index); patch/menu.c hides the items the user hid (the Extras page lists them unless the user turned them off there) and orders the
# rest, as the saved list in /mnt/data/m1plus/home-menu says. Shuffle opens the Shuffle page, Artists the payload's
# Artists list, Settings the Settings page (cards: Wi-Fi, Bluetooth, the M1+ Music pages, Playback, System,
# Developer). Settings is hidden from the menu by default like Shuffle; it then shows on the Extras page (Tools), where it can never be turned off.
SHUFFLE_PAGE_INDEX = page_index('m1plus_shuffle')
SETTINGS_PAGE_INDEX = page_index('m1plus_settings')
EXTRAS_PAGE_INDEX = page_index('m1plus_extras')
MENUCFG_PAGE_INDEX = page_index('m1plus_mainmenu')
LIBRARY_PAGE_INDEX = page_index('m1plus_library')
NPSET_PAGE_INDEX = page_index('m1plus_npset')
DISPMODE_PAGE_INDEX = page_index('m1plus_dispmode')
KEYBOARDS_PAGE_INDEX = page_index('m1plus_keyboards')
HOMESET_PAGE_INDEX = page_index('m1plus_homeset')
EXTRASCFG_PAGE_INDEX = page_index('m1plus_extrascfg')
DEVELOPER_PAGE_INDEX = page_index('m1plus_developer')
THEME_PAGE_INDEX = page_index('m1plus_tapetheme')
ABOUT_PAGE_INDEX = page_index('m1plus_about')
RECORD_PAGE_INDEX = page_index('m1plus_vinylrec')
VINYL_WHITE_INDEX = page_index('m1plus_vinyl_white')
VTHEME_PAGE_INDEX = page_index('m1plus_vinyltheme')
BG_PAGE_INDEX = page_index('m1plus_background')
ACCENT_PAGE_INDEX = page_index('m1plus_accent')
APPEARANCE_PAGE_INDEX = page_index('m1plus_appearance')
GENERAL_PAGE_INDEX = page_index('m1plus_general')
NETSERVICE_PAGE_INDEX = page_index('m1plus_netservice')
LIBUPDATE_PAGE_INDEX = page_index('m1plus_libupdate')
CARDRUN_PAGE_INDEX = page_index('m1plus_cardrun')
WIFITRANSFER_PAGE_INDEX = page_index('m1plus_wifitransfer')
PULLDOWN_PAGE_INDEX = page_index('m1plus_pulldown')
REGION_PAGE_INDEX = page_index('m1plus_podcastregion')
PEQ_PAGE_INDEX = page_index('m1plus_peq')   # after the Wi-Fi pages
PEQP_PAGE_INDEX = page_index('m1plus_peqpage')
PEQLIB_PAGE_INDEX = page_index('m1plus_peqlib')
TENBAND_PAGE_INDEX = page_index('m1plus_tenband')   # the 10-Band editor, then its Curve and Preamp pages
TENCURVE_PAGE_INDEX = page_index('m1plus_tencurve')
TENPREAMP_PAGE_INDEX = page_index('m1plus_tenpreamp')
AUTOEQ_PAGE_INDEX = page_index('m1plus_autoeq')
PEQBAND_PAGE_INDEX = page_index('m1plus_peqband')   # the band page
BATTERY_PAGE_INDEX = page_index('m1plus_battery')   # Settings > Battery, then its Charge Limit picker
CHGLIMIT_PAGE_INDEX = page_index('m1plus_chargelimit')
BATTHIST_PAGE_INDEX = page_index('m1plus_batthist')   # Settings > Battery > Battery History
IDLE_PAGE_INDEX = page_index('m1plus_idleview')   # the Idle Display picker
LOCK_PAGE_INDEX = page_index('m1plus_lockscreen')   # the Lock Screen picker
LOCKWALL_PAGE_INDEX = page_index('m1plus_lockwall')   # the Lock Screen's Wallpaper picker
LOCKSTYLE_PAGE_INDEX = page_index('m1plus_lockstyle')   # the Lock Screen's Player Style picker
LOCKINFO_PAGE_INDEX = page_index('m1plus_lockinfo')   # the Lock Screen's Custom Wallpaper instructions
NEXTALBUM_PAGE_INDEX = page_index('m1plus_nextalbum')   # Settings > Playback > Continue Playing picker: the Navidrome pages follow
NDLOGIN_PAGE_INDEX = page_index('m1plus_ndlogin')   # the Navidrome Sign In page
NDSERVER_PAGE_INDEX = page_index('m1plus_ndserver')   # the Navidrome Server page
NDROOT_PAGE_INDEX = page_index('m1plus_ndroot')   # the Navidrome root
NDFOLDERS_PAGE_INDEX = page_index('m1plus_ndfolders')   # the Subsonic Folders browser
DISPLAY_PAGE_INDEX = page_index('m1plus_display')   # Settings > Display, then its Screen Timeout picker
LIGHTTIME_PAGE_INDEX = page_index('m1plus_lighttime')
LED_PAGE_INDEX = page_index('m1plus_ledlight')
KEYSPOWER_PAGE_INDEX = page_index('m1plus_keyspower')   # Settings > Buttons & Power, then its Button Lock, Tap to Wake and Auto-Shutdown pickers
KEYLOCK_PAGE_INDEX = page_index('m1plus_keylock')
TAPWAKE_PAGE_INDEX = page_index('m1plus_tapwake')
SHUTDOWN_PAGE_INDEX = page_index('m1plus_shutdown')
RGB_THEME_PAGE_INDEX = page_index('m1plus_rgbtheme')   # the Theme picker, opened by the LED Light page's Theme row
PCFIND_PAGE_INDEX = page_index('m1plus_pcfind')   # the Podcasts page's search inside one show
LB_PAGE_INDEX = page_index('m1plus_listenbrainz')   # Settings > Library > Scrobbling > ListenBrainz
LF_PAGE_INDEX = page_index('m1plus_lastfm')   # Settings > Library > Scrobbling > Last.fm
SCROBBLING_PAGE_INDEX = page_index('m1plus_scrobbling')   # Settings > Library > Scrobbling
ASPLIT_PAGE_INDEX = page_index('m1plus_artistsplit')   # Settings > Library > Split Artists
GSPLIT_PAGE_INDEX = page_index('m1plus_genresplit')   # Settings > Library > Split Genres (the last in PAGE_ORDER: no other page's number moved)
PLAYSET_PAGE_INDEX = page_index('m1plus_playset')   # Settings > Playback Settings (the hub), then its Play Mode, Resume and Continue Playing pickers and the two sub-pages below
PSVOLUME_PAGE_INDEX = page_index('m1plus_psvolume')   # Playback Settings > Volume & Sound (the last two in PAGE_ORDER: no other page's number moved), with the Gain, ReplayGain and Crossfeed pickers and the three loudness pages
VOLUME_PAGE_INDEX = page_index('m1plus_volume')   # the status bar's Volume page (patch/volume.c, docs/modules/volume.md; last in PAGE_ORDER: no other page's number moved)
PSOUTPUT_PAGE_INDEX = page_index('m1plus_psoutput')   # Playback Settings > Output, with the Digital Filter, DSD Output Mode and USB Volume pickers and stock's USB Mode page
PSMODE_PAGE_INDEX = page_index('m1plus_psmode')
PSMEM_PAGE_INDEX = page_index('m1plus_psmem')
PSGAIN_PAGE_INDEX = page_index('m1plus_psgain')
PSRG_PAGE_INDEX = page_index('m1plus_psrg')
PSFILTER_PAGE_INDEX = page_index('m1plus_psfilter')
PSDSD_PAGE_INDEX = page_index('m1plus_psdsd')
PSUSB_PAGE_INDEX = page_index('m1plus_psusb')
PSMAXVOL_PAGE_INDEX = page_index('m1plus_psmaxvol')   # ... and the three loudness pages (Max Volume, Default Volume, Channel Balance)
PSBOOTVOL_PAGE_INDEX = page_index('m1plus_psbootvol')
PSBAL_PAGE_INDEX = page_index('m1plus_psbal')
PSXFEED_PAGE_INDEX = page_index('m1plus_psxfeed')   # the Crossfeed picker (last in PAGE_ORDER: no other page's number moved)
PSXFADE_PAGE_INDEX = page_index('m1plus_psxfade')   # the Crossfade page (last in PAGE_ORDER: no other page's number moved)
PLCOVER_PAGE_INDEX = page_index('m1plus_plcover')   # a playlist's Cover page (patch/plcpage.c; last in PAGE_ORDER: no other page's number moved)
LYRSIZE_PAGE_INDEX = page_index('m1plus_lyrsize')   # the Lyrics Text Size picker
CFSTART_PAGE_INDEX = page_index('m1plus_cfstart')   # the Cover Flow Start At picker
NPPOS_PAGE_INDEX = page_index('m1plus_npcentre')   # the Center Info picker (last in PAGE_ORDER: no other page's number moved)
PCSET_PAGE_INDEX = page_index('m1plus_podcastsettings')   # Settings > Library > Podcasts
PCDIR_PAGE_INDEX = page_index('m1plus_podcastdirectory')   # Settings > Library > Podcasts > Podcast Directory picker
LANGUAGE_PAGE_INDEX = page_index('m1plus_language')   # Settings > General > Language picker
ITEMS = [   # item id = index; the default order, essentials first (iPod classic style)
    Row('Now Playing', ACT_PLAYER),
    Row('Cover Flow', ACT_COVER),
    Row('Albums', ACT_ALBUMS),
    Row('Artists', ACT_ARTISTS),
    Row('Songs', ACT_SONGS),
    Row('Playlists', ACT_PLAYLISTS),
    Row('Shuffle', ACT_PAGE, SHUFFLE_PAGE_INDEX),
    Row('Genres', ACT_ARTISTS, HOME_GENRE),
    Row('Folders', ACT_FOLDERS, HOME_FOLDER),
    # The stock Home tiles the menu does not repeat (Songs, Albums, Artists, Genres, Folders and Playlists are items above,
    # Play/System Settings are on Settings; the HiFi Store, id 0, exists on the grid only in Simplified Chinese and is left
    # out). They are items too, hidden by default: Settings > Main Menu can show any of them in the menu. The five song lists (Favorites, Recently Added,
    # Recently Played, Most Played, Hi-Res) open on our Songs page (ACT_LIST, docs/modules/songs.md "The other lists"), the rest their stock page.
    Row('Favorites', ACT_LIST, HOME_FAV),
    Row('Recently Added', ACT_LIST, HOME_RECENTADD),
    Row('Recently Played', ACT_LIST, HOME_RECENT),
    Row('Most Played', ACT_LIST, HOME_MOST),
    Row('Composers', ACT_ARTISTS, HOME_COMPOSER),
    Row('Hi-Res', ACT_LIST, HOME_HIRES),
    Row('Update Library', ACT_HOME, HOME_UPDATE),
    Row('Tidal', ACT_HOME, HOME_TIDAL),
    Row('CD Ripper', ACT_HOME, HOME_CDRIPPER),
    # The Settings page (was the always-shown Settings row): an item like the others, hidden from the menu by default (a Tool on Extras).
    Row('Settings', ACT_PAGE, SETTINGS_PAGE_INDEX),
    # The Pod, the virtual iPod Classic (docs/modules/ipod.md): an item like the rest, hidden from the menu by default (on Extras, in Play).
    Row('Pod', ACT_IPOD),
    # Podcasts (docs/modules/podcasts.md): the shows on the card and their episodes; an item like the rest, hidden from the menu by default (on Extras, in Play).
    Row('Podcasts', ACT_PODCASTS),
    # Search (docs/modules/search.md): the library search page; an item like the rest, hidden from the menu by default (on Extras, in Library).
    Row('Search', ACT_SEARCH),
    # Radio (docs/modules/radio.md): internet radio stations; an item like the rest, hidden from the menu by default (on Extras, in Library, after Podcasts).
    Row('Radio', ACT_RADIO),
    Row('Subsonic', ACT_SUBSONIC),
    # Audiobooks (docs/modules/audiobooks.md): the books in /mnt/mmc/Audiobooks and their parts; an item like the rest, hidden from the menu by default (on Extras, in Library, after Podcasts).
    Row('Audiobooks', ACT_BOOKS),
]
SETTINGS_ID = 18
assert ITEMS[SETTINGS_ID].label == 'Settings'
# The saved menu (/mnt/data/m1plus/home-menu, patch/menu.c) stores these ids, so they are frozen: a new item is
# appended here and to ITEMS; never insert, remove or reorder (that silently remaps a saved menu). Display order
# comes from DEFAULT_MENU and EXTRAS_GROUPS, not from the id.
ITEM_IDS = ('Now Playing', 'Cover Flow', 'Albums', 'Artists', 'Songs', 'Playlists', 'Shuffle', 'Genres', 'Folders',
            'Favorites', 'Recently Added', 'Recently Played', 'Most Played', 'Composers', 'Hi-Res', 'Update Library',
            'Tidal', 'CD Ripper', 'Settings', 'Pod', 'Podcasts', 'Search', 'Radio', 'Subsonic', 'Audiobooks')
assert tuple(r.label for r in ITEMS[:len(ITEM_IDS)]) == ITEM_IDS, 'menu item ids are frozen: append new items, never insert or reorder'
DEFAULT_MENU = [1, 2, 3, 4, 5]   # the items shown by default, in order (saved string "12345"): Cover Flow, Albums, Artists, Songs, Playlists, then Extras. A minimal menu: Now Playing is not
                                    # among them (the mini player bar of the Home instance opens it, docs/modules/minibar.md), nor are Shuffle and Settings; every other item is on the Extras page,
                                    # grouped (EXTRAS_GROUPS), and Settings > Main Menu can show any of them
assert all(0 <= i < len(ITEMS) for i in DEFAULT_MENU) and len(set(DEFAULT_MENU)) == len(DEFAULT_MENU)
ID_CHARS = '012345678abcdefghijklmnop'   # one saved-list character per menu item
assert len(ID_CHARS) == len(ITEMS)
OFF_CHAR = '-'           # the saved list's separator: the item characters after it are turned off (not listed on the Extras page); at most once
DEFAULT_OFF = []         # no item is turned off by default
MENU_FILE_MAX = 28       # 25 item characters, optional off separator, newline and NUL
MENU = Page('m1plus_menu', 'm1plus_menu_page', 'M1+ Music', rows=ITEMS + [
    Row('Extras', ACT_PAGE, EXTRAS_PAGE_INDEX),   # always shown, always last
])


def parse_menu_full(data):
    """(the visible items in menu order, the items turned off) from the saved list (patch/menu.c mn_load's model), or the
    defaults. A line of item characters (ID_CHARS), then optionally OFF_CHAR and more item characters (the items the
    Extras page leaves out), then an optional newline, shorter than the file cap. Invalid, giving the default
    ([DEFAULT_MENU], []): an unknown character, an id twice (in either part or across them), a second OFF_CHAR, or
    Settings (SETTINGS_ID) after it (it can never be turned off: it must stay reachable)."""
    if isinstance(data, str): data = data.encode('latin-1')
    default = (list(DEFAULT_MENU), list(DEFAULT_OFF))
    if data is None or not 0 < len(data) < MENU_FILE_MAX: return default
    body = (data[:-1] if data.endswith(b'\n') else data).decode('latin-1')
    shown, sep, off = body.partition(OFF_CHAR)
    if OFF_CHAR in off or any(c not in ID_CHARS for c in shown + off): return default
    ids, offs = [ID_CHARS.index(c) for c in shown], [ID_CHARS.index(c) for c in off]
    if len(set(ids + offs)) != len(ids) + len(offs) or SETTINGS_ID in offs: return default
    return ids, offs


def parse_menu(data):
    """The visible items in menu order of the saved list (parse_menu_full without the turned-off items)."""
    return parse_menu_full(data)[0]


def format_menu(ids, off=()):
    """The saved list for the shown items and the turned-off ones, newline included (patch/menu.c mn_save). No OFF_CHAR
    when nothing is off; the off items in the Extras order (EXTRAS_ORDER)."""
    off = [i for i in EXTRAS_ORDER if i in off]
    return ''.join(ID_CHARS[i] for i in ids) + (OFF_CHAR + ''.join(ID_CHARS[i] for i in off) if off else '') + '\n'


# Cover Flow's own page (patch/coverflow.c fills it at runtime: the slide_menu of covers, the
# progress/cancel pair of the first-run cache build, and the album's track list).
COVER = Page('m1plus_cover', 'm1plus_cover_page', 'Cover Flow', kind='cover')
# Artists: the stock Artists query as an A-Z list in the Songs page's manner; a tap opens Cover Flow on that artist's albums.
ARTISTS = Page('m1plus_artists', 'm1plus_artists_page', 'Artists', kind='artists')
# Albums: the grid of covers or the list (patch/albums.c draws both in one custom view); the navbar button switches the mode.
ALBUMS = Page('m1plus_albums', 'm1plus_albums_page', 'Albums', kind='grid')
# Playlists: the stock playlists as a grid, each a mosaic of its albums' covers (patch/playlists.c); the "..." button opens the shared view-sort card.
PLAYLISTS = Page('m1plus_playlists', 'm1plus_playlists_page', 'Playlists', kind='playlists')
# The "..." card's action rows (the shared view-sort card's slots 6..9, tools/pod_ui.py view_sort_card; patch/playlists.c): New Playlist, Import and Export
# run the stock code, Delete Playlists is the page's own select mode. Short labels of our own (the stock "Import playlist" in Spanish would not fit beside the glyph).
PLAYLIST_MENU = ('New Playlist', 'Import', 'Export', 'Delete Playlists')
# Songs: the library as one list (patch/songs.c): a large title, Play / Shuffle pills, sections with a pinned header and the A-Z rail (Title order), the navbar's
# "..." button, whose card is the shared view-sort card (tools/pod_ui.py view_sort_card: Search Songs, Select, Grid / List, the sort rows vs_item0..3; the order is the stock
# sort_flag 0..4, patch/songs.c writes the flag the way the stock dialog's row handler does).
SONGS = Page('m1plus_songs', 'm1plus_songs_page', 'Songs', kind='songs')
FOLDERS_SORT_KEYS = ('Name', 'Date Modified', 'Type', 'Type')   # the Folders page's Sort card (the shared view-sort card, patch/folders.c): rows 0..2; the fourth is hidden
SONGS_SORT_KEYS = ('Title', 'File Name', 'Format', 'Recently Added')   # the Sort card's rows (the shared view-sort card, patch/viewsort.c): sort_flag 0, 1, 2 and 3 / 4 (Recently Added reads Newest First / Oldest First)
SHUFFLE_PAGE = Page('m1plus_shuffle', 'm1plus_shuffle_page', 'Shuffle', rows=[
    Row('Shuffle Songs', ACT_SHUFFLE, SHUFFLE_SONGS),
    Row('Shuffle Albums', ACT_SHUFFLE, SHUFFLE_ALBUMS),
    Row('Shuffle Folders', ACT_SHUFFLE, SHUFFLE_FOLDERS),
])

# Settings (iOS style grouped cards, tools/pod_settings.py places them; the design is tools/preview/preview_settings.py's): the stock Wi-Fi and Bluetooth pages, the M1+ Music pages
# (Home Screen, Library, Now Playing, Keyboards), Playback (EQ, the stock Play Settings list) and System (Display, Appearance, Keyboards, About, the stock
# System Settings list), then All System Settings (stock's whole system list, the fallback to every stock page) and Developer. Every "stock page" row is a plain navigator_to of the page stock's own list calls (STOCK_PAGES).
SETTINGS_PAGE = Page('m1plus_settings', 'm1plus_settings_page', 'Settings', layout=[
    Row('Wi-Fi', ACT_STOCK, STOCK_WIFI),
    Row('Bluetooth', ACT_STOCK, STOCK_BLUETOOTH),
    Row('Network Services', ACT_PAGE, NETSERVICE_PAGE_INDEX),
    GAP,
    Row('Home Screen', ACT_PAGE, HOMESET_PAGE_INDEX),
    Row('Library', ACT_PAGE, LIBRARY_PAGE_INDEX),
    Row('Now Playing', ACT_PAGE, NPSET_PAGE_INDEX),
    Hdr('Playback'),
    Row('EQ', ACT_PEQ, PEQ_PAGE_INDEX),
    Row('Playback Settings', ACT_PAGE, PLAYSET_PAGE_INDEX),
    GAP,
    Row('General', ACT_PAGE, GENERAL_PAGE_INDEX),
    Row('Display', ACT_PAGE, DISPLAY_PAGE_INDEX),
    Row('Appearance', ACT_PAGE, APPEARANCE_PAGE_INDEX),
    Row('Buttons & Power', ACT_PAGE, KEYSPOWER_PAGE_INDEX),
    Row('Battery', ACT_PAGE, BATTERY_PAGE_INDEX),
    GAP,
    Row('All System Settings', ACT_HOME, HOME_SYSSET),   # stock's whole system list: the fallback to every stock page
    Row('Developer', ACT_PAGE, DEVELOPER_PAGE_INDEX),
])

# Settings > General: two cards: About and Software Update (our own pages), then Date & Time, Keyboards and Language (links to their own pages). USB Mode sits on Playback Settings,
# SyncLink on Network Services; the other stock pages (Firmware Update, Regulatory, Format Storage, Reset) stay reachable through All System Settings on the Settings root.
GENERAL_PAGE = Page('m1plus_general', 'm1plus_general_page', 'General', layout=[
    Row('About', ACT_PAGE, ABOUT_PAGE_INDEX),
    Row('Software Update', ACT_UPDATE),
    GAP,
    Row('Date & Time', ACT_PAGE, page_index('m1plus_datetime')),
    Row('Keyboards', ACT_PAGE, KEYBOARDS_PAGE_INDEX),
    Row('Language', ACT_LANG, LANGUAGE_PAGE_INDEX),
])

# Settings > General > About (our own page: the stock About page's seven values in sections, read the way stock reads them; docs/modules/settings.md "About"). INFO_* say where patch/m1plus.c reads
# a row's value: the build tag, the stock firmware version literal, the model literal, the serial number, the Wi-Fi MAC, the IP address (while connected), the card's capacity and free space.
INFO_TAG, INFO_FW, INFO_MODEL, INFO_SN, INFO_MAC, INFO_IP, INFO_CAP, INFO_FREE = range(8)
ABOUT_PAGE = Page('m1plus_about', 'm1plus_about_page', 'About', layout=[
    Row('M1+ Music', ACT_INFO, INFO_TAG),
    Row('Firmware', ACT_INFO, INFO_FW),
    Hdr('Device'),
    Row('Model', ACT_INFO, INFO_MODEL),
    Row('Serial Number', ACT_INFO, INFO_SN),
    Row('Wi-Fi MAC', ACT_INFO, INFO_MAC),
    Row('IP Address', ACT_INFO, INFO_IP),
    Hdr('Storage'),
    Row('Capacity', ACT_INFO, INFO_CAP),
    Row('Available', ACT_INFO, INFO_FREE),
])

# Settings > Developer > Cache (patch/homecover.c, docs/modules/homecover.md "Cache page"): the Covers card holds the cache folder's counts (INFO_CC_*: homecover_stat reads each, an ellipsis until counted), the build's Status and Clear Cover Cache;
# the Track Durations card holds Measured Tracks (INFO_DUR: dur_stat, patch/durations.c) and Clear Track Durations.
INFO_CC_ALBUMS, INFO_CC_COVERS, INFO_CC_NOART, INFO_CC_MISSING, INFO_CC_OLD, INFO_CC_SIZE, INFO_CC_STATUS = range(8, 15)   # (acts.h also names INFO_CC = INFO_CC_ALBUMS: 8 + the index homecover_stat takes)
INFO_DUR = INFO_CC_STATUS + 79  # patch/m1plus.c INFO_DUR = INFO_SFOLD + 1 (asserted below the Settings Files kinds)
INFO_APHOTOS, INFO_ANONE = INFO_DUR + 1, INFO_DUR + 2   # patch/m1plus.c: the Artist Photos card's counts (homecover_stat 7, 8)
INFO_LBACCT = INFO_DUR + 3   # patch/m1plus.c: the ListenBrainz page's Account row (patch/scrobpage.c lb_account_text)
INFO_LFACCT = INFO_DUR + 4   # ... and the Last.fm page's
INFO_CRSTATUS = INFO_DUR + 7   # patch/m1plus.c: the Card Script page's Status row (patch/cardrun.c cardrun_status_text)
INFO_LUSONGS, INFO_LUWHEN = INFO_DUR + 5, INFO_DUR + 6   # patch/m1plus.c: the Update Library page's Songs and Last Updated rows (patch/libupdate.c lu_songs_text, lu_when_text)
CACHE_PAGE_INDEX = page_index('m1plus_cache')
CACHE_PAGE = Page('m1plus_cache', 'm1plus_cache_page', 'Cache', layout=[
    Hdr('Covers'),
    Row('Albums', ACT_INFO, INFO_CC_ALBUMS),
    Row('Covers', ACT_INFO, INFO_CC_COVERS),
    Row('No art', ACT_CCLIST, INFO_CC_NOART),
    Row('Missing', ACT_CCLIST, INFO_CC_MISSING),
    Row('Old files', ACT_INFO, INFO_CC_OLD),
    Row('Size', ACT_INFO, INFO_CC_SIZE),
    GAP,
    Row('Status', ACT_INFO, INFO_CC_STATUS),
    GAP,
    Row('Clear Cover Cache', ACT_CLEARCACHE),
    Hdr('Artist Photos'),
    Row('Photos', ACT_INFO, INFO_APHOTOS),
    Row('None', ACT_INFO, INFO_ANONE),
    Hdr('Track Durations'),
    Row('Measured Tracks', ACT_INFO, INFO_DUR),
    Row('Clear Track Durations', ACT_CLEARDUR),
])

# The plain list behind the Cache page's No art / Missing rows (patch/covlist.c, docs/modules/homecover.md "Cache page"): the Albums page's asset without its toggle and Cover Flow button, the title set by the payload.
COVLIST = Page('m1plus_covlist', 'm1plus_covlist_page', 'Missing Covers', kind='covlist')

# Settings > Developer > Tools > Settings Files (patch/setfiles.c, docs/modules/settings.md "Settings Files"): the payload's own files as read when the page opens. The labels are the file names (identifiers, not translated).
# Only the setting files (ACT_SFDEL) are tappable, while present: a tap deletes the file after a confirm. The guard files and the folder stay ACT_INFO (never deleted).
SETTING_FILES = ('albums-view', 'albums-cols', 'albums-sort', 'artists-sort', 'genres-sort', 'composers-sort', 'songs-sort-rev', 'folders-sort', 'playlists-sort', 'playlists-meta', 'playlists-view', 'recently-added-view', 'coverflow-landscape', 'coverflow-volume-keys', 'cassette-theme', 'vinyl-record', 'vinyl-base', 'nowplaying-idle', 'nowplaying-lyrics-size', 'coverflow-start', 'coverflow-slider', 'nowplaying-position', 'nowplaying-shrink', 'nowplaying-awake', 'pod-appearance',
                 'appearance-accent', 'appearance-background', 'lockscreen-layout', 'appearance-index-rail', 'appearance-headers', 'home-recent-albums', 'home-daily-mix', 'home-menu', 'pulldown-tiles', 'keyboard-pinyin', 'keyboard-french', 'keyboard-english', 'keyboard-last', 'podcast-online-search', 'podcast-region',
                 'battery-percentage', 'battery-charge-limit', 'battery-history', 'playback-shuffle', 'playback-eq', 'playback-next-album', 'scrobbling', 'scrobble-auto', 'search-history', 'radio-view', 'radio-recent', 'covers-rebuild', 'artists-rebuild', 'wifi-networks', 'podcast-directory', 'led-dynamic', 'playback-mono', 'playback-crossfeed', 'library-artist-split', 'buttons-swap', 'volume-tap', 'listening-history', 'library-genre-split', 'pulldown-labels', 'playback-crossfade', 'playback-crossfade-auto', 'double-tap-wake', 'buttons-seek', 'bluetooth-sync-volume', 'nowplaying-tip', 'appearance-surface', 'battery-style')
GUARD_FILES = ('m1plus-start', 'm1plus-run', 'm1plus-bad', 'm1plus-off')
# The files older builds left behind (patch/setfiles.c sf_retired, the same order; each with its .tmp sibling). Unsupported Files counts and lists them and
# Delete Unsupported Files removes them. A renamed setting's old name goes here, never a guard file or a setting above (tests: unsupported_tests).
RETIRED_FILES = ('/mnt/data/m1plus-albums', '/mnt/data/m1plus-playlists', '/mnt/data/m1plus-cfsort', '/mnt/data/m1plus-landscape', '/mnt/data/m1plus-tapetheme',
                 '/mnt/data/m1plus-vinylrec', '/mnt/data/m1plus-vinyltheme', '/mnt/data/m1plus-menu', '/mnt/data/m1plus-recent', '/mnt/data/m1plus-search-recent',
                 '/mnt/data/m1plus-shelf', '/mnt/data/m1plus-daily', '/mnt/data/m1plus-covers-rebuild', '/mnt/data/m1plus-kbzh', '/mnt/data/m1plus-pcsearch',
                 '/mnt/data/m1plus-battpct', '/mnt/data/m1plus-pod-theme', '/mnt/data/m1plus-mix', '/mnt/data/m1plus-mix.art', '/mnt/data/m1plus/recently-played')
FOLDER_LABEL = 'm1plus/'
INFO_SF = INFO_CC_STATUS + 1   # patch/m1plus.c INFO_SF = INFO_CC + 7; row k reads setfiles_stat(k): 4 guard files, the folder, the settings
INFO_SFOLD = INFO_SF + 77     # patch/m1plus.c: the Unsupported Files count (setfiles_old_count), above the setting rows
assert len(GUARD_FILES) + 1 + len(SETTING_FILES) <= INFO_SFOLD - INFO_SF, 'the Settings Files rows reach INFO_SFOLD: raise it here'
assert INFO_DUR == INFO_SFOLD + 1, 'INFO_DUR must follow INFO_SFOLD'
FILES_PAGE_INDEX = page_index('m1plus_files')
FILES_PAGE = Page('m1plus_files', 'm1plus_files_page', 'Settings Files', layout=(
    [Row(f, ACT_INFO, INFO_SF + k) for k, f in enumerate(GUARD_FILES)] + [GAP, Row(FOLDER_LABEL, ACT_INFO, INFO_SF + 4)]
    + [Row(f, ACT_SFDEL, INFO_SF + 5 + k) for k, f in enumerate(SETTING_FILES)]
    + [GAP, Row('Unsupported Files', ACT_SFOLD, INFO_SFOLD), Row('Delete Unsupported Files', ACT_SFDELALL)]))

# Settings > Developer: Startup (the Boot to M1+ Music switch, patch/home.c, and the way out to the stock grid) and the developer's tools. Screenshot: a confirm dialog, then a 5 s
# countdown (cancellable), then the screen is written to the card (patch/shot.c). Reset All Settings (under Reset): a confirm, then every settings file is deleted (restart to apply).
# Tools holds Screenshot, Cache and Settings Files (All System Settings, stock's whole system list, is on the Settings root). General > Software Update is ours; stock's Firmware Update page stays under All System Settings.
DEVELOPER_PAGE = Page('m1plus_developer', 'm1plus_developer_page', 'Developer', layout=[
    Hdr('Startup'),
    Row('Boot to M1+ Music', ACT_STARTUP),
    Row('Open Shanling Home', ACT_GRID),
    Note('Off: the device starts on Shanling Home'),
    Hdr('Tools'),
    Row('Screenshot', ACT_SHOT),
    Row('Cache', ACT_PAGE, CACHE_PAGE_INDEX),
    Row('Settings Files', ACT_PAGE, FILES_PAGE_INDEX),
    Row('Card Script', ACT_PAGE, CARDRUN_PAGE_INDEX),
    Hdr('Reset'),
    Row('Reset All Settings', ACT_RESETALL),
])

# Settings > Home Screen: the Recent Albums and Daily Mix switches (the shelf and the card of the Home menu), . Then the two pages that arrange the menu (patch/menu.c), and last
# Regenerate Daily Mix in a card of its own, which (with its note, pod_note3)
# is hidden while Daily Mix is off (patch/m1plus.c regen_show: the row and the note).
HOMESET_PAGE = Page('m1plus_homeset', 'm1plus_homeset_page', 'Home Screen', layout=[
    Row('Recent Albums', ACT_SHELF),
    Row('Daily Mix', ACT_DAILY),
    Note('Shown on Home below the menu'),
    Row('Main Menu', ACT_PAGE, MENUCFG_PAGE_INDEX),
    Note('Show, hide and reorder the menu'),
    Row('Extras', ACT_PAGE, EXTRASCFG_PAGE_INDEX),
    Note('Items the menu does not show'),
    Row('Regenerate Daily Mix', ACT_REGEN),
    Note('A new mix the next time Home opens'),
])

# Main Menu: the customise page (patch/menu.c builds its behaviour at run time): one row per item with a
# show / hide switch (the row's own tap too) and, on the shown ones, an up arrow that moves it one place up.
MENUCFG_PAGE = Page('m1plus_mainmenu', 'm1plus_mainmenu_page', 'Main Menu', kind='menucfg')

# Pull-down (patch/pulldown.c, docs/modules/pulldown.md): the eight tiles of the stock pull-down (ui/dialog/dropdown_dialog.bin, view_switchs) in the stock slot order, which is the
# id of a tile ('0'..'7'), then the three tiles of ours: Sleep ('8', the Sleep Timer), Settings ('9') and Equalizer ('a') Power Off ('b', with a confirmation) the two switches AirPlay ('c') and DLNA ('d') Wi-Fi Transfer ('e') and Screenshot ('f', both actions). The pull-down shows at most eight
# (PULLDOWN_SLOTS); ours are hidden by default. The page is the Main Menu page's twin (a row per tile with a switch and, on the shown rows but the first, an up arrow). The row labels are
# short texts of ours, not the tiles' stock captions: those ("Playback Setting", "Output Options"; far longer in Russian or Italian) do not fit the row's label beside the arrow.
PULLDOWN_TILES = ('Wi-Fi', 'Bluetooth', 'Button Lock', 'Gain', 'USB Mode', 'Output', 'Playback', 'System', 'Sleep Timer', 'Settings', 'Equalizer', 'Power Off', 'AirPlay', 'DLNA', 'Transfer', 'Screenshot')
PULLDOWN_STOCK = 8       # the first eight ids are the stock tiles: the default file shows them in this order
PULLDOWN_SLOTS = 8       # the pull-down has room for eight tiles: a file that shows more is invalid
PULLDOWN_CHARS = '0123456789abcdef'
PULLDOWN_FILE_MAX = 20   # patch/pulldown.c reads at most this many bytes (16 ids, the '-' and a newline are 18); longer is invalid
PULLDOWN_PAGE = Page('m1plus_pulldown', 'm1plus_pulldown_page', 'Control Center', kind='pdcfg')


def parse_pulldown(data):
    """The shown tile ids in order from the saved file (patch/pulldown.c pd_load's model), or the default (the eight stock tiles in stock order).
    `<shown ids>[-<hidden ids>]` and an optional newline, 1 .. PULLDOWN_FILE_MAX - 1 bytes; every other tile is hidden (the part after
    the '-' only says in what order the editor lists them). Invalid, giving the default: an unknown character, an id twice (in either
    part or across them), a second '-', more than PULLDOWN_SLOTS shown. A bare newline or '-' hides every tile."""
    if isinstance(data, str): data = data.encode('latin-1')
    default = list(range(PULLDOWN_STOCK))
    if data is None or not 0 < len(data) < PULLDOWN_FILE_MAX: return default
    body = (data[:-1] if data.endswith(b'\n') else data).decode('latin-1')
    shown, sep, hidden = body.partition('-')
    if '-' in hidden or any(c not in PULLDOWN_CHARS for c in shown + hidden): return default
    ids = [PULLDOWN_CHARS.index(c) for c in shown + hidden]
    if len(set(ids)) != len(ids) or len(shown) > PULLDOWN_SLOTS: return default
    return ids[:len(shown)]


def format_pulldown(shown):
    """The saved file for the shown tiles (patch/pulldown.c pd_save): the ids, then '-' and the hidden ones in id order, if any, and a newline."""
    hidden = [i for i in range(len(PULLDOWN_TILES)) if i not in shown]
    return ''.join(PULLDOWN_CHARS[i] for i in shown) + ('-' + ''.join(PULLDOWN_CHARS[i] for i in hidden) if hidden else '') + '\n'

# Extras (iPod style): every item the menu does not show and the user did not turn off (the asset has a row for each item, in id
# order, same index as the menu's; patch/menu.c hides the ones the menu shows or that are off and stacks the rest in EXTRAS_ORDER,
# the same for every language). The items are in five titled groups, in a deliberate order (not alphabetical; the title is the
# group's section header, a non-interactive caption, shown while the group has a row on the page): what plays, the library's
# views, the song collections, the streaming services, the tools. Settings is in none: it is the Extras page's navbar button.
EXTRAS_GROUPS = (
    ('Play', ('Now Playing', 'Shuffle', 'Pod')),
    ('Library', ('Albums', 'Artists', 'Songs', 'Playlists', 'Cover Flow', 'Genres', 'Composers', 'Folders', 'Podcasts', 'Audiobooks', 'Radio', 'Search')),
    ('Collections', ('Favorites', 'Recently Played', 'Recently Added', 'Most Played', 'Hi-Res')),
    ('Streaming', ('Subsonic', 'Tidal')),
    ('Tools', ('Update Library', 'CD Ripper')),
)
_LABELS = [r.label for r in ITEMS]
# Settings is in no group and is never listed: the Extras page's navbar has a Settings button instead (the asset keeps its row for the
# index, hidden by the payload), and Settings > Extras has no row for it. Its id ends EXTRAS_ORDER, and its group is the sentinel len(EXTRAS_GROUPS).
EXTRAS_ORDER = [_LABELS.index(label) for _, group in EXTRAS_GROUPS for label in group] + [SETTINGS_ID]   # item ids, the flattened groups, then Settings
EXTRAS_GROUP_OF = [next((g for g, (_, labels) in enumerate(EXTRAS_GROUPS) if label in labels), len(EXTRAS_GROUPS)) for label in _LABELS]   # item id -> its group (Settings: none)
EXTRAS_TITLES = [title for title, _ in EXTRAS_GROUPS]
assert sorted(EXTRAS_ORDER) == list(range(len(ITEMS))) and len(set(EXTRAS_TITLES)) == len(EXTRAS_GROUPS)
HDR_H = CAPTION_H  # the group caption's strip (pod_roles): shorter than a row (patch/menu.c puts it above the group's first row)


def extras_display(ids, off=(), cfg=False):
    """The Extras page's children as patch/menu.c stacks them for the saved list (shown item ids `ids`, turned-off ids `off`):
    [('hdr', group)] and [('row', item id)] in display order, then the hidden ones last (the hidden headers in group order, then the hidden rows in
    EXTRAS_ORDER). A row is shown when the menu does not show the item and (Extras) the list did not turn it off, or (cfg: Settings > Extras, which
    has no row for Settings) whatever the list says about it off; Settings is never listed (on Extras its row is hidden: the navbar has its button); a header is shown only while its group has a shown row, right above it.
    Returns (shown, hidden)."""
    listed = (lambda i: i != SETTINGS_ID and i not in ids) if cfg else (lambda i: i != SETTINGS_ID and i not in ids and i not in off)
    shown, hidden = [], []
    for g in range(len(EXTRAS_GROUPS)):
        rows = [i for i in EXTRAS_ORDER if EXTRAS_GROUP_OF[i] == g and listed(i)]
        if rows: shown += [('hdr', g)] + [('row', i) for i in rows]
        else: hidden.append(('hdr', g))
    hidden += [('row', i) for i in EXTRAS_ORDER if not listed(i) and not (cfg and i == SETTINGS_ID)]
    return shown, hidden


def extras_layout(shown, row_h):
    """([(kind, key, y)], the list's height): the y of each shown child of extras_display, a header HDR_H high and a row row_h high, from 0."""
    out, y = [], 0
    for kind, key in shown:
        out.append((kind, key, y))
        y += HDR_H if kind == 'hdr' else row_h
    return out, y


EXTRAS_PAGE = Page('m1plus_extras', 'm1plus_extras_page', 'Extras', rows=[Row(r.label, r.action, r.arg) for r in ITEMS])

# Settings > Extras: which of the items the menu does not show the Extras page lists (patch/menu.c builds its behaviour at run time).
# A switch row (the whole row toggles) per item but Settings, in id order like the Extras page's asset; the payload shows only the
# items the menu does not show, stacked in EXTRAS_ORDER. Off = left out of Extras (the saved list's part after OFF_CHAR); showing
# an item in the menu (Main Menu) turns it on again, so an item hidden from the menu later is back on Extras.
EXTRASCFG_PAGE = Page('m1plus_extrascfg', 'm1plus_extrascfg_page', 'Extras', kind='extrascfg')

# Settings > Library: one card of Update Library (our page, as the Update Library item), Rebuild Covers (the stock confirm dialog, then Home's cover build extracts every
# cover again), then the List Navigation card (Index Rail and Section Headers, the A-Z lists of patch/azlist.c), Cover Flow's Landscape switch (the album order is the Albums "..." card's),
# and the last card of two rows: Podcasts (opens the Podcasts page) and Scrobbling (On or Off), which opens the Scrobbling page.
LIBRARY_PAGE = Page('m1plus_library', 'm1plus_library_page', 'Library', layout=[
    Row('Update Library', ACT_PAGE, LIBUPDATE_PAGE_INDEX),
    Row('Rebuild Covers', ACT_REBUILD),
    Row('Rebuild Artist Photos', ACT_AREBUILD),
    Hdr('Tags'),   # one card for both splits
    Row('Split Artists', ACT_ASPAGE, ASPLIT_PAGE_INDEX),   # On or Off; opens the Split Artists page
    Row('Split Genres', ACT_GSPAGE, GSPLIT_PAGE_INDEX),   # On or Off; opens the Split Genres page
    Hdr('List Navigation'),
    Row('Index Rail', ACT_AZRAIL),
    Row('Section Headers', ACT_AZHEAD),
    Note('Songs, Artists, Albums and Radio lists'),
    Hdr('Folders'),
    Row('Folder Album Cover', ACT_FOLDERCOVER),
    Hdr('Cover Flow'),
    Row('Landscape', ACT_LANDSCAPE),
    Row('Start At', ACT_CFSTART, CFSTART_PAGE_INDEX),
    Row('Slider', ACT_CFBAR),
    Row('Volume Buttons', ACT_VOLKEYS),
    Note('In Cover Flow, the volume buttons move between albums.', lines=2),
    Row('Listening Stats', ACT_LISTENS),
    Note('Keeps the songs you play on the card, for listening stats', lines=2),
    Row('Podcasts', ACT_PAGE, PCSET_PAGE_INDEX),   # the last card (after a note): a plain page link (ACT_PAGE), no value
    Row('Scrobbling', ACT_SCROBPAGE, SCROBBLING_PAGE_INDEX),   # On or Off; opens the Scrobbling page
])
# The album page (patch/albumpage.c, docs/modules/album-page.md): an album's tracks under the glass controls; opened by cc_open_album, never from a menu row.
ALBUM_PAGE = Page('m1plus_album', 'm1plus_album_page', 'Album', kind='album')

# The Daily Mix page (patch/dailymix.c dp_*): opened by a tap on the Home card; it has no navbar and no rows of its own (the payload paints the songs).
DAILYMIX = Page('m1plus_dailymix', 'm1plus_dailymix_page', 'Daily Mix', kind='dailymix')

# The Pod page (patch/ipod.c): a fullscreen window, no navbar and no rows; the payload paints the Pod screen and takes the wheel's touches.
IPOD = Page('m1plus_ipod', 'm1plus_ipod_page', 'Pod', kind='ipod')

# The Podcasts page (patch/podcasts.c): the Albums page's structure (a navbar over a stock list holding one view the payload paints); two levels, the shows and a show's episodes.
PODCASTS = Page('m1plus_podcasts', 'm1plus_podcasts_page', 'Podcasts', kind='podcasts')

# The Radio pages (patch/radiopage.c, patch/radionp.c, docs/modules/radio.md): the stations page (a navbar over a stock list holding one view the payload paints; levels, a bottom sheet) and Radio's Now Playing.
# The Audiobooks page (patch/bkpage.c): the Podcasts page's structure (a navbar over a stock list holding one view the payload paints); two levels, the books and a book's parts.
BOOKS = Page('m1plus_books', 'm1plus_books_page', 'Audiobooks', kind='books')
RADIO = Page('m1plus_radio', 'm1plus_radio_page', 'Radio', kind='radio')
RADIONP = Page('m1plus_radionp', 'm1plus_radionp_page', 'Radio', kind='radionp')
RADIOINFO = Page('m1plus_radioinfo', 'm1plus_radioinfo_page', 'Station Info', kind='radioinfo')   # patch/radioinfo.c: Radio Now Playing's Station Info

# Get Info (patch/songinfo.c, docs/modules/songinfo.md): a track's details, opened from the track rows' "..." sheet.
SONGINFO = Page('m1plus_songinfo', 'm1plus_songinfo_page', 'Get Info', kind='songinfo')

# The Tape page (patch/tape.c): a fullscreen window drawn landscape; the payload paints the cassette and takes the touches (opened from Now Playing's More dialog, not from a menu row).
TAPE = Page('m1plus_tape', 'm1plus_tape_page', 'Cassette Mode', kind='tape')

# The idle lyrics page (patch/idlelyrics.c, docs/modules/idlelyrics.md): a normal window over Now Playing, a header and the lyrics; opened by the Idle Display, not from a menu row.
IDLELYRICS_PAGE = Page('m1plus_idlelyrics', 'm1plus_idlelyrics_page', 'Lyrics', kind='idlelyrics')

# The Vinyl page (patch/vinyl.c): a fullscreen turntable Now Playing page (portrait); the payload paints the record and takes the touches, the text is the page's labels
# (opened from Now Playing's More dialog, not from a menu row).
VINYL = Page('m1plus_vinyl', 'm1plus_vinyl_page', 'Vinyl Mode', kind='vinyl')
VINYL.theme = 'graphite'
# The same page under the White plinth theme (tools/vinyl_art.py THEMES): the text labels' colours differ, so it has its own asset (patch/vinyl.c opens the saved one).
VINYL_WHITE = Page('m1plus_vinyl_white', 'm1plus_vinyl_white_page', 'Vinyl Mode', kind='vinyl')
VINYL_WHITE.theme = 'white'

# The VU Meter page (patch/vupage.c, docs/modules/vu.md): a fullscreen portrait Now Playing page of two needle meters; one view the payload paints and the text as the Vinyl page's labels (opened from the Display Mode page and Idle Display).
VU_PAGE = Page('m1plus_vu', 'm1plus_vu_page', 'VU Meter Mode', kind='vu')

# Find Cover & Lyrics (patch/onlineart.c): the stock navbar over a content view the payload paints the cover thumbnails on, with the status and lyrics labels and one pill (opened from Now Playing's
# More dialog, not from a menu row).
ONLINEART = Page('m1plus_onlineart', 'm1plus_onlineart_page', 'Cover & Lyrics', kind='onlineart')

# Software Update (patch/update.c, docs/modules/update.md): the stock navbar over one centred block the payload fills (a glyph, a title, an explanation, a progress bar and one pill); opened by the Settings > General > About row.
UPDATE = Page('m1plus_update', 'm1plus_update_page', 'Software Update', kind='update')

# Release Notes (patch/relnotes.c): the offered release's notes behind the Software Update page's second pill; the stock navbar over a scrolling text, opened from that page only.
RELNOTES = Page('m1plus_relnotes', 'm1plus_relnotes_page', 'Release Notes', kind='relnotes')

# Settings > Now Playing: the cassette's look. Theme shows its value (Normal, Chrome or Metal) at the right and opens a picker; the choice is saved and the Tape page reads it when it opens.
NPSET_PAGE = Page('m1plus_npset', 'm1plus_npset_page', 'Now Playing', layout=[
    Row('Display Mode', ACT_PAGE, DISPMODE_PAGE_INDEX),
    Row('Idle Display', ACT_IDLE, IDLE_PAGE_INDEX),
    Note('Shown after 10 seconds on Now Playing.'),
    GAP,
    Row('Lyrics Text Size', ACT_LYRSIZE, LYRSIZE_PAGE_INDEX),
    Row('Cover Shrink', ACT_NPSHRINK),
    Note('Shrinks the cover while paused.'),
    GAP,
    Row('Center Info', ACT_NPPOS, NPPOS_PAGE_INDEX),
    Note('Shown between the elapsed and remaining times.', lines=2),
])
DISPMODE_PAGE = Page('m1plus_dispmode', 'm1plus_dispmode_page', 'Display Mode', layout=[
    Row('Keep Screen On', ACT_NPAWAKE),
    Note('Keeps the screen on while playing in a display mode.', lines=2),
    Hdr('Cassette Mode'),
    Row('Theme', ACT_CTHEME, THEME_PAGE_INDEX),
    Hdr('Vinyl Mode'),
    Row('Record', ACT_VREC, RECORD_PAGE_INDEX),
    Row('Base', ACT_VTHEME, VTHEME_PAGE_INDEX),
])
# Settings > Now Playing > Idle Display: the picker (a check on the chosen row). Off is stock's Cover mode switch off (the byte 0xa0a1c5, [SYSSET] COVERMODE); the others turn it on and say where the
# timed view goes (patch/bigcover.c idle_set; the destination is /mnt/data/m1plus/nowplaying-idle: "0\n" Album Cover, "1\n" Cassette, "2\n" Vinyl, "3\n" Lyrics, "4\n" VU Meter).
IDLE_PAGE = Page('m1plus_idleview', 'm1plus_idleview_page', 'Idle Display', layout=[
    Row('Off', ACT_IDLESET, 0),
    Row('Album Cover', ACT_IDLESET, 1),
    Row('Cassette', ACT_IDLESET, 2),
    Row('Vinyl', ACT_IDLESET, 3),
    Row('Lyrics', ACT_IDLESET, 4),
    Row('VU Meter', ACT_IDLESET, 5),
    Note('Shown after 10 seconds on Now Playing.'),
])
# Settings > Now Playing > Lyrics Text Size: the picker (a check on the chosen row); the choice is /mnt/data/m1plus/nowplaying-lyrics-size ("0\n" Small 22 px, "1\n" Medium 26 px, "2\n" Large 30 px, the default).
LYRSIZE_PAGE = Page('m1plus_lyrsize', 'm1plus_lyrsize_page', 'Lyrics Text Size', layout=[
    Row('Small', ACT_LYRSIZESET, 0),
    Row('Medium', ACT_LYRSIZESET, 1),
    Row('Large', ACT_LYRSIZESET, 2),
])
CFSTART_PAGE = Page('m1plus_cfstart', 'm1plus_cfstart_page', 'Start At', layout=[
    Row('Playing Album', ACT_CFSTARTSET, 0),
    Row('Last Position', ACT_CFSTARTSET, 1),
    Row('First Album', ACT_CFSTARTSET, 2),
])
CFSTART_VALUES = ('Playing Album', 'Last Position', 'First Album')   # the value the Start At row shows, in the order of the picker's rows
LYRSIZE_VALUES = ('Small', 'Medium', 'Large')   # the value the Lyrics Text Size row shows, in the order of the picker's rows
# Settings > Now Playing > Center Info: the picker (a check on the chosen row); the choice is /mnt/data/m1plus/nowplaying-position ("1\n" Track Position, "2\n" Audio Quality, anything else or missing Off).
NPPOS_PAGE = Page('m1plus_npcentre', 'm1plus_npcentre_page', 'Center Info', layout=[
    Row('Off', ACT_NPPOSSET, 0),
    Row('Track Position', ACT_NPPOSSET, 1),
    Row('Audio Quality', ACT_NPPOSSET, 2),
    Note('For example 5/10, or FLAC 24/96.'),
])
NPPOS_VALUES = ('Off', 'Track Position', 'Audio Quality')   # the value the Center Info row shows, in the order of the picker's rows
IDLE_VALUES = ('Off', 'Album Cover', 'Cassette', 'Vinyl', 'Lyrics', 'VU Meter')   # the value the Idle Display row shows, in the order of the picker's rows
# Settings > Now Playing > Theme: the picker (a check on the chosen row).
THEME_PAGE = Page('m1plus_tapetheme', 'm1plus_tapetheme_page', 'Cassette Theme', layout=[
    Row('Normal', ACT_THEMESET, 0),
    Row('Chrome', ACT_THEMESET, 1),
    Row('Metal', ACT_THEMESET, 2),
    Row('Auto', ACT_THEMESET, 3),   # by the playing track's quality: lossy Normal, lossless Chrome, hi-res and DSD Metal (patch/tape.c tp_quality)
    Note('Applies the next time Cassette Mode opens.'),
])
# Settings > Now Playing > Record: the picker for Vinyl Mode's record colour (a check on the chosen row); the saved index is vinyl_art.RECORD_NAMES'.
RECORD_PAGE = Page('m1plus_vinylrec', 'm1plus_vinylrec_page', 'Record', layout=[
    Row('Black', ACT_RECSET, 0),
    Row('Cover', ACT_RECSET, 1),
    Note('Applies the next time Vinyl Mode opens.'),
])
# Settings > Now Playing > Base: the picker for Vinyl Mode's plinth theme (a check on the chosen row); the saved index is vinyl_art.THEME_NAMES'.
VTHEME_PAGE = Page('m1plus_vinyltheme', 'm1plus_vinyltheme_page', 'Base', layout=[
    Row('Graphite', ACT_VTHSET, 0),
    Row('Snow', ACT_VTHSET, 1),
    Note('Applies the next time Vinyl Mode opens.'),
])
VTHEME_VALUES = ('Graphite', 'Snow')   # the value the Base row shows, in the order of the saved index
RECORD_VALUES = ('Black', 'Cover')   # the value the Record row shows, in the order of the saved index (tools/vinyl_art.py RECORD_NAMES)
CTHEME_VALUES = ('Normal', 'Chrome', 'Metal', 'Auto')   # the value shown for the setting's four states, in the order of the saved index (tools/tape_art.py THEME_NAMES, then Auto: by the track)

# Settings > Appearance > Background (docs/modules/accent.md): the picker, a check on the chosen row. The choice applies at once (patch/palette.c pal_bg_set: cached images dropped, the screen
# repainted). The saved file also knows 2 Light and 3 Light Auto (patch/palette.c); they are not offered.
BG_PAGE = Page('m1plus_background', 'm1plus_background_page', 'Background', layout=[
    Row('Black', ACT_BGSET, 0),
    Row('Tinted', ACT_BGSET, 1),
])
# Settings > Library > Podcasts > Podcast Region (patch/pcregion.c, docs/modules/podcasts.md "Region"): the picker, Automatic first (its label is the inferred storefront too, set by the payload) then the storefronts by name, a check on the chosen row.
REGION_PAGE = Page('m1plus_podcastregion', 'm1plus_podcastregion_page', 'Podcast Region', layout=[Row('Automatic', ACT_REGIONSET, 0)] + [Row(n, ACT_REGIONSET, i + 1) for i, n in enumerate(pcregion.NAMES)])
BG_VALUES = ('Black', 'Tinted')   # the value the Background row shows for the saved background 0, 1

# Settings > Appearance > Accent (docs/modules/accent.md): the picker, one row per accent with its round swatch where a row's glyph goes (the image pod_sw<arg>, tools/mod_icons.py) and a check on the
# chosen one. The choice applies at once (patch/palette.c pal_accent_set). ACCENT_VALUES is tools/palette.py ACCENTS in the saved order, as the names the rows show.
ACCENT_VALUES = ('Neutral', 'Red', 'Orange', 'Green', 'Teal', 'Purple', 'Champagne', 'Pink')
ACCENT_PAGE = Page('m1plus_accent', 'm1plus_accent_page', 'Accent', layout=[Row(n, ACT_ACCENTSET, i) for i, n in enumerate(ACCENT_VALUES)])

# Settings > Appearance > Lock Screen (patch/lockscreen.c, docs/modules/lockscreen.md): it replaces stock's systemset/screensaver_page (the Display page's Lock Screen row opens this page, tools/pod.py LOCKROW).
# Four cards: Enable (stock's lock screen switch); Wallpaper (our picker) and Show Time (stock's clock switch; our own short label, as the page already says Lock Screen); Player Style (a value row, its picker); and
# the Custom Wallpaper instructions (LOCKINFO_PAGE).
LOCK_PAGE = Page('m1plus_lockscreen', 'm1plus_lockscreen_page', 'Lock Screen', layout=[
    Row('Enable', ACT_LOCKON),
    GAP,
    Row('Wallpaper', ACT_LOCKWP),
    Row('Show Time', ACT_LOCKTIME),
    GAP,
    Row('Player Style', ACT_LOCKSTYLE, LOCKSTYLE_PAGE_INDEX),
    GAP,
    Row('Custom Wallpaper', ACT_LOCKINFO),
])
# The Player Style picker: the two layouts, a check on the chosen row; the choice applies the next time the lock screen opens.
LOCKSTYLE_PAGE = Page('m1plus_lockstyle', 'm1plus_lockstyle_page', 'Player Style', layout=[
    Row('Large Cover', ACT_LOCKSET, 0),
    Row('Mini Player', ACT_LOCKSET, 1),
    Note('Applies the next time the lock screen opens.'),
])
# The Wallpaper picker (patch/lockscreen.c lkwp_*): stock's systemset/screensaver_page wallpaper grid as a page of its own (the Default picture and up to five from /mnt/mmc/lockscreenimage, a mark on the chosen one).
# Built in code by tools/pod_ui.py build_lockwall_page (kind 'lockwall'); the payload binds its widgets by name.
LOCKWALL_PAGE = Page('m1plus_lockwall', 'm1plus_lockwall_page', 'Wallpaper', kind='lockwall')
# The Custom Wallpaper instructions: a Release Notes page (the same asset, tools/pod_ui.py build_relnotes_page, and painter, patch/relnotes.c lockinfo_open): the heading "Add Your Own Pictures" and three paragraphs.
LOCKINFO_PAGE = Page('m1plus_lockinfo', 'm1plus_lockinfo_page', 'Custom Wallpaper', kind='relnotes')

# Settings > Appearance: one card with the Background value row (Black or Tinted) and the Accent value row (the accent's name), each opening its picker; then a card
# with the Control Center link row (the pull-down's tiles, PULLDOWN_PAGE) and the Control Labels switch (hide or show the tile captions).
SURFACE_PAGE = Page('m1plus_surface', 'm1plus_surface_page', 'Theme', layout=[Row('Matte', ACT_SURFACESET, 0), GAP, Row('Frosted', ACT_SURFACESET, 1)])

BATSTYLE_LABELS = ('Solid Battery', 'Three-dot Battery', 'Proportional Fill Battery')
BATSTYLE_VALUES = ('Solid', 'Three-dot', 'Proportional')
BATSTYLE_PAGE = Page('m1plus_batstyle', 'm1plus_batstyle_page', 'Battery style', layout=[
    Row(BATSTYLE_LABELS[0], ACT_BATSTYLESET, 0), GAP,
    Row(BATSTYLE_LABELS[1], ACT_BATSTYLESET, 1), GAP,
    Row(BATSTYLE_LABELS[2], ACT_BATSTYLESET, 2)])

APPEARANCE_PAGE = Page('m1plus_appearance', 'm1plus_appearance_page', 'Appearance', layout=[
    Row('Theme', ACT_SURFACE, page_index('m1plus_surface')),
    Row('Background', ACT_BG, BG_PAGE_INDEX),
    Row('Accent', ACT_ACCENT, ACCENT_PAGE_INDEX),
    GAP,
    Row('Control Center', ACT_PAGE, PULLDOWN_PAGE_INDEX),
    Row('Control Labels', ACT_PDLABELS),
    GAP, Row('Battery style', ACT_BATSTYLE, page_index('m1plus_batstyle')),
])

# Settings > Battery (patch/charging.c, docs/modules/charging.md): the Charge Limit value row and its note; the picker lists the limits, a check on the chosen one
# (100%, the default, is no limit). The labels are numbers, shown as they are (tools/pod_i18n.py BRANDS).
CHGLIMIT_VALUES = (80, 85, 90, 95, 100)   # patch/charging.h CHG_MIN .. CHG_OFF by CHG_STEP
BATTERY_PAGE = Page('m1plus_battery', 'm1plus_battery_page', 'Battery', layout=[
    Row('Battery Percentage', ACT_BATTPCT),
    Note('The exact charge beside the battery icon'),
    Row('Charge Limit', ACT_CHGLIM, CHGLIMIT_PAGE_INDEX),
    Note('Applies while the player is on'),
    Row('Battery History', ACT_BHPAGE, BATTHIST_PAGE_INDEX),   # On or Off; opens the Battery History page
])
# Settings > Battery > Battery History (patch/bhpage.c, docs/modules/batthist.md "History page"): the switch and its note, then the Since Last Charge card (only after a charger removal), and the two charts. The switch's note is two items (pod_note0 while the switch is off, pod_note1 while it is on); everything under them is hidden in the asset and shown by the payload for the state (off: none); the closing-up layouter drops hidden items. Names: pod_row0 the switch, pod_sec0..2, pod_note0..3, pod_hist0..2.
BATTHIST_PAGE = Page('m1plus_batthist', 'm1plus_batthist_page', 'Battery History', layout=[
    Row('Battery History', ACT_BATTHIST),
    Note('Keeps the last 24 hours of battery level and use. Turning it off deletes them.', lines=2),
    Note('Turning it off deletes the history.'),
    Hdr('Since Last Charge'),
    HistSummary(),
    Note('Estimated from the battery gauge.'),
    Hdr('Last 24 Hours'),
    HistChart('level'),
    Hdr('Activity'),
    HistChart('activity'),
    Note('Battery history appears after the first 15 minutes.', lines=2),
])
for _it in BATTHIST_PAGE.layout[2:]: _it.start_hidden = True   # from the on-state note on: hidden in the asset, shown by the payload while the switch is on
CHGLIMIT_PAGE = Page('m1plus_chargelimit', 'm1plus_chargelimit_page', 'Charge Limit', layout=[Row(f'{p}%', ACT_CHGLIMSET, p) for p in CHGLIMIT_VALUES] + [Note('Resumes a little below the limit')])

# Settings > Playback > Continue Playing (patch/nextalbum.c, docs/modules/nextalbum.md): Off or Next Albums, a check on the chosen one; Auto Mix is planned as a third (file value '2').
# Settings > Display (patch/display.c, docs/modules/display.md): our page in place of stock's systemset/display_page list and its four pages. A brightness card (a slider, stock's own handlers);
# Screen Timeout, stock's backlight time (a value row and its picker: stock's five choices in stock's order, the index is stock's), and Lock Screen (LOCK_PAGE) in a card; LED Light (a value row and its picker: stock's lamp mode,
# off, a stock colour, or the Dynamic lamp; Follow Screen is on the LED Light page, in a card of its own above Theme, so a hidden Theme row leaves no double gap). Every remaining setting keeps its
# stock state.
LIGHTTIME_VALUES = ('Never', '15s', '30s', '1min', '5min')   # stock's systemset/lighttime_page rows: its first is the key powerm_lighton, the others are these plain texts in every language
DISPLAY_PAGE = Page('m1plus_display', 'm1plus_display_page', 'Display', layout=[
    Brightness(),
    GAP,
    Row('Screen Timeout', ACT_LIGHT, LIGHTTIME_PAGE_INDEX),
    Row('Lock Screen', ACT_PAGE, LOCK_PAGE_INDEX),
    GAP,
    Row('Screen Rotation', ACT_ROTATE),
    Note('Turns the screen upside down'),
    GAP,
    Row('LED Light', ACT_LED, LED_PAGE_INDEX),
])
LED_VALUES = ('Off', 'Green', 'Blue', 'Dynamic')
LED_PAGE = Page('m1plus_ledlight', 'm1plus_ledlight_page', 'LED Light', layout=[Row(v, ACT_LEDSET, i) for i, v in enumerate(LED_VALUES)] + [GAP, Row('Follow Screen', ACT_LEDFOLLOW), Note('The light is off while the screen is off'), Row('Theme', ACT_RGBROW, RGB_THEME_PAGE_INDEX)])
# LED Light > Dynamic (patch/tracklamp.c, docs/modules/display.md "Sample Rate"): the theme, a check on the chosen one, in two cards, Ambient above Sample Rate (a row's argument is its theme, not its place). The Sample Rate card's four show the playing track's sample rate as a colour
# (steady, or moving in brightness; the note above the cards describes the chosen theme's colours); the Ambient card's two are colours of their own. The themes are numbered patch/tracklamp.h's TL_REFERENCE .. TL_OCEAN (Reference, the default, is 0).
RGB_THEMES = ('Reference', 'Gentle Breathe', 'Heartbeat', 'Lighthouse', 'Candle', 'Wave')
RGB_RATE_THEMES = 4
RGB_NOTES = ('Red to blue to green as the sample rate rises', 'Rose to lavender to lime as the sample rate rises', 'Warm amber, the same for every file', 'All colors in turn, the same for every file')   # the note above the cards (pod_note0): the chosen theme's palette, the payload sets it (patch/m1plus.c rgb_note); the page starts with the first
RGB_THEME_PAGE = Page('m1plus_rgbtheme', 'm1plus_rgbtheme_page', 'Theme', layout=
    [Note(RGB_NOTES[0], lines=2)] + [Hdr('Ambient')] + [Row(name, ACT_RGBTHEME, RGB_RATE_THEMES + i) for i, name in enumerate(RGB_THEMES[RGB_RATE_THEMES:])]
    + [Hdr('Sample Rate')] + [Row(name, ACT_RGBTHEME, i) for i, name in enumerate(RGB_THEMES[:RGB_RATE_THEMES])])
LIGHTTIME_PAGE = Page('m1plus_lighttime', 'm1plus_lighttime_page', 'Screen Timeout', layout=[Row(v, ACT_LIGHTSET, i) for i, v in enumerate(LIGHTTIME_VALUES)])
# Settings > Buttons & Power (patch/keyspower.c, docs/modules/keyspower.md): Button Lock (a value row and its picker, stock's switch and three choices merged: Off, or one of the three modes) with its note,
# Tap to Wake (stock's switch) in a card, and Auto-Standby (stock's switch) with Auto-Shutdown (a value row and its picker: stock's switch and four durations merged, with three longer ones, Off or the duration) in a card. Every state is stock's own.
KEYLOCK_VALUES = ('Off', 'Volume', 'Buttons', 'Both')   # the value row's text, by the picker's argument: 0 off, else stock's keylock_mode 1 volume keys, 2 the other keys, 3 both
TAPWAKE_VALUES = ('Off', 'Single', 'Double')            # the value row's text: 0 Off, 1 stock DOUBLEWAKE, 2 screen-off software double tap
TAPWAKE_NOTE = 'Double Tap works while the screen is off, not in standby.'
SHUTDOWN_VALUES = ('Off', '1min', '3min', '5min', '10min', '20min', '30min', '60min')   # stock's savepowermode 0 .. 7: 1 .. 4 are stock's durations and plain texts (the same in every language), 5 .. 7 are tools/savepower.py's, written the same way
KEYSPOWER_PAGE = Page('m1plus_keyspower', 'm1plus_keyspower_page', 'Buttons & Power', layout=[
    Row('Button Lock', ACT_KEYLOCK, KEYLOCK_PAGE_INDEX),
    Note('Only effective when the screen is off'),
    Row('Tap to Wake', ACT_TAPWAKE, TAPWAKE_PAGE_INDEX),
    GAP,
    Row('Swap Prev / Next', ACT_SWAPKEYS),
    Note('Next moves to the upper button'),
    GAP,
    Row('Hold to Seek', ACT_SEEKKEYS),
    Note('Hold prev/next to seek anywhere, including screen off', lines=2),
    GAP,
    Row('Tap for Volume', ACT_VOLTAP),
    Note('Tapping the top of the screen opens the Volume page', lines=2),
    GAP,
    Row('Auto-Standby', ACT_STANDBY),
    Row('Auto-Shutdown', ACT_SHUTDOWN, SHUTDOWN_PAGE_INDEX),
    Note('Only one of Auto-Standby and Auto-Shutdown is on at a time', lines=2),
    GAP,
    Row('Car Mode', ACT_CARMODE),
    Note('Resumes the last track at start. Auto-Standby, Auto-Shutdown and USB connections are ignored.', lines=3),
])
KEYLOCK_PAGE = Page('m1plus_keylock', 'm1plus_keylock_page', 'Button Lock', layout=[
    Row('Off', ACT_KEYLOCKSET, 0), Row('Lock Volume Only', ACT_KEYLOCKSET, 1), Row('Lock Buttons Only', ACT_KEYLOCKSET, 2), Row('Lock Volume & Buttons', ACT_KEYLOCKSET, 3),
    Note('Only effective when the screen is off'),
])
TAPWAKE_PAGE = Page('m1plus_tapwake', 'm1plus_tapwake_page', 'Tap to Wake', layout=[
    Row('Off', ACT_TAPWAKESET, 0), Row('Single Tap', ACT_TAPWAKESET, 1), Row('Double Tap', ACT_TAPWAKESET, 2),
    Note(TAPWAKE_NOTE, lines=2),
])
SHUTDOWN_PAGE = Page('m1plus_shutdown', 'm1plus_shutdown_page', 'Auto-Shutdown', layout=[Row(v, ACT_SHUTDOWNSET, i) for i, v in enumerate(SHUTDOWN_VALUES)])
# Settings > Playback Settings (patch/playset.c, docs/modules/playset.md): stock's All Playback Settings list as a hub and two sub-pages, every state stock's own. The hub has three groups: Queue holds Play Mode (a value row and its picker), Continue Playing (ours, patch/nextalbum.c),
# Folder Skip (stock's switch) and Resume (a value row and its picker); Transitions holds Gapless (stock's switch) and Crossfade (ours, a value row opening the Crossfade page); Audio links Volume & Sound and Output. Volume & Sound holds, under Volume, Gain, Max Volume,
# Default Volume (value rows opening the three loudness pages below) and ReplayGain, and under Stereo Channel Balance, Mono Audio and Crossfeed (ours, patch/stereoset.c); Output holds Digital Filter (a link row: its eight names do not
# fit a value) and DSD Output Mode (a value row and a picker), then under USB & Digital USB Mode (stock's page), USB Volume (a value row and a picker) and Digital Output (stock's switch).
PLAYMODE_VALUES = ('List Play', 'Repeat Track', 'Shuffle', 'Repeat All')   # the mode as shown (patch/shuffle.c pod_play_mode): stock's 0 and 1, our Shuffle request (stock's own mode 2 never runs) and stock's 3
MEMPLAY_VALUES = ('Off', 'Track', 'Location')       # stock's memory_play 0 .. 2
GAIN_VALUES = ('Low', 'High')                       # stock's gain mode 0, 1
REPLAYGAIN_VALUES = ('Off', 'Track', 'Album')       # stock's replaygain 0 .. 2 (stock's English for Track is "Audio")
FILTER_VALUES = ('Minimum Phase', 'Linear Fast Apodizing', 'Linear Fast', 'Linear Fast Low Ripple', 'Linear Slow', 'Minimum Fast', 'Minimum Slow', 'Minimum Low Dispersion')   # stock's filters 0 .. 7, shortened (docs/modules/playset.md)
DSD_VALUES = ('D2P', 'DOP', 'Native')               # stock's dsd mode 0 .. 2
USBVOL_VALUES = ('Fixed', 'Variable')               # stock's usbvol_mode 0, 1 (Volume Fixed, Volume Variable)
MAXVOL_VALUES, BOOTVOL_VALUES, BALANCE_VALUES = ('100',), ('Memory', '100'), ('L10', 'R10')   # the loudness rows' longest texts (patch/playset.c ps_value_text: the numbers and L3 / R2 are the same in every language; Memory is a key)
PLAYSET_PAGE = Page('m1plus_playset', 'm1plus_playset_page', 'Playback', layout=[
    Hdr('Queue'),
    Row('Play Mode', ACT_PLAYMODE, PSMODE_PAGE_INDEX),
    Row('Continue Playing', ACT_NEXTALBUM, NEXTALBUM_PAGE_INDEX),
    Row('Folder Skip', ACT_FOLDERSKIP),
    Row('Resume', ACT_MEMPLAY, PSMEM_PAGE_INDEX),
    Hdr('Transitions'),
    Row('Gapless', ACT_GAPLESS),
    Row('Crossfade', ACT_XFADE, PSXFADE_PAGE_INDEX),
    Hdr('Audio'),
    Row('Volume & Sound', ACT_PAGE, PSVOLUME_PAGE_INDEX),
    Row('Output', ACT_PAGE, PSOUTPUT_PAGE_INDEX),
])
PSVOLUME_PAGE = Page('m1plus_psvolume', 'm1plus_psvolume_page', 'Volume & Sound', layout=[
    Hdr('Volume'),
    Row('Gain', ACT_GAIN, PSGAIN_PAGE_INDEX),
    Row('Max Volume', ACT_MAXVOL, PSMAXVOL_PAGE_INDEX),
    Row('Default Volume', ACT_BOOTVOL, PSBOOTVOL_PAGE_INDEX),
    Row('ReplayGain', ACT_REPLAYGAIN, PSRG_PAGE_INDEX),
    Hdr('Stereo'),
    Row('Channel Balance', ACT_BALANCE, PSBAL_PAGE_INDEX),
    Row('Mono Audio', ACT_MONO),
    Row('Crossfeed', ACT_XFEED, PSXFEED_PAGE_INDEX),
])
PSOUTPUT_PAGE = Page('m1plus_psoutput', 'm1plus_psoutput_page', 'Output', layout=[
    Row('Digital Filter', ACT_PAGE, PSFILTER_PAGE_INDEX),
    Row('DSD Output Mode', ACT_DSD, PSDSD_PAGE_INDEX),
    Hdr('USB & Digital'),
    Row('USB Mode', ACT_STOCK, STOCK_USB),   # stock's usbset page (no widget of ours on it); Back returns here
    Row('USB Volume', ACT_USBVOL, PSUSB_PAGE_INDEX),
    Row('Digital Output', ACT_DIGITAL),
])
PSMODE_PAGE = Page('m1plus_psmode', 'm1plus_psmode_page', 'Play Mode', layout=[Row(v, ACT_PLAYMODESET, i) for i, v in enumerate(PLAYMODE_VALUES)])
PSMEM_PAGE = Page('m1plus_psmem', 'm1plus_psmem_page', 'Resume', layout=[Row(v, ACT_MEMPLAYSET, i) for i, v in enumerate(MEMPLAY_VALUES)])
PSGAIN_PAGE = Page('m1plus_psgain', 'm1plus_psgain_page', 'Gain', layout=[Row(v, ACT_GAINSET, i) for i, v in enumerate(GAIN_VALUES)])
PSRG_PAGE = Page('m1plus_psrg', 'm1plus_psrg_page', 'ReplayGain', layout=[Row(v, ACT_RGSET, i) for i, v in enumerate(REPLAYGAIN_VALUES)])
XFEED_VALUES = ('Off', 'Low', 'Medium', 'High')   # patch/stereo.h STEREO_OFF .. STEREO_HIGH (the user's choice; the player's effective level is 0 on Line Out and a USB DAC)
PSXFEED_PAGE = Page('m1plus_psxfeed', 'm1plus_psxfeed_page', 'Crossfeed', layout=[Row(v, ACT_XFEEDSET, i) for i, v in enumerate(XFEED_VALUES)]
                    + [Note('For headphones and Bluetooth. Not applied to Line Out, USB DAC or DSD.', lines=2)])
def _off_hidden(*items):
    """The items shown only while a switch is on start hidden (the switch is off by default; the payload shows them: patch/xfadeset.c xfade_show)."""
    for it in items: it.start_hidden = True
    return items


PSXFADE_PAGE = Page('m1plus_psxfade', 'm1plus_psxfade_page', 'Crossfade', layout=[Row('Crossfade', ACT_XFADESET)] + list(_off_hidden(
    Hdr('Crossfade Duration'), XfadeCard(), Row('Keep Albums Gapless', ACT_XFADEAUTO),
    Note('Overlaps tracks at transitions. Not applied to DSD, CUE, podcasts or audiobooks.', lines=2),
    Note("The sample rate stays the same from track to track; later tracks are resampled to it. Pause or skip to return to a track's own rate.", lines=4))))
COVER_STYLES = ('Albums', 'Solid', 'Mesh', 'Sunburst', 'Stripes', 'Band')   # the thumbnails' names, by style number (PLC_STYLE_*)
PLCOVER_PAGE = Page('m1plus_plcover', 'm1plus_plcover_page', 'Playlist Cover', layout=[CoverCard(), Row('Name on Cover', ACT_COVNAME), Note('Colours come from the albums in this playlist.', lines=2)])
PSFILTER_PAGE = Page('m1plus_psfilter', 'm1plus_psfilter_page', 'Digital Filter', layout=[Row(v, ACT_FILTERSET, i) for i, v in enumerate(FILTER_VALUES)])
PSDSD_PAGE = Page('m1plus_psdsd', 'm1plus_psdsd_page', 'DSD Output Mode', layout=[Row(v, ACT_DSDSET, i) for i, v in enumerate(DSD_VALUES)])
PSUSB_PAGE = Page('m1plus_psusb', 'm1plus_psusb_page', 'USB Volume', layout=[Row(v, ACT_USBVOLSET, i) for i, v in enumerate(USBVOL_VALUES)])
# The three loudness pages: stock's own widgets by stock's names, stock's own handlers bound to them (patch/playset.c ps_vol_opened). Max Volume and Channel Balance: the value card (stock's label) over the control card (- , slider, +;
# Channel Balance's buttons say L and R: a step toward the left or the right). Default Volume: the Volume Memory switch, then the same two cards, dimmed and inert while the switch is on (stock hides its slider view).
PSMAXVOL_PAGE = Page('m1plus_psmaxvol', 'm1plus_psmaxvol_page', 'Max Volume', layout=[VolCard('maxvol', 'value'), GAP, VolCard('maxvol', 'slider')])
PSBOOTVOL_PAGE = Page('m1plus_psbootvol', 'm1plus_psbootvol_page', 'Default Volume', layout=[Row('Volume Memory', ACT_BOOTMEM), GAP, VolCard('bootvol', 'value'), GAP, VolCard('bootvol', 'slider')])
VOLUME_PAGE = Page('m1plus_volume', 'm1plus_volume_page', 'Volume', layout=[VolumeCard(), Row('Max Volume', ACT_MAXVOL, PSMAXVOL_PAGE_INDEX), Row('Equalizer', ACT_PEQ, PEQ_PAGE_INDEX), Row('Volume & Sound', ACT_PAGE, PSVOLUME_PAGE_INDEX)])   # (the item holds a gap under the card; the rows are the second card: patch/volume.c volpage_go)
PSBAL_PAGE = Page('m1plus_psbal', 'm1plus_psbal_page', 'Channel Balance', layout=[VolCard('balance', 'value'), GAP, VolCard('balance', 'slider')])
# Settings > Library > Podcasts (docs/modules/settings.md, docs/modules/podcasts.md): the Podcast Discover switch in a card of its own; Directory (dimmed and inert while Discover is off) and Podcast Region in the next,
# and the note under it. (Not PODCASTS, the Podcasts browser: this is the settings page.)
PCSET_PAGE = Page('m1plus_podcastsettings', 'm1plus_podcastsettings_page', 'Podcasts', layout=[
    Row('Podcast Discover', ACT_PCSEARCH),
    GAP,
    Row('Directory', ACT_PCDIR, PCDIR_PAGE_INDEX),
    Row('Podcast Region', ACT_REGION, REGION_PAGE_INDEX),
    Note('Search words go to the chosen directory.', lines=2),
])
# Settings > Library > Podcasts > Podcast Directory (patch/podcasts.c pcdir_setting, docs/modules/podcasts.md "Podcast Directory"): Apple Podcasts or Podcast Index, a check on the chosen one; the names are the same in every language.
PCDIR_PAGE = Page('m1plus_podcastdirectory', 'm1plus_podcastdirectory_page', 'Podcast Directory', layout=[Row('Apple Podcasts', ACT_PCDIRSET, 0), Row('Podcast Index', ACT_PCDIRSET, 1)])
NEXTALBUM_PAGE = Page('m1plus_nextalbum', 'm1plus_nextalbum_page', 'Continue Playing', layout=[Row('Off', ACT_NASET, 0), Row('Next Albums', ACT_NASET, 1),
                                                                                        Note('Plays the next album in the order of Albums, the artist or Cover Flow', lines=2)])

# The keyboard page (patch/keyboard.c, docs/modules/keyboard.md): the navbar, a search field and our own QWERTY pad; opened by keyboard_open (the Developer row, later podcast search), no menu row.
KEYBOARD = Page('m1plus_keyboard', 'm1plus_keyboard_page', 'Keyboard', kind='keyboard')

# Settings > General > Keyboards (iOS style): the keyboards the on-screen keyboard offers. English is on by default, French (AZERTY) and Chinese (Pinyin) off, in iOS order; any of them may be
# turned off but the last one on (its row is dimmed and takes no tap). With two or more on, the keyboard page has a language key (and with Chinese a pinyin layer with a candidate strip, docs/modules/keyboard.md). The choices are saved in /mnt/data/m1plus/keyboard-english, keyboard-french and keyboard-pinyin (patch/keyboard.c).
KEYBOARDS_PAGE = Page('m1plus_keyboards', 'm1plus_keyboards_page', 'Keyboards', layout=[
    Row('English', ACT_KB_EN),
    Row('French (AZERTY)', ACT_KB_FR),
    Row('Chinese (Pinyin)', ACT_KB_ZH),
])

# The Search results page (patch/search.c, docs/modules/search.md): the plain navbar (Back, the query as the title, an edit-search button, Now Playing) over a stock list holding one content view the payload paints
# (Artists, Albums and Songs sections); opened by search_open after our keyboard, from the Songs page's Search and the album page's search disc, no menu row.
SEARCH = Page('m1plus_search', 'm1plus_search_page', 'Search', kind='search')

# The Folders page (patch/folders.c, docs/modules/folders.md): the Songs page's structure (the glass navbar, a large title, Play / Shuffle pills, a stock list holding one view the payload paints) over the stock folder state; one window for every level.
FOLDERS = Page('m1plus_folders', 'm1plus_folders_page', 'Folders', kind='folders')

# The Queue page (patch/queuepage.c, docs/modules/queue.md): the play queue under the glass controls; opened by Now Playing's queue button, no menu row.
QUEUE_PAGE = Page('m1plus_queue', 'm1plus_queue_page', 'Queue', kind='queue')

# The Wi-Fi page (patch/wifipage.c, docs/modules/wifi.md): the stock Wi-Fi page's list under our navbar; Settings > Wi-Fi (an ACT_STOCK row) opens it, the stock page only where it will not open.
WIFI_PAGE = Page('m1plus_wifi', 'm1plus_wifi_page', 'Wi-Fi', kind='wifi')
# One network's info page (patch/wifipage.c wi_open): opened by a network row's info glyph; the navbar's title is the network's name (the payload sets it).
WIFIINFO_PAGE = Page('m1plus_wifiinfo', 'm1plus_wifiinfo_page', 'Wi-Fi', kind='wifiinfo')
# The password page (patch/wifipage.c wk_open): "Enter Password" for a secured network that is joined for the first time, our keyboard embedded (keyboard_attach, KB_PASSWORD).
WIFIPASS_PAGE = Page('m1plus_wifipass', 'm1plus_wifipass_page', 'Enter Password', kind='wifipass')
# The Other Network flow (patch/wifipage.c wo_open, ws_open): one page for a hidden network (name, security, password; the keyboard embedded, KB_*) and the Security picker it opens.
WIFIOTHER_PAGE = Page('m1plus_wifiother', 'm1plus_wifiother_page', 'Join Wi-Fi Network', kind='wifiother')
WIFISEC_PAGE = Page('m1plus_wifisec', 'm1plus_wifisec_page', 'Security', kind='wifisec')
# The Bluetooth page (patch/btpage.c, docs/modules/bluetooth.md "The page"): Settings > Bluetooth and the All System Settings hub's Bluetooth row open it, stock's page where it will not open. The Wi-Fi page's cards, rows and glyphs.
BLUETOOTH_PAGE = Page('m1plus_bluetooth', 'm1plus_bluetooth_page', 'Bluetooth', kind='bluetooth')
# One paired device's page (patch/btpage.c bd_open): opened by the info glyph of a device row; the navbar's title is the device's name (the payload sets it). Connect / Disconnect, Headset Volume, Forget This Device.
BTDEVICE_PAGE = Page('m1plus_btdevice', 'm1plus_btdevice_page', 'Bluetooth', kind='btdevice')

# The search inside one show (patch/pcfind.c, docs/modules/podcasts.md "Search inside a show"): the Search page's field and keyboard over a list of one show's episodes; opened by the Show page's search button, no menu row.
PCFIND_PAGE = Page('m1plus_pcfind', 'm1plus_pcfind_page', 'Search Episodes', kind='pcfind')

# Settings > Playback > EQ (patch/peq_ui.c, docs/modules/peq.md): stock's Equalizer switch, the 10-Band EQ (our ten-band curve; its curve's name in grey before the check) and a row per APO / AutoEQ preset in
# /mnt/mmc/EQ, the one that plays checked. A cards page whose rows the payload binds itself (so kind 'peq', no exported rows): the switch in a card of its own, then a card of 10-Band EQ and
# one row per preset (the asset has PQ_ROWS, named and shown by the payload, which also sets each shown row's card piece: peq_items(n) is what it shows), or, with no preset, 10-Band EQ
# alone and the hint as a note under it. The bottom card has two link rows, 10-Band EQ (a grey curve name) and Presets (a grey count).
PEQ_ROWS = 64    # patch/offsets.inc PQ_ROWS (tools/pod_ui.py asserts it)
PEQ_SWITCH, PEQ_TENBAND_PICK, PEQ_PRESET = Row('Equalizer', ACT_PEQ_SWITCH), Row('10-Band EQ', ACT_PEQ_PICK), Row('', ACT_PEQ_PRESET)   # the preset rows have no text in the asset
PEQ_OUTPUT = Note('For Headphones')   # under the switch card: the output this page edits (patch/peqout.c: the payload sets "For Line Out" / "For USB DAC" at run time); the asset's text is the headphone one
PEQ_HINT = Note('Download headphone presets in Presets, or copy APO .txt files into EQ on the card.', lines=3)
DSD_NOTE = Note('EQ is not applied to DSD.')   # the grey note at the end of the Equalizer page and the 10-Band editor
PEQ_TENBAND = Row('Edit 10-Band EQ', ACT_PEQ_TENBAND)   # the bottom card under the picker: this link row (the grey curve name, the chevron: the editor) ...
PEQ_PRESETS = Row('Presets', ACT_PEQ_PRESETS)   # ... and this one (a grey count, the chevron: the Presets page)


def peq_items(n):
    """The page's layout while the card has n presets (what the payload leaves visible): the switch, the picker (10-Band EQ and the presets, or 10-Band EQ and the hint), the bottom card (10-Band EQ, Presets)."""
    return [PEQ_SWITCH, PEQ_OUTPUT, PEQ_TENBAND_PICK] + [PEQ_PRESET] * n + ([PEQ_HINT] if n == 0 else [GAP]) + [PEQ_TENBAND, PEQ_PRESETS, DSD_NOTE]


PEQ_PAGE = Page('m1plus_peq', 'm1plus_peq_page', 'Equalizer', kind='peq')
PEQ_PAGE.layout = [PEQ_SWITCH, PEQ_OUTPUT, PEQ_TENBAND_PICK] + [PEQ_PRESET] * PEQ_ROWS + [PEQ_HINT, GAP, PEQ_TENBAND, PEQ_PRESETS, DSD_NOTE]   # the asset: every row, the hint, then the bottom card (the payload hides the hint or the gap before it, whichever the card does not need)

# The Presets page (patch/peqlib.c, docs/modules/peq.md "Presets page"): Download from AutoEq (a card of its own), then a header AutoEq over the stamped files and a header On Card over the
# others, each file one 60 px row in a card. The asset has PEQ_ROWS slots for each section (the payload names, shows and sets the card pieces of as many as there are; the headers stay hidden
# while their section is empty). Rows are numbered in this order, so slot s is row 1 + s: the AutoEq slots first, then the On Card slots.
PEQLIB_DOWNLOAD = Row('Download from AutoEq', ACT_PEQ_AUTOEQ)
PEQLIB_AUTOEQ, PEQLIB_CARD = Hdr('AutoEq'), Hdr('On Card')
PEQLIB_ROW = Row('', ACT_PEQ_LIB)


def peqlib_items(n_ae=PEQ_ROWS, n_card=PEQ_ROWS):
    """The Presets page's layout: n_ae stamped files, n_card others (what the payload leaves visible; a section with none has no header)."""
    return [PEQLIB_DOWNLOAD, PEQLIB_AUTOEQ] + [PEQLIB_ROW] * n_ae + [PEQLIB_CARD] + [PEQLIB_ROW] * n_card


PEQLIB_PAGE = Page('m1plus_peqlib', 'm1plus_peqlib_page', 'Presets', kind='peqlib')
# The AutoEq download page (patch/autoeq.c, docs/modules/peq.md): Radio's search level's top (the glass Back, the title, the field under the bar), over the AutoEq list; opened from the Presets page's row, no menu row.
AUTOEQ_PAGE = Page('m1plus_autoeq', 'm1plus_autoeq_page', 'AutoEq', kind='autoeq')
PEQLIB_PAGE.layout = peqlib_items()   # the asset: every slot

# The preset page (patch/peqpage.c, docs/modules/peq.md "Preset page"): a preset's frequency response, its preamp and its bands, read only. A cards page the payload fills (kind 'peqpage', no exported
# rows): the graph card, the preamp row (a card of its own), a Bands header and PEQ_BANDS band rows in one card (the asset has them all, hidden; the payload names and shows as many as the preset has and sets
# each shown row's card piece), and the note under the card when the parser skipped lines (hidden otherwise).
PEQP_ROWS = 64   # patch/peq.h PEQ_BANDS (tools/pod_ui.py asserts it)
PEQP_PREAMP, PEQP_BAND, PEQP_HDR = Row('Preamp', ACT_PEQ_PREAMP), Row('', ACT_PEQ_BAND), Hdr('Bands')
PEQP_NOTE = Note('%d lines not supported were skipped.', lines=2)
PEQP_DELETE = Row('Delete Preset', ACT_PEQ_DELETE)   # row PEQP_ROWS + 1: the last of the card of Rename and Delete under the bands and the note, always shown
PEQP_RENAME = Row('Rename Preset', ACT_PEQ_RENAME, rid=PEQP_ROWS + 2)   # above Delete Preset in the same card, always shown


def peqp_items(n, skipped=False):
    """The preset page's layout with n bands (what the payload leaves visible); skipped: the note under the card shows (the space before the Rename / Delete card, which is last), else a gap."""
    return [GRAPH, GAP, PEQP_PREAMP, PEQP_HDR] + [PEQP_BAND] * n + ([PEQP_NOTE] if skipped else [GAP]) + [PEQP_RENAME, PEQP_DELETE]


PEQP_PAGE = Page('m1plus_peqpage', 'm1plus_peqpage_page', 'Equalizer', kind='peqpage')
PEQP_PAGE.layout = [GRAPH, GAP, PEQP_PREAMP, PEQP_HDR] + [PEQP_BAND] * PEQP_ROWS + [PEQP_NOTE, GAP, PEQP_RENAME, PEQP_DELETE]   # the asset: every band row, the note, then the Rename / Delete card (the payload hides the note or the gap before it, whichever the page does not need)

# The band page (patch/peqband.c, docs/modules/peq.md "Preset editing"): one band of the preset page, opened by a band row: the graph card with a ring on the band, the Peak / Low shelf / High shelf control, a card of three
# horizontal sliders (Frequency, Gain, Q: a tap on a value types it) and a hint. The navbar has Previous and Next band under the title "Band N". No rows: the payload binds the views by name.
PEQBAND_HINT = Note('Tap a value to type it exactly.')
PEQBAND_PAGE = Page('m1plus_peqband', 'm1plus_peqband_page', 'Equalizer', kind='peqband')   # (the title is the payload's: Band N)
PEQBAND_PAGE.layout = [GRAPH, SEGMENT, HSLIDERS, PEQBAND_HINT]
BAND_SEG_KEYS = ('Peak', 'Low shelf', 'High shelf')   # the control's three labels, in the order of peq_band.type 0 .. 2 (the preset page's keys: the Peak / Low shelf / High shelf forms)
BAND_ROW_KEYS = ('Frequency', 'Gain', 'Q')            # the sliders' labels (Q is the same everywhere)

# The 10-Band editor (patch/tenband.c, docs/modules/peq.md "10-Band EQ"), opened by the Equalizer page's 10-Band EQ link row: a Curve row card (a grey curve name, the chevron: the Curve page) at the top, the graph card (the preset page's),
# the region line's box (REGION), the card of ten sliders (a view the payload paints and handles the touch of), then one card with Preamp (grey "Auto · -5.0 dB" or "-3 dB", the chevron: the Preamp page) and Reset (white, plain). Rows are numbered in this order:
# pod_row0 Curve, pod_row1 Preamp, pod_row2 Reset. No exported rows: the payload binds them itself.
TB_CURVE, TB_PREAMP, TB_RESET = Row('Curve', ACT_PEQ_TCURVE), Row('Preamp', ACT_PEQ_TPREAMP), Row('Reset', ACT_PEQ_TRESET)
TB_SAVE = Row('Save as Preset', ACT_PEQ_TSAVE)   # rid 3 by place (pod_row3): its own card under the Preamp and Reset card, above the DSD note
TENBAND_PAGE = Page('m1plus_tenband', 'm1plus_tenband_page', '10-Band EQ', kind='tenband')
TENBAND_PAGE.layout = [TB_CURVE, GAP, GRAPH, REGION, SLIDERS, GAP, TB_PREAMP, TB_RESET, GAP, TB_SAVE, DSD_NOTE]
# The Curve page: one card, the ten curves in the record's order (PEQ_FLAT .. PEQ_CUSTOM), a check on the current one (arg = the curve id).
TENCURVE_NAMES = ('Flat', 'Pop', 'Rock', 'Dance', 'Blues', 'Metal', 'Vocal', 'Classical', 'Jazz', 'Custom')
TENCURVE_PAGE = Page('m1plus_tencurve', 'm1plus_tencurve_page', 'Curve', kind='tencurve')
TENCURVE_PAGE.layout = [Row(n, ACT_PEQ_CPICK, i) for i, n in enumerate(TENCURVE_NAMES)]
# The Preamp page: Auto (its grey value the cut Auto makes now) in a card of its own with the grey note about it under it, then a card of 0 dB .. -12 dB (the payload writes the texts: "%d dB" with U+2212 before a cut);
# row 0 is Auto, row 1 + n is -n dB (the rows are numbered across both cards).
TENPREAMP_STEPS = 13   # patch/peq.h PEQ_GAIN_MAX + 1: 0 .. -12 dB
TENPREAMP_PAGE = Page('m1plus_tenpreamp', 'm1plus_tenpreamp_page', 'Preamp', kind='tenpreamp')
TENPREAMP_PAGE.layout = [Row('Auto', ACT_PEQ_PAUTO), Note('Auto reduces the level to help prevent distortion from EQ boosts.', lines=2)] + [Row('', ACT_PEQ_PVAL, n) for n in range(TENPREAMP_STEPS)]   # the note's space is the gap between the cards

# The Navidrome root page (patch/ndroot.c, tools/pod_nd.py): the menu rows, the Server row, the footer and the shared empty state. It binds its own rows, so it is not a cards page (no rows for patch/m1plus.c).
NDROOT_PAGE = Page('m1plus_ndroot', 'm1plus_ndroot_page', 'Subsonic', kind='ndroot')
NDFOLDERS_PAGE = Page('m1plus_ndfolders', 'm1plus_ndfolders_page', 'Folders', kind='ndfolders')   # the Subsonic Folders browser (patch/ndfolders.c, tools/pod_nd.py build_folders): one window for every level

# The Navidrome Server page (patch/ndserver.c, tools/pod_ndserver.py): two cards of the Settings look, the login's three fields and Sync Now / Sign Out. It binds its own rows, so it is not a cards page
# (no rows for patch/m1plus.c): `layout` is only the asset's.
NDSERVER_PAGE = Page('m1plus_ndserver', 'm1plus_ndserver_page', 'Server', kind='ndserver')
NDSERVER_PAGE.layout = [Row('URL', ACT_NDVALUE, 0), Row('Username', ACT_NDVALUE, 1), Row('Password', ACT_NDVALUE, 2), GAP, Row('Sync Now', ACT_NDACT, 3), Row('Sign Out', ACT_NDACT, 4)]

# The Navidrome Sign In page (patch/ndserver.c nl_open, tools/pod_ndserver.py build_login): the Server page's three login rows with our keyboard embedded, as the Join Wi-Fi Network page.
NDLOGIN_PAGE = Page('m1plus_ndlogin', 'm1plus_ndlogin_page', 'Sign In', kind='ndlogin')

# Settings > Library > Scrobbling (patch/scrobble.c, patch/scrobpage.c, docs/modules/scrobble.md "Settings"): three cards: the Scrobbling switch with its note; the ListenBrainz and Last.fm account rows (value rows opening their pages);
# Auto Upload (switch) and Upload Scrobbles (action) with their note. Nothing is dimmed while Scrobbling is off: a log already on the card can still be uploaded.
LB_AUTO_NOTE = 'Uploads when Wi-Fi is connected.'
SCROBBLING_PAGE = Page('m1plus_scrobbling', 'm1plus_scrobbling_page', 'Scrobbling', layout=[
    Row('Scrobbling', ACT_SCROBBLE),   # the listens to the card's .scrobbler.log (patch/scrobble.c), off by default
    Note('Saved to .scrobbler.log on the card.'),
    Row('ListenBrainz', ACT_LB, LB_PAGE_INDEX),   # the account: its user name; opens the ListenBrainz page
    Row('Last.fm', ACT_LF, LF_PAGE_INDEX),   # the same for Last.fm
    GAP,
    Row('Auto Upload', ACT_LBAUTO),   # the automatic upload, for both services (patch/scrobble.c)
    Row('Upload Scrobbles', ACT_SCROBUP),   # sends the log now, to every service that is set up (patch/scrobpage.c)
    Note(LB_AUTO_NOTE, lines=3),   # the text plus the last upload (patch/scrobpage.c lb_note), as a wrapping label
])

# Settings > Library > Scrobbling > ListenBrainz (patch/scrobpage.c, docs/modules/scrobble.md "Settings"): one card of one row, Account (Not Set, or the user name the service gave; no tap), and the note under it (the token is set in the card's scrobble.ini, never here;
# there is no Sign Out: the user takes the token out of the file). The Auto Upload switch is on the Scrobbling page (both services share it).
LB_NOTE = 'Put your token from listenbrainz.org in scrobble.ini on the card.'
LB_PAGE = Page('m1plus_listenbrainz', 'm1plus_listenbrainz_page', 'ListenBrainz', layout=[
    Row('Account', ACT_INFO, INFO_LBACCT),
    Note(LB_NOTE, lines=3),
])
# Settings > Library > Scrobbling > Last.fm: the same page for the [LASTFM] section (Account: Not Set, Checking…, the user name, Sign-in Failed).
LF_NOTE = 'Put USER, PASSWORD, API_KEY and API_SECRET under [LASTFM] in scrobble.ini on the card. Get an API key at last.fm/api.'
LF_PAGE = Page('m1plus_lastfm', 'm1plus_lastfm_page', 'Last.fm', layout=[
    Row('Account', ACT_INFO, INFO_LFACCT),
    Note(LF_NOTE, lines=5),
])

# Settings > Library > Split Artists (patch/artsplit.c, docs/modules/artists.md "Split index", docs/modules/settings.md): the switch (off by default), then the Separators card of ten switch rows without glyphs,
# one per separator of the splitter (patch/common.h M1_SPLIT_*, ASSEP_LABELS); while the switch is off the Separators rows are dimmed and take no tap (patch/m1plus.c assep_show).
ASPLIT_NOTE = 'A track tagged A & B or A feat. B appears under each name in Artists. Names in artist-exceptions.txt on the card are never split.'
ASPLIT_PAGE = Page('m1plus_artistsplit', 'm1plus_artistsplit_page', 'Split Artists', layout=[
    Row('Split Artists', ACT_ASPLIT),
    Hdr('Separators'),
] + [Row(lab, ASSEP_ACTIONS[k]) for k, lab in enumerate(ASSEP_LABELS)] + [
    Note(ASPLIT_NOTE, lines=4),
])

# Settings > Library > Split Genres (patch/genresplit.c, docs/modules/artists.md "Split Genres"): the same page as Split Artists for the Genres list, with the five punctuation separators (GSSEP_BITS); the default separator is the semicolon alone.
GSPLIT_NOTE = 'A track tagged Rock; Pop appears under each name in Genres. Names in genre-exceptions.txt on the card are never split.'
GSPLIT_PAGE = Page('m1plus_genresplit', 'm1plus_genresplit_page', 'Split Genres', layout=[
    Row('Split Genres', ACT_GSPLIT),
    Hdr('Separators'),
] + [Row(lab, GSSEP_ACTIONS[k]) for k, lab in enumerate(GSSEP_LABELS)] + [
    Note(GSPLIT_NOTE, lines=4),
])

# Settings > General > Language (patch/language.c, docs/modules/language.md): one card of stock's own thirteen languages in the order of stock's language page (systemset/language_page; its table at 0x980f10,
# the word 0 .. 12 of the config key [SYSSET] LANGUAGE). Each row reads the language's own name by stock's key lan_* (the same text in every table, so the list does not follow the UI language).
LANGUAGE_KEYS = ('lan_simplified', 'lan_traditional', 'lan_english', 'lan_japanese', 'lan_korean', 'lan_french', 'lan_german', 'lan_spanish', 'lan_italian', 'lan_thai', 'lan_polish', 'lan_russian', 'lan_ukrainian')
LANGUAGE_NAMES = ('简体中文', '繁體中文', 'English', '日本語', '한국어', 'Français', 'Deutsch', 'español', 'Italiano', 'ภาษาไทย', 'Polski', 'Русский', 'Українська')   # the same text in all 16 stock tables (lan_english is 'English' here, where our own key English also exists)


class StockText(str):
    """A label that is a stock key's own text: pod_i18n.key_for gives `stock_key` even where our TEXT holds the same English (the language list's English)."""
    def __new__(cls, text, stock_key):
        s = super().__new__(cls, text); s.stock_key = stock_key
        return s


LANGUAGE_PAGE = Page('m1plus_language', 'm1plus_language_page', 'Language', layout=[Row(StockText(n, k), ACT_LANGSET, i) for i, (k, n) in enumerate(zip(LANGUAGE_KEYS, LANGUAGE_NAMES))])
# Its Audio Codec picker (the generic check rows of patch/m1plus.c): stock's eight choices in stock's order (btcoding 0 .. 7). Texts: the three LDAC ones are ours (stock's Thai LDAC HQ reads "SyncLink" and its Spanish, Polish,
# Russian and Ukrainian ones are too long for a row), the others are stock's own keys (btcode_aptxhd .. btcode_sbc: the same brand text in every table).
BT_CODECS = ('LDAC HQ', 'LDAC Standard', 'LDAC Connection', 'aptX HD', 'aptX', 'AAC', 'SBC HQ', 'SBC')
BT_CODEC_KEYS = ('', '', '', 'btcode_aptxhd', 'btcode_aptx', 'btcode_aac', 'btcode_sbchq', 'btcode_sbc')   # the stock key of the codecs that use one ('' = our own key, the English text)
BTCODEC_PAGE = Page('m1plus_btcodec', 'm1plus_btcodec_page', 'Audio Codec', layout=[Row(StockText(t, k) if k else t, ACT_BTCODECSET, i) for i, (t, k) in enumerate(zip(BT_CODECS, BT_CODEC_KEYS))])
BTCODEC_PAGE_INDEX = page_index('m1plus_btcodec')
# Settings > General > Date & Time (patch/datetime.c, docs/modules/datetime.md): stock's three date and time pages as cards, every state stock's own. Set Automatically (stock's switch) and Time Zone (a value row
# and its picker of our 43 zones, west to east, patch/timezones.c), Date and Time (value rows opening the two entry pages, each with its Set row: stock's set_systime), 24-Hour Time (stock's switch).
import timezones as _tz
DATETIME_PAGE_INDEX = page_index('m1plus_datetime')
TIMEZONE_PAGE_INDEX = page_index('m1plus_timezone')
DTDATE_PAGE_INDEX = page_index('m1plus_dtdate')
DTTIME_PAGE_INDEX = page_index('m1plus_dttime')
DTFIELD_PAGES = tuple(page_index(k) for k in ('m1plus_dtyear', 'm1plus_dtmonth', 'm1plus_dtday', 'm1plus_dthour', 'm1plus_dtminute'))   # the fields' picker pages, in the order of the field numbers 0 .. 4
DTYEAR_PAGE_INDEX = DTFIELD_PAGES[0]
assert DTFIELD_PAGES == tuple(range(DTYEAR_PAGE_INDEX, DTYEAR_PAGE_INDEX + 5)), 'the five field pickers are consecutive (patch/m1plus.c takes the field from the page number)'
DT_YEARS = (2022, 2050)   # stock's manual time page: the year selector's range (its init clamps anything else to 2022, 0x4a6508)
TZ_LABELS = tuple(label for label, _ in _tz.TIMEZONES)   # the picker's row labels: English zone names in every language (tools/pod_i18n.py BRANDS)
DT_NUMBERS = tuple(str(y) for y in range(DT_YEARS[0], DT_YEARS[1] + 1)) + tuple(str(i) for i in range(1, 32)) + tuple(f'{i:02d}' for i in range(60))   # the pickers' number labels, shown as they are
DATETIME_PAGE = Page('m1plus_datetime', 'm1plus_datetime_page', 'Date & Time', layout=[
    Row('Set Automatically', ACT_DTAUTO),
    Row('Time Zone', ACT_DTZONE, TIMEZONE_PAGE_INDEX),
    GAP,
    Row('Date', ACT_DTDATE, DTDATE_PAGE_INDEX),
    Row('Time', ACT_DTTIME, DTTIME_PAGE_INDEX),
    GAP,
    Row('24-Hour Time', ACT_DT24),
])
TIMEZONE_PAGE = Page('m1plus_timezone', 'm1plus_timezone_page', 'Time Zone', layout=[Row(_tz.TIMEZONES[i][0], ACT_DTZONESET, i) for i in _tz.ORDER])
DTDATE_PAGE = Page('m1plus_dtdate', 'm1plus_dtdate_page', 'Date', layout=[
    Row('Year', ACT_DTFIELD, DTFIELD_PAGES[0]), Row('Month', ACT_DTFIELD, DTFIELD_PAGES[1]), Row('Day', ACT_DTFIELD, DTFIELD_PAGES[2]),
    GAP,
    Row('Set Date', ACT_DTAPPLY, 0),
])
DTTIME_PAGE = Page('m1plus_dttime', 'm1plus_dttime_page', 'Time', layout=[
    Row('Hour', ACT_DTFIELD, DTFIELD_PAGES[3]), Row('Minute', ACT_DTFIELD, DTFIELD_PAGES[4]),
    GAP,
    Row('Set Time', ACT_DTAPPLY, 1),
])
DT_FIELD_VALUES = (range(DT_YEARS[0], DT_YEARS[1] + 1), range(1, 13), range(1, 32), range(24), range(60))   # the values of fields 0 .. 4
DT_FIELD_TITLES = ('Year', 'Month', 'Day', 'Hour', 'Minute')
for _f, (_title, _values) in enumerate(zip(DT_FIELD_TITLES, DT_FIELD_VALUES)):
    Page(f'm1plus_dt{_title.lower()}', f'm1plus_dt{_title.lower()}_page', _title,
         layout=[Row(f'{v:02d}' if _f >= 3 else str(v), ACT_DTSET, _f * 4096 + v) for v in _values])
# The Sleep Timer page (patch/sleeptimer.c, docs/modules/sleeptimer.md): one card of check rows, stock's Sleep Timer (the byte sleepflag and the word sleep_time, the seconds left) as stock's Power page sets it. Opened by Now Playing's More sheet row and
# the Control Center's Sleep Timer tile, not from the Settings list. The times are the presets stock's selectors (hours 0 .. 3, minutes 0 .. 59) can hold; the argument is the index.
SLEEP_VALUES = ('Off', '15 minutes', '30 minutes', '45 minutes', '1 hour', '1.5 hours', '2 hours')
SLEEP_SECONDS = (0, 900, 1800, 2700, 3600, 5400, 7200)   # the word sleep_time each row sets (the Off row clears the byte)
SLEEP_NOTE = 'The player turns off when the time is up'
SLEEP_PAGE = Page('m1plus_sleeptimer', 'm1plus_sleeptimer_page', 'Sleep Timer', layout=[Row(v, ACT_SLEEPSET, i) for i, v in enumerate(SLEEP_VALUES)] + [Note(SLEEP_NOTE, lines=2), Row('Time Left', ACT_SLEEPLEFT)])
SLEEPTIMER_PAGE_INDEX = page_index('m1plus_sleeptimer')

# Settings > Network Services (patch/netservice.c, docs/modules/wifi-transfer.md): stock's Network Service page as our own cards. AirPlay and DLNA are stock's two switches (the Control Center tiles' bytes), Wi-Fi Transfer opens
# our page of the same name: it stops the player and starts the file server as stock's Wi-Fi file transfer page does, shows the address and stops the server when the window goes.
NETSERVICE_PAGE = Page('m1plus_netservice', 'm1plus_netservice_page', 'Network Services', layout=[Row('AirPlay', ACT_NETAIR), Row('DLNA', ACT_NETDLNA), GAP, Row('SyncLink', ACT_STOCK, STOCK_SYNCLINK), Row('Wi-Fi Transfer', ACT_NETTRANS, WIFITRANSFER_PAGE_INDEX)])   # SyncLink: stock's synclink page (ACT_STOCK; Back returns here)
WT_INFO = 'On the same Wi-Fi, open this address in a browser to manage your music.'
WT_NOTE = 'Playback is paused while this page is open. Leave the page to turn it off.'
WT_SHOW_QR, WT_HIDE_QR = 'Show QR Code', 'Hide QR Code'   # the pill's two labels (patch/netservice.c wt_qr_set)
WT_HERO = Hero('wifi', 'Wi-Fi Transfer', WT_INFO)
WIFITRANSFER_PAGE = Page('m1plus_wifitransfer', 'm1plus_wifitransfer_page', 'Wi-Fi Transfer', layout=[WT_HERO, QrCard(WT_HERO), BigCard(), Note(WT_NOTE, lines=3, center=True), QrPill(WT_SHOW_QR)])   # the code takes the hero's place while shown

# Settings > Library > Update Library (patch/libupdate.c, docs/modules/libupdate.md): what the library holds and when it was last scanned, the two scans of stock's scan dialog, and stock's Auto Update switch. The rows have no glyphs (NOGLYPH_ACTIONS).
LU_NOTE1 = 'Choose Folders only adds new music. To remove deleted songs, use Update Now.'
LU_NOTE2 = 'Updates after a card is inserted or USB transfer ends.'
LIBUPDATE_PAGE = Page('m1plus_libupdate', 'm1plus_libupdate_page', 'Update Library', layout=[
    Row('Songs', ACT_INFO, INFO_LUSONGS), Row('Last Updated', ACT_INFO, INFO_LUWHEN), GAP,
    Row('Update Now', ACT_LUNOW), Row('Choose Folders', ACT_LUFOLDERS), Note(LU_NOTE1, lines=2),
    Row('Auto Update', ACT_LUAUTO), Note(LU_NOTE2, lines=2),
])
# Update Library > Choose Folders (patch/lupick.c, docs/modules/libupdate.md "The folder picker"): our picker in place of stock's systemset/specfolder_page; no rows (the payload paints them)
LUPICK_PAGE = Page('m1plus_lupick', 'm1plus_lupick_page', 'Choose Folders', kind='lupick')
# Settings > Developer > Tools > Card Script (patch/cardrun.c, docs/modules/cardrun.md "Developer page"): the card script runner by hand, and its log (a Release Notes page, patch/relnotes.c cardlog_open). The rows have no glyphs.
CR_NOTE = "Put m1plus-run.sh in the card's root folder. It runs as root; View Log shows its output."
CARDRUN_PAGE = Page('m1plus_cardrun', 'm1plus_cardrun_page', 'Card Script', layout=[
    Row('Status', ACT_INFO, INFO_CRSTATUS), GAP,
    Row('Run Now', ACT_CRRUN), GAP,
    Row('View Script', ACT_CRSRC), Row('View Log', ACT_CRLOG), Note(CR_NOTE, lines=2),
])
CARDLOG_PAGE = Page('m1plus_cardlog', 'm1plus_cardlog_page', 'Card Script Log', kind='relnotes')
CARDSRC_PAGE = Page('m1plus_cardsrc', 'm1plus_cardsrc_page', 'm1plus-run.sh', kind='relnotes')
NOGLYPH_ACTIONS = (ACT_SURFACE, ACT_BATSTYLE, ACT_LUNOW, ACT_LUFOLDERS, ACT_LUAUTO, ACT_CRRUN, ACT_CRLOG, ACT_CRSRC, ACT_XFADEAUTO, ACT_XFADESET, ACT_COVNAME)   # rows with no glyph: Update Library, Card Script, Crossfade's switches (tools/pod_ui.py cards_row)

# PAGES[0] is the entry page. The order is PAGE_ORDER's; a key with no page, or a page missing from PAGE_ORDER, stops the import.
_missing = [k for k in PAGE_ORDER if k not in _REGISTRY]
_unordered = [k for k in _REGISTRY if k not in _PAGE_NUMBER]
if _missing or _unordered: raise ValueError(f'PAGE_ORDER and the Page objects differ: no Page for {_missing}, not in PAGE_ORDER: {_unordered}')
PAGES = [_REGISTRY[k] for k in PAGE_ORDER]
