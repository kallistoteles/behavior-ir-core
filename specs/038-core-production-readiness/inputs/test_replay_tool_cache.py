"""Exercise actual tool-cache integrity rejection; no model proof is accepted here."""
import hashlib
import json
from pathlib import Path
import shutil
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from endpoint_baseline import executable_digest
from replay_tool_cache import check, install

sha = lambda raw: hashlib.sha256(raw).hexdigest()
name = sys.argv[1]
assert len(sys.argv) == 2 and name.isalnum()
work = guarded(P / 'registry-construction-checks' / name)
work.mkdir(parents=True, mode=0o700, exist_ok=False)
guarded(work / 'compiled').mkdir()
guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
base = guarded(P / 'registry-construction-checks/input062proof003')
lean, c_source = base / 'project/KernelLiteralReplay.lean', base / 'project/KernelLiteralReplay.c'
binary = base / 'compiled/kernel-literal-replay'
policy = F / 'inputs/replay-tool-cache-001.json'
frame = json.loads(read(F / 'evidence/replay-tool-cache-source063001.json'))
original = read(R / frame['original_path']).decode()
assert sha(original.encode()) == frame['original_sha256']
updated = original
for patch in frame['patches']:
    assert updated.count(patch['before']) == 1
    updated = updated.replace(patch['before'], patch['after'], 1)
assert updated == read(F / frame['owned_copy']).decode() and sha(updated.encode()) == frame['owned_sha256']
rows = []

def rejected(label, expected, *args):
    try:
        check(*args)
    except ValueError as error:
        assert str(error) == expected, (label, str(error))
        rows.append(dict(case=label, rejection=expected))
    else:
        raise AssertionError('ReplayToolCacheControlEscaped:' + label)

changed_c = guarded(work / 'ChangedReplay.c')
changed_c.write_bytes(read(c_source) + b'\n')
rejected('changed-c-source', 'ReplayToolCSource', policy, lean, changed_c, binary)
forged = json.loads(read(policy))
forged['base_result_sha256'] = '0' * 64
forged_path = guarded(work / 'forged-policy.json')
forged_path.write_text(json.dumps(forged) + '\n')
rejected('forged-base-result', 'ReplayToolBaseIdentity', forged_path, lean, c_source, binary)
extra = json.loads(read(policy))
extra['accept_application'] = True
extra_path = guarded(work / 'extra-policy.json')
extra_path.write_text(json.dumps(extra) + '\n')
rejected('unknown-policy-field', 'ReplayToolPolicy', extra_path, lean, c_source, binary)
corrupt = guarded(work / 'compiled/corrupt-replay')
assert binary.stat().st_size <= 512 * 1024**2
shutil.copyfile(binary, corrupt)
corrupt.chmod(0o700)
assert corrupt.stat().st_nlink == 1 and corrupt.stat().st_ino != binary.stat().st_ino
with corrupt.open('r+b') as stream:
    stream.seek(123)
    before = stream.read(1)
    assert len(before) == 1
    stream.seek(123)
    stream.write(bytes([before[0] ^ 1]))
patch = dict(path=str(corrupt), base_path=str(binary), base_sha256=executable_digest(binary),
    bytes=corrupt.stat().st_size, offset=123, before=before.hex(), after=bytes([before[0] ^ 1]).hex(),
    sha256=executable_digest(corrupt), mode=0o700,
    reconstruction='Copy the exact retained base executable to a new independent inode, set mode0700 and apply this one-byte patch. This is a reproducible controlled executable cache, never an accepted checker or unique proof source.')
guarded(work / 'corruption-patch.json').write_text(json.dumps(patch, indent=2) + '\n')
rejected('actual-corrupt-binary', 'ReplayToolBinaryDigest', policy, lean, c_source, corrupt)
installed = guarded(work / 'compiled/kernel-literal-replay')
evidence = install(policy, lean, c_source, installed)
assert evidence['application_proof_acceptance'] is False
assert installed.stat().st_ino == binary.stat().st_ino
result = dict(complete=True, rejected=rows, benign_tool_installation=evidence,
    source_frame_checked=True, corruption_patch=patch, whole_product_complete=False)
guarded(work / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(dict(negative_controls=len(rows), benign_tool_installation=True,
    source_frame_checked=True, application_proof_acceptance=False, whole_product_complete=False)))
