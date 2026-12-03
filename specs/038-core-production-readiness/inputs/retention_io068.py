"""Shared archive/name barriers extracted from the initial068 retention helper."""
import io
import gzip
import os
from pathlib import Path
import sys
import tarfile

R = Path(__file__).absolute().parents[3]
sys.path.insert(0, str(R / 'experiments/kernel037'))
from runner import guarded

def checked(path):
    path = Path(path)
    if any(part in {'parameters.bin', 'compression_prover_key.bin', 'core.mir'} for part in path.parts):
        raise ValueError('ProtectedRetentionPath')
    return guarded(path)

def write_archive(path, members):
    with checked(path).open('wb') as output:
        with gzip.GzipFile(filename='', fileobj=output, mode='wb', compresslevel=1, mtime=0) as encoded:
            with tarfile.open(fileobj=encoded, mode='w') as tar:
                for item, raw in members:
                    tar.addfile(item, io.BytesIO(raw))

def sync_retained(files, directories):
    for path in files:
        with checked(path).open('rb') as stream:
            os.fsync(stream.fileno())
    for path in sorted({checked(path) for path in directories}, key=lambda path: (-len(path.parts), str(path))):
        fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
