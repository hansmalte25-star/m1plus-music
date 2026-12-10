#!/usr/bin/env python3
"""Validate an existing private Shanling M1 Plus package without extracting or writing it."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import tarfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fwtool


# Official stock V2.3 pins, documented in docs/firmware.md.
STOCK_KERNEL_SHA256 = 'e7e305152ee0c4815c9399fe56b2773affef287ad6b7dd2723f2e45df2004498'
STOCK_ROOTFS_SIZE = 55_885_824


def inspect_package(path, expected_sha, *, kernel_sha=STOCK_KERNEL_SHA256):
    with open(path, 'rb') as package:
        digest = hashlib.file_digest(package, 'sha256').hexdigest()
        if digest != expected_sha.casefold():
            raise ValueError(f'package SHA-256 mismatch: got {digest}, expected {expected_sha}')
        package.seek(0)
        problems, _ = fwtool.verify_package(fileobj=package)
        if problems:
            raise ValueError('\n'.join(problems))

        package.seek(0)
        with tarfile.open(fileobj=package, mode='r:') as archive:
            info = fwtool.parse_info(archive.extractfile(fwtool.INFO_NAME).read().decode())
            kernel, rootfs = fwtool.PAYLOAD
            with archive.extractfile(kernel) as source:
                got_kernel = hashlib.file_digest(source, 'sha256').hexdigest()
            if got_kernel != kernel_sha:
                raise ValueError(f'system kernel SHA-256 differs from stock: {got_kernel}')

            rootfs_size = archive.getmember(rootfs).size
            with archive.extractfile(rootfs) as source:
                superblock = fwtool.read_sq_superblock(source)
            if not (superblock['version'] == '4.0' and superblock['compression'] == 'lzo'
                    and superblock['block_size'] == 131_072 and superblock['inodes'] > 0):
                raise ValueError(f'unexpected SquashFS layout: {superblock}')
            if not 96 <= superblock['bytes_used'] <= rootfs_size <= STOCK_ROOTFS_SIZE:
                raise ValueError(f'invalid SquashFS size: {superblock["bytes_used"]} used, '
                                 f'{rootfs_size} archived, {STOCK_ROOTFS_SIZE} stock limit')
    return dict(model=info['model'], version=info['version'], package_sha256=digest,
                kernel_sha256=got_kernel, rootfs_size=rootfs_size, squashfs=superblock)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    parser.add_argument('--sha256', required=True, help='Trusted SHA-256 from the private build receipt')
    args = parser.parse_args()
    if not re.fullmatch(r'[0-9a-fA-F]{64}', args.sha256):
        parser.error('--sha256 requires exactly 64 hexadecimal digits')
    try:
        print(json.dumps(inspect_package(args.package, args.sha256), indent=2))
    except (OSError, tarfile.TarError, ValueError, KeyError) as error:
        print(f'Package validation failed: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
