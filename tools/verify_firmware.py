#!/usr/bin/env python3
"""Validate a private Shanling M1 Plus package without modifying it or extracting its filesystem."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fwtool


# Official stock V2.3 pins, documented in docs/firmware.md.
STOCK_KERNEL_SHA256 = 'e7e305152ee0c4815c9399fe56b2773affef287ad6b7dd2723f2e45df2004498'
STOCK_ROOTFS_SIZE = 55_885_824


def check_tar_layout(archive, stream):
    """Require consecutive plain headers and an intact zero-filled archive terminator."""
    end = 0
    for member in archive:
        if member.offset != end or member.offset_data != end + tarfile.BLOCKSIZE or member.sparse is not None:
            raise ValueError(f'extended or nonconsecutive TAR header at offset {end}')
        data_end = member.offset_data + member.size
        padding = -data_end % tarfile.BLOCKSIZE
        stream.seek(data_end)
        if stream.read(padding) != bytes(padding):
            raise ValueError(f'invalid TAR member padding at offset {data_end}')
        end = data_end + padding

    stream.seek(end)
    if stream.read(2 * tarfile.BLOCKSIZE) != bytes(2 * tarfile.BLOCKSIZE):
        raise ValueError('missing or corrupt TAR end markers')
    for padding in iter(lambda: stream.read(1 << 20), b''):
        if len(padding) % tarfile.BLOCKSIZE or any(padding):
            raise ValueError('invalid data after TAR end markers')


def verify_rootfs(source):
    """Decode all represented filesystem data in a bounded subprocess, without unpacking paths."""
    with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryFile() as decoded:
        image = Path(directory) / 'rootfs.sqfs'
        with image.open('w+b') as out:
            shutil.copyfileobj(source, out, length=1 << 20)
            out.seek(0)
            digest = hashlib.file_digest(out, 'sha256').hexdigest()
        result = subprocess.run(['unsquashfs', '-strict-errors', '-processors', '1', '-pf', '-', str(image)],
                                stdout=decoded, stderr=subprocess.PIPE, timeout=120)
        if result.returncode:
            details = result.stderr.decode(errors='replace').strip()
            raise ValueError(f'SquashFS decode failed (exit {result.returncode}): {details}')
        decoded.seek(0)
        metadata = hashlib.sha256()
        for line in decoded:
            if line == b'# START OF DATA - DO NOT MODIFY\n':
                if decoded.readline() != b'#\n':
                    raise ValueError('invalid SquashFS pseudo-file data marker')
                break
            metadata.update(line)
        else:
            raise ValueError('missing SquashFS pseudo-file data marker')
        data = hashlib.file_digest(decoded, 'sha256').hexdigest()
    return dict(rootfs_sha256=digest, rootfs_inventory_sha256=metadata.hexdigest(),
                rootfs_file_stream_sha256=data)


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
            check_tar_layout(archive, package)
            tar_metadata = [
                dict(name=m.name, mode=m.mode, uid=m.uid, gid=m.gid, uname=m.uname, gname=m.gname, mtime=m.mtime)
                for m in archive.getmembers()
            ]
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
            with archive.extractfile(rootfs) as source:
                rootfs_hashes = verify_rootfs(source)
    return dict(model=info['model'], version=info['version'], package_sha256=digest,
                kernel_sha256=got_kernel, rootfs_size=rootfs_size, squashfs=superblock,
                tar_metadata=tar_metadata, **rootfs_hashes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    parser.add_argument('--sha256', required=True, help='Trusted SHA-256 from the private build receipt')
    args = parser.parse_args()
    if not re.fullmatch(r'[0-9a-fA-F]{64}', args.sha256):
        parser.error('--sha256 requires exactly 64 hexadecimal digits')
    try:
        print(json.dumps(inspect_package(args.package, args.sha256), indent=2))
    except (OSError, tarfile.TarError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        print(f'Package validation failed: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
