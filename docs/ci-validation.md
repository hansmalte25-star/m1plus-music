# CI validation

## Baseline

HWT-3 starts at `d44029d2c7326ad06134f2378ba2bbe0e063ef26`. The [recovery evidence](https://github.com/hansmalte25-star/m1plus-music/issues/5) identifies the original package and tool versions. [Wrapped RC1](https://github.com/hansmalte25-star/m1plus-music/issues/1) is frozen and outside CI validation.

GitHub lists 14 failed [historical workflow runs](https://github.com/hansmalte25-star/m1plus-music/actions/workflows/custom-firmware.yml) on `custom-firmware`. All 14 current job records say `cancelled` and contain no failed or cancelled step. The log for the latest job could not be retrieved. This evidence does not establish a compiler, dependency or regression failure, or the cause of the cancellations.

The [CI optimization draft](https://github.com/hansmalte25-star/m1plus-music/pull/3) adds uv caching and a manual full-build worker benchmark. The lockfile-keyed dependency-cache idea applies to the host checks. A full-build worker benchmark requires compatible tooling, pinned private inputs and agreement with the integration owner.

## Host workflow

The host workflow covers pull requests to any repository branch and runs on Ubuntu 24.04. A new run cancels an older run of the same PR. The workflow pins Action revisions, uv 0.13.9, CPython 3.15.2 and the SHA-256 of the SquashFS 4.7.5 source archive. It caches the uv download/build cache using the platform and dependency configuration. `uv sync --locked` uses the hashes in `uv.lock`. LLVM and LLD use Ubuntu's versioned 18 packages, whose patch versions follow the runner's signed package repository. The native smoke checks compile and link a little-endian MIPS ELF, run MIPS code under Unicorn 2.1.4 and verify that LZO packaging preserves nested permissions and ownership. The SquashFS probe compares SHA-256 at one and two workers with fixed input times.

The report records the scope, overall result, checked-out Git commit and tree, local source fingerprint, lockfile SHA-256, tool versions, elapsed times, and assertion counts. A passing host report requires every host check to pass. An explicit local exclusion reports `skipped` and exits nonzero, as do missing prerequisites for a required check. Private checks appear as `unavailable` outside the host scope. An Actions runner or setup failure can prevent report creation. Actions retains the public host logs and JSON for seven days.

Run the same suite locally with a locked environment, a host C compiler, LLVM/LLD and SquashFS on the path. Set `LLVM_BIN` and `LLD_BIN` to the native tool directories so the report records them.

```sh
uv sync --locked --python 3.15.2
uv run --locked python -I tools/ci_validate.py --report out/ci
```

## Private package verification

Verify an existing package using its independently trusted SHA-256.

```sh
uv run --locked python -I tools/verify_firmware.py /private/update.bin --sha256 <receipt-sha256>
```

This checks the exact TAR member allowlist, headers, padding, archive terminator, model and manifest, embedded MD5s and stock V2.3 system kernel SHA-256. The allowlist excludes bootloader and recovery-kernel images. After checking the SquashFS superblock and stock size limit, it copies the opaque rootfs image to private scratch space and uses `unsquashfs` to decode its metadata and file data, with a timeout. It reports the rootfs SHA-256 and does not unpack filesystem paths. The expected package SHA-256 must come from an independent trusted receipt.

The original HWT-3 build used LLVM/LLD 22.1.8, Python 3.15.2, SquashFS 4.7.5 and Unicorn 2.1.4. The host workflow probes a different LLVM major. Reproducing the original build requires the original toolchain and the sources, hashes and environment in the retained receipt. The build pins stock V2.3 in `tools/build.py`, Source Han Sans and Inter in `tools/mod_font.py`, and hostap and Debian headers in `tools/mod_wpa.py`. The main project's doctor checks those inputs locally. Full builds also need `llvm-objcopy`, `llvm-readelf`, the SquashFS tools and FFmpeg for the boot-logo tests.

The host guard test runs the HWT-3 Crash Guard logic against a temporary filesystem. It covers both Kill Switch paths, boot marker clearing, fallback after a failed boot, and failures writing the note or arming the timer. After integration-owner coordination, the existing `home` section can verify the stock hook and the compiled MIPS behavior under Unicorn with the built tree. Hardware still needs device validation. Keep the private package, build tree and inputs in the integration environment.

## Private PERF build

Run in an isolated worktree with the environment and inputs from the original HWT-3 receipt, after coordinating the build window with the integration owner. The public workflow has no private runner, inputs or build trigger. The existing local build, check, restore and release commands are covered in [the build workflow](workflow.md).

```sh
uv sync --locked --python 3.15.2
uv run --locked python -I tools/ci_private.py --preflight
pgrep -f '[t]ools/check.py --dev'
make dev FRESH=1 PERF=1 JOBS=5
uv run --locked python -I tools/ci_private.py --build latest --reference /private/HWT-3/update.bin
```

Wait for any active dev run before starting the build. Preflight checks the required HWT-3 versions and runs the existing doctor. The comparison requires a complete PERF receipt matching the checkout, tested tree and package, plus the original HWT-3 package pinned in issue #5. It reports the candidate and reference SHA-256, TAR metadata, the decoded SquashFS inventory fingerprint (including permissions, owners, timestamps and link targets), the decoded regular-file stream fingerprint, and digests for `demo`, `hciplayer` and the payload ELF. The rootfs inventory and stream are order-sensitive. Run `fwtool.py diff` on both verified packages in the private environment to investigate individual changed entries.

A fresh dev tag changes the manifest and the built About version. A different package or rootfs hash alone cannot identify the cause. Treat any differences beyond the verified tag-bearing fields as requiring review. The evidence report includes setup, regression and package timings. Compare performance with the original receipt on a comparable host. Peak memory and physical behavior require separate measurements. Publish only reviewed, sanitized summaries and hashes.
