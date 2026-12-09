# Development audit — 2026-12-09

Scope: preliminary independent audit of `fix/hardware-feedback-v1` at `037cf139ef3884a90535100a23ef61d8a7b07534` and source packages provided separately. No flash approval.

## Verified

- Branch SHA matches expected at session start. Other protected-by-request branches (`main`, `custom-firmware`, `hardware-tested-v1`) were not changed.
- `fix/hardware-feedback-v1` is one commit ahead of `hardware-tested-v1` and changes 14 files, including `test/hardware_feedback.py`.
- Repo uses Python >=3.15,<3.16, pinned `uv.lock`, clang/LLD, Unicorn, pyelftools and SquashFS tools. This execution container has Python 3.13.5, Clang and LLD; no `unsquashfs`, `mksquashfs`, `clang-format`, Unicorn or pyelftools; outgoing git DNS is inaccessible. Thus `make dev PERF=1` is NOT verified and cannot currently be honestly reported as passed.
- Uploaded `update(1).bin`: 61,173,760 bytes, version `V2.1-1.12.0`; its `fwtool.py verify` returns both embedded MD5 checks OK. SHA-256 `0ded3e348c79c8a1bb1195b02eb293537612feb4d21915f51a8b518d9018af63`.
- Uploaded stock V2.3 archive contains `update.bin` version `V2.3`; both embedded MD5 checks OK. Extracted stock update SHA-256 `eddbec78d1994e64973461fe46ebcfad5022a448bde529fd0cbadbf6e183aef4`.
- Both packages have the same kernel SHA-256 `e7e305152ee0c4815c9399fe56b2773affef287ad6b7dd2723f2e45df2004498`.
- Firmware rootfs sizes: uploaded development 55,750,656 bytes; stock V2.3 55,885,824 bytes. Development superblock: LZO, 131072-byte blocks, squashfs 4.0, 4144 inodes; stock: LZO, 131072-byte blocks, squashfs 4.0, 3332 inodes.
- Existing GitHub Actions runs inspected for `custom-firmware`: latest 14 visible returned runs all failed. This does not establish a test failure cause without downloading relevant logs.
- Commit `037cf139` addresses Daily Mix playlist/remix/mount, cover cache retries and cold search. Its commit message explicitly says full emulator expectations and complete firmware build remain pending. Hardware latency goal <=100 ms is not measured.

## Action / recovery

1. Run targeted `test/hardware_feedback.py` on exact branch and resolve regressions.
2. Install/provision pinned Python 3.15, SquashFS and clang-format; run `make setup`, `make doctor`, targeted tests and only then `make dev PERF=1`.
3. Review CI failure logs and PR #3; leave shared branches unchanged.
4. Stabilize Matte PR #4 and capture native firmware renderer previews; preserve Frosted and existing functions.
5. Do not release or flash before full tests and human hardware validation.

## Hardware checklist (pending, no passes asserted)

- With SD delayed: same-day Daily Mix is restored after reboot; no unintended regeneration or internal writes.
- Playlist tile: 25 tracks, original order, existing/new playlist, duplicate prevention, cancel is non-mutating; card background still opens details.
- Remix: busy indicator, repeated taps, success/error feedback, previous mix while working, uninterrupted playback.
- Cover thumbnails: Songs and queue vs Search/Now Playing; rapid scroll, no stale negative cache.
- Search: cold first key visually <=100 ms measured by high-frame-rate recording; preserve all typed characters, sorting and pinyin.
- Matte/Frosted switching, 8 accents, crash guard and kill switch, touch/navigation, lock screen, status/queue battery styles; audio/EQ unaffected.

## CI diagnostic follow-up

- Workflow run `48086416991` (head `aa3dfc03...`) reports workflow conclusion `failure`, while job `147593719265` (`build`) is actually `cancelled`; job steps endpoint returned an empty list. Download of job logs returned `404 BlobNotFound`. Root cause cannot be established from those results.
- The supplied 55-page `M1Plus-Music-User-Guide.pdf` was opened locally; cover states `Version 1.12.0`. It was not treated as source for unverified runtime behavior.
- Attempted targeted regression via `python test/hardware_feedback.py` on the locally supplied main archive failed because the test is only on the newer hardware-feedback branch, not in the dated main archive. No regression pass may be claimed.
