# CI validation

## Baseline

HWT-3 starts at `d44029d2c7326ad06134f2378ba2bbe0e063ef26`. The [recovery evidence](https://github.com/hansmalte25-star/m1plus-music/issues/5) identifies the original package and tool versions. [Wrapped RC1](https://github.com/hansmalte25-star/m1plus-music/issues/1) is frozen and outside CI validation.

GitHub lists 14 failed [historical workflow runs](https://github.com/hansmalte25-star/m1plus-music/actions/workflows/custom-firmware.yml) on `custom-firmware`. All 14 current job records say `cancelled` and contain no failed or cancelled step. The log for the latest job could not be retrieved. This evidence does not establish a compiler, dependency or regression failure, or the cause of the cancellations.

The [CI optimization draft](https://github.com/hansmalte25-star/m1plus-music/pull/3) adds uv caching and a manual full-build worker benchmark. The lockfile-keyed dependency-cache idea applies to the host checks. A full-build worker benchmark requires compatible tooling, pinned private inputs and agreement with the integration owner.
