"""Share complete identical tools from old closed pure-model jobs, not proof acceptance."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guard_owned_path
from cache_checker_preserve import digest, sync_directory
from phase_profile_logic import require_closed


def transport(path):
    path = guard_owned_path(path)
    if path.exists():
        return read(path)
    with gzip.GzipFile(fileobj=io.BytesIO(read(guard_owned_path(Path(str(path) + '.gz'))))) as stream:
        raw = stream.read(32 * 1024**2 + 1)
    assert len(raw) <= 32 * 1024**2
    return raw


assert not guard_owned_path(P / 'active-tree.json').exists()
require_closed(json.loads(transport(F / 'evidence/evaluation-input-proof003/receipt.json')),
               json.loads(transport(F / 'evidence/evaluation-input-proof003-source-after.json')), {0})
anchor = guard_owned_path(P / 'registry-construction-checks/input062proof003/compiled/kernel-literal-replay')
anchor_stat = anchor.lstat()
with anchor.open('rb') as stream:
    expected = digest(stream)
subjects = [('semantic-model-final001', name) for name in ['finalbase001', 'finalbenign001', 'finalaxiom001', 'finalweak001']]
subjects += [('semantic-model-policy-controls001', name) for name in ['axiom001', 'benign001', 'weak001']]
rows = []
for run, name in subjects:
    receipt_raw = transport(F / 'evidence' / run / 'receipt.json')
    receipt = json.loads(receipt_raw)
    assert receipt['exit_code'] == 0 and receipt['stop_reason'] is None
    assert receipt['tree_empty'] and receipt['group_empty'] and not receipt['leftovers_killed']
    assert 'model_gate.py' in receipt['argv'][-1] and ('proof ' + name) in receipt['argv'][-1]
    reference = receipt['source_subject_ref']
    subject_raw = transport(F / 'evidence' / reference['path'])
    assert (len(subject_raw), hashlib.sha256(subject_raw).hexdigest()) == (reference['bytes'], reference['sha256'])
    path = guard_owned_path(P / 'model-checks' / name / 'compiled/kernel-literal-replay')
    info = path.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1
    assert (info.st_size, stat.S_IMODE(info.st_mode), info.st_uid, info.st_gid, info.st_dev) == (expected[0], stat.S_IMODE(anchor_stat.st_mode), anchor_stat.st_uid, anchor_stat.st_gid, anchor_stat.st_dev)
    with path.open('rb') as stream:
        assert digest(stream) == expected
    with path.open('rb') as left, anchor.open('rb') as right:
        while True:
            a, b = left.read(65536), right.read(65536)
            assert a == b
            if not a:
                break
    rows.append(dict(path=str(path), canonical=str(anchor), bytes=expected[0], sha256=expected[1],
                     mode=stat.S_IMODE(info.st_mode), uid=info.st_uid, gid=info.st_gid, inode=info.st_ino,
                     device=info.st_dev, atime_ns=info.st_atime_ns, mtime_ns=info.st_mtime_ns,
                     run=run, receipt_sha256=hashlib.sha256(receipt_raw).hexdigest(),
                     source_subject_sha256=reference['sha256'], source_capture='Original pure-model job records a source subject; no Native source-after capture was scheduled. This is storage qualification only.'))
plan = dict(format='core038.closed-pure-model-checker-sharing.v1', rows=rows,
            controller_sha256=hashlib.sha256(read(Path(__file__))).hexdigest(), validation_acceptance=False,
            restoration='Every original raw path, full byte sequence, mode and owner remains. Restore independent copies and recorded per-path times before a historical consumer requiring mutation or original metadata. Pure-model receipt/source-subject identity and terminal group/tree are checked. No Native source-after record is fabricated or required for these originally pure-model jobs; no application proof acceptance is inherited.')
destination = guard_owned_path(F / 'evidence/shared-record-pure-checkers065001-plan.json')
assert not destination.exists()
with destination.open('xb') as stream:
    stream.write((json.dumps(plan, indent=2) + '\n').encode())
    stream.flush()
    os.fsync(stream.fileno())
for row in rows:
    path = guard_owned_path(Path(row['path']))
    assert path.lstat().st_ino == row['inode'] and path.lstat().st_nlink == 1
    temporary = guard_owned_path(path.with_name('shared-record065-tool.tmp'))
    assert not temporary.exists()
    os.link(anchor, temporary)
    os.replace(temporary, path)
    sync_directory(path.parent)
    assert path.lstat().st_ino == anchor_stat.st_ino
result = dict(files=len(rows), bytes_reclaimed=sum(row['bytes'] for row in rows), all_raw_paths_and_bytes_preserved=True, full_byte_comparison=True, validation_acceptance=False)
guard_owned_path(F / 'evidence/shared-record-pure-checkers065001-result.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
