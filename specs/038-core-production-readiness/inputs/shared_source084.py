"""Share immutable owned source files; independent copies precede future mutation."""
import hashlib
import os
from pathlib import Path
import re
import stat
from runner import guarded,read

ROOT=Path('/var/tmp/behavior-ir-core036-v2/w039/source-candidates')
FORBIDDEN={'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'}


def share(source,destination,expected):
    source,destination=Path(source),Path(destination)
    for path in [source,destination]:
        if FORBIDDEN & set(path.parts) or '..' in path.parts or not path.is_absolute():
            raise ValueError('SharedSourcePath')
        if not path.is_relative_to(ROOT):
            raise ValueError('SharedSourceScope')
    if not isinstance(expected,str) or not re.fullmatch('[0-9a-f]{64}',expected):
        raise ValueError('SharedSourceDigest')
    source,destination=guarded(source),guarded(destination)
    info=source.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_size>32*1024**2:
        raise ValueError('SharedSourceIdentity')
    raw=read(source)
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError('SharedSourceIdentity')
    os.link(source,destination,follow_symlinks=False)
    linked=destination.lstat()
    if ((linked.st_dev,linked.st_ino)!=(info.st_dev,info.st_ino)
            or read(source)!=raw or read(destination)!=raw):
        raise ValueError('SharedSourceAfter')
