"""Lossless cache custody; callers own admission, qualification and durable rows."""
import gzip
import hashlib
import os
from pathlib import Path
import re
import stat

from runner import guarded
from ir_stream084 import CountedWriter
from retention_io068 import sync_retained

MAX_SOURCE_BYTES = 32 * 1024**2
MAX_ENCODED_BYTES = 8 * 1024**2
PROTECTED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir',
             'feature-before038.json',
             'libbehavior_core-3c84244afc5e1a4f.rlib',
             'libbehavior_core-3c84244afc5e1a4f.rmeta'}


def _paths(*paths):
    values = [Path(path) for path in paths]
    # This entire check precedes guard traversal and every filesystem access.
    for path in values:
        if (not path.is_absolute() or '..' in path.parts
                or any(part in PROTECTED or 'cleanup126' in part for part in path.parts)):
            raise ValueError('ProtectedCachePath')
    if len(set(values)) != len(values):
        raise ValueError('CachePathCollision')
    return [guarded(path) for path in values]


def _fingerprint(path, bound):
    digest = hashlib.sha256()
    count = 0
    with guarded(path).open('rb') as stream:
        for block in iter(lambda: stream.read(65536), b''):
            count += len(block)
            if count > bound:
                raise ValueError('CacheReadBound')
            digest.update(block)
    return count, digest.hexdigest()


def _identity(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_nlink, info.st_mode,
            info.st_uid, info.st_gid, info.st_mtime_ns)


def _same(archive, source, expected_bytes):
    count = 0
    with gzip.open(guarded(archive), 'rb') as decoded, guarded(source).open('rb') as original:
        while True:
            left, right = decoded.read(65536), original.read(65536)
            count += len(left)
            if count > expected_bytes or left != right:
                raise ValueError('CacheRoundtripMismatch')
            if not left:
                break
    if count != expected_bytes:
        raise ValueError('CacheRoundtripLength')


def preserve_one(source, temporary_archive, archive, *, expected_sha256,
                 persist_record, max_encoded_bytes):
    """Sync recovery bytes, persist a complete row, then retire one original.

    persist_record must durably save/sync the row before returning. On failure
    after unlink, that row and at least one synced archive name permit recovery.
    No exception is converted into successful retirement or promotion.
    """
    source, temporary_archive, archive = _paths(source, temporary_archive, archive)
    if (type(max_encoded_bytes) is not int or not 0 < max_encoded_bytes <= MAX_ENCODED_BYTES
            or not isinstance(expected_sha256, str)
            or re.fullmatch('[0-9a-f]{64}', expected_sha256) is None):
        raise ValueError('CachePreservationArguments')
    info = source.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
            or info.st_nlink != 1 or not 0 < info.st_size <= MAX_SOURCE_BYTES):
        raise ValueError('CacheSourceOwnership')
    if temporary_archive.exists() or archive.exists():
        raise ValueError('CacheArchiveExists')
    if _fingerprint(source, MAX_SOURCE_BYTES) != (info.st_size, expected_sha256):
        raise ValueError('CacheSourceChanged')
    copied = 0
    with source.open('rb') as original, temporary_archive.open('xb') as destination:
        with gzip.GzipFile(filename='', fileobj=CountedWriter(destination, max_encoded_bytes),
                           mode='wb', compresslevel=1, mtime=0) as encoded:
            for block in iter(lambda: original.read(65536), b''):
                copied += len(block)
                if copied > info.st_size:
                    raise ValueError('CacheSourceGrew')
                encoded.write(block)
    encoded_bytes, encoded_sha = _fingerprint(temporary_archive, max_encoded_bytes)
    if copied != info.st_size or encoded_bytes >= info.st_size:
        raise ValueError('CacheNoSavingOrChangedSource')
    _same(temporary_archive, source, info.st_size)
    row = dict(source=str(source), source_bytes=info.st_size, source_sha256=expected_sha256,
               device=info.st_dev, inode=info.st_ino, mode=stat.S_IMODE(info.st_mode),
               uid=info.st_uid, gid=info.st_gid, atime_ns=info.st_atime_ns,
               mtime_ns=info.st_mtime_ns, temporary_archive=str(temporary_archive),
               archive=str(archive), archive_bytes=encoded_bytes, archive_sha256=encoded_sha)
    sync_retained([temporary_archive], [temporary_archive.parent])
    persist_record(dict(row))
    if (_identity(source.lstat()) != _identity(info)
            or _fingerprint(source, MAX_SOURCE_BYTES) != (info.st_size, expected_sha256)
            or _fingerprint(temporary_archive, max_encoded_bytes) != (encoded_bytes, encoded_sha)):
        raise ValueError('CacheChangedBeforeUnlink')
    _same(temporary_archive, source, info.st_size)
    if archive.exists():
        raise ValueError('CacheArchiveAppeared')
    source.unlink()
    sync_retained([], [source.parent])
    # Exclusive promotion cannot overwrite an existing retained archive. If it
    # fails, keep the already synced temporary recovery and durable row intact.
    os.link(temporary_archive, archive)
    sync_retained([archive], [archive.parent])
    temporary_archive.unlink()
    sync_retained([], [temporary_archive.parent])
    return row
