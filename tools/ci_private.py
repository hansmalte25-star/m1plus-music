#!/usr/bin/env python3
"""Verify a local PERF build receipt and compare two private HWT-3 packages."""

import argparse
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tarfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doctor
import verify_firmware
import workflow


HWT3_SHA256 = '54842e1ba3bf7ba585e98de05c2f113c8c2a0cff9a26868706b1fb134ba99af6'
HWT3_BINARIES = {
    'demo': '9594fa4427a11727159f86d65c0537ad87328a5148b796f97152a3c6ee7a3eab',
    'hciplayer': '0296e5775d9d50eb85378006ee59d5eb4988f28da6ed15fecc4f3024ced6309a',
    'elf': 'c2b6453b96e0f35c8ae7734d81fa1d0dd375965459d419bbb9ccfdd1cd28dea3',
}
VERSIONS = {
    'python': '3.15.2',
    'clang': '22.1.8',
    'ld.lld': '22.1.8',
    'llvm-readelf': '22.1.8',
    'mksquashfs': '4.7.5',
    'unsquashfs': '4.7.5',
}


def check_versions(environment):
    mismatches = [f'{tool} {version}' for tool, version in VERSIONS.items()
                  if not re.search(rf'(?<![\d.]){re.escape(version)}(?![\d.])', environment.get(tool, ''))]
    if environment.get('requirements', {}).get('unicorn') != '2.1.4':
        mismatches.append('unicorn 2.1.4')
    if mismatches:
        raise ValueError(f'HWT-3 tool version mismatch. Required: {", ".join(mismatches)}')


def compare(candidate, reference):
    """Report independently comparable archive, inventory and data evidence."""
    fields = ('package_sha256', 'version', 'kernel_sha256', 'tar_metadata', 'rootfs_sha256',
              'rootfs_inventory_sha256', 'rootfs_file_stream_sha256')
    return {f'{field}_equal': candidate[field] == reference[field] for field in fields}


def collect(directory, reference):
    if subprocess.check_output(['git', 'status', '--porcelain'], cwd=workflow.ROOT, text=True):
        raise ValueError('private evidence requires a clean validation worktree')
    package, manifest = workflow.tested_package(directory, require_perf=True)
    if manifest.get('inputs') != workflow.input_key() or manifest.get('mode') != 'dev':
        raise ValueError('receipt is for a different source or environment')
    environment = workflow.environment()
    check_versions(environment)
    if environment != manifest.get('environment'):
        raise ValueError('current toolchain does not match the manifest')
    receipt = workflow.read(package.parent / 'results.json')
    timing = receipt.get('timings', {})
    if not all(type(timing.get(key)) in (int, float) and math.isfinite(timing[key]) and timing[key] >= 0
               for key in ('setup', 'tests', 'package')):
        raise ValueError('receipt lacks valid setup, test or package timings')

    candidate = verify_firmware.inspect_package(package, manifest['package_sha256'])
    if candidate['version'] != manifest.get('tag'):
        raise ValueError('package version differs from the verified build manifest')
    baseline = verify_firmware.inspect_package(reference, HWT3_SHA256)
    binaries = {'demo': manifest['demo_sha256'], 'elf': manifest['elf_sha256'],
                'hciplayer': workflow.sha(package.parent / 'tree/rootfs/usr/bin/hciplayer')}
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD', 'HEAD^{tree}'],
                                       cwd=workflow.ROOT, text=True).splitlines()
    return dict(scope='private-perf-receipt', git_commit=revision[0], git_tree=revision[1],
                source=manifest['sources'], build_source=manifest['build_sources'],
                binaries={name: dict(candidate_sha256=digest, hwt3_sha256=HWT3_BINARIES[name],
                                     equal=digest == HWT3_BINARIES[name]) for name, digest in binaries.items()},
                environment=environment,
                tests=len(receipt['tests']), assertions=sum(t['counts'][0] for t in receipt['tests'] if t['counts']),
                timings={key: timing[key] for key in ('setup', 'tests', 'package')},
                candidate=candidate, reference=baseline, comparison=compare(candidate, baseline))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', default='latest', help='Development build directory or latest')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--reference', type=Path, help='Private original HWT-3 package')
    mode.add_argument('--preflight', action='store_true', help='Check exact HWT-3 versions and pinned build inputs')
    args = parser.parse_args()
    try:
        if args.preflight:
            check_versions(workflow.environment())
            return subprocess.call([sys.executable, '-I', doctor.__file__])
        print(json.dumps(collect(args.build, args.reference), indent=2))
    except (OSError, ValueError, tarfile.TarError, subprocess.SubprocessError) as error:
        print(f'Private validation failed: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
