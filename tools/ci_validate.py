#!/usr/bin/env python3
"""Run bounded host checks and report explicitly which firmware checks need private inputs."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check
import doctor
import workflow


ROOT = Path(__file__).resolve().parents[1]
HOST_TESTS = ('tools', 'docs', 'cdefs', 'consts', 'coverflow', *check.MATTE_HOST)
PRIVATE_CHECKS = {
    'full-firmware-build': 'Needs integration-owner coordination and pinned private inputs',
    'crash-guard-and-kill-switch-mips': 'Needs a built tree for test/pod/home.py',
    'stock-kernel-and-package': 'Needs the actual private package',
    'stock-and-built-tree-regressions': 'Need the proprietary stock and built trees',
    'hardware': 'Needs a physical Shanling M1 Plus',
}


def llvm_path(binary):
    directory = os.environ.get('LLD_BIN' if binary == 'ld.lld' else 'LLVM_BIN')
    return str(Path(directory) / binary) if directory else binary


def native_probe(probe):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        if probe == 'squashfs':
            digests = []
            for workers in (1, 2):
                fixture = root / str(workers)
                try:
                    if not doctor.squashfs_metadata(fixture, processors=workers):
                        raise SystemExit('SquashFS did not preserve nested file mode and ownership')
                except subprocess.CalledProcessError as error:
                    raise SystemExit(f'SquashFS exited {error.returncode}: {error.stderr!r}') from error
                digests.append(workflow.sha(fixture / 'probe.sqfs'))
            if digests[0] != digests[1]:
                raise SystemExit(f'SquashFS fixture SHA-256 differs across worker counts: {digests}')
            print(f'SquashFS LZO nested metadata and 1/2 worker SHA-256: OK ({digests[0]})')
            return

        obj = root / 'probe.o'
        elf = root / 'probe.elf'
        subprocess.run([llvm_path('clang'), '--target=mipsel-linux-gnu', '-march=mips32r2',
                        '-mabi=32', '-ffreestanding', '-fno-pic', '-mno-abicalls',
                        '-x', 'c', '-c', '-o', str(obj), '-'],
                       input=b'int probe(void) { return 42; }\n', check=True)
        subprocess.run([llvm_path('ld.lld'), '-m', 'elf32ltsmip', '-e', 'probe',
                        '-o', str(elf), str(obj)], check=True)
        header = subprocess.check_output([llvm_path('llvm-readelf'), '-h', str(elf)], text=True)
        if 'ELF32' not in header or 'little endian' not in header or 'MIPS' not in header:
            raise SystemExit(f'Expected a little-endian ELF32 MIPS binary\n{header}')
        print(header)


def plan():
    python = [sys.executable, '-I']
    native = python + [__file__, '--probe']
    clang = llvm_path('clang')
    ruff = str(Path(sys.executable).with_name('ruff'))
    return [
        ('lint', [ruff, 'check'], (ruff,)),
        ('llvm-lld-mips', native + ['llvm'], (clang, llvm_path('ld.lld'), llvm_path('llvm-readelf'))),
        ('unicorn-mips', python + [str(ROOT / 'tools/doctor.py'), '--emulator'], ()),
        ('squashfs-lzo', native + ['squashfs'], ('mksquashfs', 'unsquashfs')),
        ('package-decode', python + [str(ROOT / 'test/tools.py'), '--native-package'],
         ('mksquashfs', 'unsquashfs')),
        *((name, check.test_cmd(name, None), ('cc',) if name == 'coverflow' or name in check.MATTE_HOST
           and name != 'matte_assets' else ()) for name in HOST_TESTS),
        ('daily-mix-custom', python + [str(ROOT / 'test/daily_mix_custom.py')], ('cc', clang)),
        ('extra-custom', python + [str(ROOT / 'test/extra_custom.py')], ('cc',)),
        ('home-guard-host', python + [str(ROOT / 'test/home_guard_host.py')], ('cc',)),
    ]


def run(report, skip):
    started = time.monotonic()
    report.mkdir(parents=True, exist_ok=True)
    tasks = plan()
    names = {name for name, _, _ in tasks}
    if not tasks or len(names) != len(tasks) or names.intersection(PRIVATE_CHECKS):
        raise SystemExit('Host check plan must contain distinct required checks')
    unknown = set(skip) - names
    if unknown:
        raise SystemExit(f'Unknown checks to skip: {", ".join(sorted(unknown))}')
    results = [dict(name=name, status='unavailable', reason=reason, required=False)
               for name, reason in PRIVATE_CHECKS.items()]
    for name, cmd, dependencies in tasks:
        result = dict(name=name, required=True)
        missing = [binary for binary in dependencies if shutil.which(binary) is None]
        if name in skip:
            result.update(status='skipped', reason='Explicitly disabled for this run')
        elif missing:
            result.update(status='unavailable', reason=f'Missing tools: {", ".join(missing)}')
        else:
            log_path = report / f'{name}.log'
            start = time.monotonic()
            rc, log = workflow.run_logged(cmd, log_path, timeout=120)
            counts = check.counts(log)
            status = 'passed' if check.test_ok(dict(rc=rc, counts=counts)) else 'failed'
            result.update(status=status, seconds=round(time.monotonic() - start, 3),
                          exit_code=rc, assertions=counts, log=log_path.name)
            if status == 'failed':
                result['reason'] = workflow.exit_description(rc)
                print(log[-4000:], flush=True)
        results.append(result)
        print(f'{result["status"]:11} {name} {result.get("reason", "")}', flush=True)

    totals = {status: sum(r['status'] == status for r in results)
              for status in ('passed', 'failed', 'skipped', 'unavailable')}
    commit, tree = subprocess.check_output(['git', 'rev-parse', 'HEAD', 'HEAD^{tree}'], text=True).splitlines()
    passed = all(r['status'] == 'passed' for r in results if r['required'])
    workflow.write(report / 'results.json', dict(
        scope='host', passed=passed,
        git_commit=commit, git_tree=tree,
        source=workflow.source_key(), lock_sha256=workflow.sha(ROOT / 'uv.lock'),
        environment=workflow.environment(), seconds=round(time.monotonic() - started, 3),
        totals=totals, checks=results,
    ))
    summary = ['| Check | Result | Seconds | Details |', '| --- | --- | ---: | --- |']
    for result in results:
        details = result.get('reason') or result['log']
        summary.append(f'| {result["name"]} | {result["status"]} | {result.get("seconds", "")} | {details} |')
    if summary_path := os.environ.get('GITHUB_STEP_SUMMARY'):
        with Path(summary_path).open('a') as output:
            output.write('\n'.join(summary) + '\n')
    print(totals)
    return not passed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, default=ROOT / 'out/ci')
    parser.add_argument('--skip', action='append', default=[], metavar='CHECK')
    parser.add_argument('--probe', choices=('llvm', 'squashfs'), help=argparse.SUPPRESS)
    args = parser.parse_args()
    os.chdir(ROOT)
    if args.probe:
        return native_probe(args.probe)
    return run(args.report, args.skip)


if __name__ == '__main__':
    sys.exit(main())
