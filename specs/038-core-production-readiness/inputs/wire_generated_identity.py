"""The same exact generated-source fence is used by proof and tamper controls."""
import hashlib
from runner import read, guarded


def verify_generated_sources(directory, fence):
    rows = fence['files']
    if len(rows) != 3 or {row['name'] for row in rows} != {'Types.lean', 'Funs.lean', 'BehaviorCore.lean'}:
        raise ValueError('WireGeneratedFileSet')
    for row in rows:
        raw = read(guarded(directory / row['name']))
        if (len(raw), hashlib.sha256(raw).hexdigest()) != (row['bytes'], row['sha256']):
            raise ValueError('WireGeneratedIdentity:' + row['name'])
