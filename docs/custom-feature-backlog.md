# Custom firmware enhancement backlog

Pending implementation and regression testing; not a release claim.

- Pause playback on unplug from either 3.5 mm or 4.4 mm output, subject to hardware event availability; do not auto-resume.
- Double-tap Shift for Caps Lock; tap again to unlock.
- Playlist artwork enable/disable setting; improve loading latency with artwork enabled as well.
- Long-press track menu: multiple selection, queue and playlist actions, preserve order.
- Playlists tab: independent list or 2/3/4-column cover grid, retaining playlist names in all layouts. Respect artwork disable setting.
- History tab: reuse improved track long-press menu including multiple selection, queue and playlist actions; do not delete files or clear history as a side effect.

Validate on the existing emulator where possible, and verify hardware-specific behavior on the device. Do not bypass build or package verification.

## Approved playlist visual specification

Reproduce the approved preview 1:1 within native screen constraints. When playlist artwork is disabled, show colorful vinyl placeholders instead of decoding album artwork. Retain playlist names, up to two lines, centered below tiles. Support list and 2/3/4-column layouts; four columns was selected in the preview, not mandated as default. Assign stable colors per playlist. Tile SVG reference: viewBox 0 0 100 100; background rect 100x100 rx=4; centered record circle (50,50) radius 32 fill #171717; concentric grooves radii 15,20,25,29, white stroke opacity 0.14; center label radius 10, #FF45E1 for Daily Mix and #B9A59B otherwise; spindle hole radius 2 fill #171717. Background palette in preview order: #532449, #253F50, #776041, #384D3D, #493040, #303A64, #624332, #343434. Page background #111318, accent #FF45E1. Prefer pre-rendered lightweight assets or cached native drawing. No original cover reads in disabled mode. Validate visual geometry and navigation latency on device.

## Navigation responsiveness

- Songs tab: prioritize first visible text rows and input responsiveness over cover decoding; defer artwork to bounded work batches, load visible rows first, reuse cached covers where safe, cancel stale work on navigation, avoid decoding while scrolling where practical. Preserve song order, selection and playback actions.
- Home search: prioritize opening keyboard and accepting input; defer expensive index preparation where feasible, reuse valid indexes, invalidate on library changes, cancel stale work, defer result artwork. Preserve existing substring, phrase and apostrophe-independent matching. Do not lose input during initialization.
- Measure before/after tap-to-first-visible-content and tap-to-interactive latency on cold/warm opens, large libraries and slow SD cards; measure scrolling responsiveness and memory use. No numerical performance claim until measured. Keep UI-thread work bounded; do not assume stock APIs are thread-safe.

### Search latency correction from device observation

Keyboard opens instantly already. Initial typed letters appear about one second late; subsequent typing is instant. Prioritize first-keystroke echo, not keyboard opening. Profile first input callback, index initialization and initial search separately; causes remain unverified. Keep input responsive and preserve all keystrokes during initialization. Measure first-key-to-visible-character latency separately from result latency, on cold and warm opens.

## Battery indicator design shortlist

User favorites, not final selection: design 3 Power Bar (numeric percentage above thin proportional rounded bar) and design 6 Capsule (rounded pill, proportional accent fill, centered white numeric percentage). Preview palette: background #111318, track #36363C / #292930, accent #FF45E1 or selected theme accent, red #FF5252 at <=15%, green #45DF92 when charging. Show exact reported integer percentage, not quarter steps. Adapt to native status bar and test readability. Do not implement a final choice until confirmed.

## Approved battery indicator designs (supersedes shortlist)

User approved all three: 3 Power Bar, 6 Capsule, 10.1 Split Integrated. Provide a persistent settings selector. Proposed default 10.1 (assistant choice, not explicitly mandated). Power Bar: white percentage above thin rounded proportional accent bar. Capsule: fully rounded pill, dark track, 70% opacity accent fill clipped to pill, thin accent outline, centered white percentage. Split Integrated: rounded rectangle with less rounded corners (preview 148x46 radius 10; compact 49x18 radius 4), dark #303038 track, full-opacity proportional accent fill clipped to shape, no outline, centered bold white percentage. All show actual integer 0–100%, selected accent, red <=15%, green and lightning while charging; retain selection after restart. Validate contrast, charging glyph and 100% fit, native status-bar geometry, and update behavior on device. No implementation yet.

### Confirmed battery color and settings refinement

All three approved styles must use the same full-opacity accent fill as Split Integrated 10.1; this supersedes Capsule's previous 70% opacity. Resolve color dynamically from the current accent palette, update immediately when accent or battery style changes, and persist the style across restarts. Keep common low-battery red and charging green overrides and charging glyph. Proposed menu location Settings > Display > Battery Style, subject to native menu layout. Validate contrast for all supported accents and percentage legibility. Not yet implemented.

### Global battery rendering across views

User supplied photos of full-cover playback with dark status bar and normal playback with dynamic olive/gold album-derived background. Cover all status-bar-bearing screens, including normal and alternate playback, full-cover view, home, lists, settings and overlays where applicable. Keep all three styles on the same full-opacity selected accent (existing low/charging overrides); adapt neutral track and percentage contrast as needed, including text crossing fill boundary. Test light/dark/saturated backgrounds, all supported accents, 0–100%, charging, screen transitions and song changes. Reuse existing background information if available; no additional cover decoding or expensive analysis. Preserve other status icons and layout. Optional adaptive/monochrome color modes were proposed but not approved; do not assume required. Implementation and hardware validation pending.

## System themes

User requests selectable system themes. Proposed, not yet approved individually: AMOLED Black (#000000), Midnight (#111318), Graphite (#292929), Nordic Blue (#192637), Light (#F2F2F5). Separate theme from accent and battery style; persist selection and aim for immediate updates. Cover menus, lists, keyboard, search, playlists, Daily Mix, dialogs, status bar and playback views. Proposed optional playback background selector (album-derived or system theme). Audit stock assets and native palette hooks, contrast, redraw behavior, memory and performance before implementation. Preview layouts are conceptual, not approved replacements for existing navigation. Implementation pending.

### Theme-aware matte mini-player

User prefers the lower playback bar to use the solid theme surface colors shown in the system-theme previews instead of Apple-like Liquid Glass. Remove glass/translucency/blur styling where feasible; use opaque theme surface, subtle rounded corners, theme-aware primary/secondary text and existing artwork and controls. Proposed thin accent-colored progress indicator; preserve existing navigation and playback behavior. Preview surface colors: Black #171717, Midnight #22252E, Graphite #3D3D3D, Nordic Blue #2B4057, Light #FFFFFF. Full playback background selector remains a separate proposal, not an approved mandatory change. Audit native rendering hooks and test contrast, redraw cost and responsiveness. Implementation pending.

### Approved mini-player style selector

User approves the previous matte mini-player preview, including its theme surface, artwork, title/artist, playback controls and thin accent progress bar. Implement as default, retaining the existing glass appearance as an optional selectable alternative under design/Appearance settings (Mini Player Style: Matte / Liquid Glass). Style independent of system theme and accent; persist across restart and aim for immediate switching. Preserve existing glass renderer rather than replacing it with a simulated gradient. Validate both styles, theme combinations, playback controls, redraw and performance. Implementation pending.

## Interface language

User requires the system interface to remain English. Use English for all new settings, labels, dialogs, actions and errors, consistent with existing terminology. Preserve existing language options where feasible; do not translate user music metadata. Verify English strings and layout fit during implementation.

### Final mini-player naming

User confirms English selector labels Matte (default) and Frosted (original glass appearance). Frosted supersedes the proposed Liquid Glass label; preserve the original glass appearance. Both styles selectable and persistent, independent of theme and accent. Implementation pending.
