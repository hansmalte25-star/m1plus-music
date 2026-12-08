# Custom firmware enhancement backlog

Pending implementation and regression testing; not a release claim.

- Pause playback on unplug from either 3.5 mm or 4.4 mm output, subject to hardware event availability; do not auto-resume.
- Double-tap Shift for Caps Lock; tap again to unlock.
- Playlist artwork enable/disable setting; improve loading latency with artwork enabled as well.
- Long-press track menu: multiple selection, queue and playlist actions, preserve order.
- Playlists tab: independent list or 2/3/4-column cover grid, retaining playlist names in all layouts. Respect artwork disable setting.
- History tab: reuse improved track long-press menu including multiple selection, queue and playlist actions; do not delete files or clear history as a side effect.

Validate on the existing emulator where possible, and verify hardware-specific behavior on the device. Do not bypass build or package verification.
