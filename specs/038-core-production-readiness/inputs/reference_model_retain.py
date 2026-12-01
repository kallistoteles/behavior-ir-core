"""Retain the complete small source/proof products of closed reference-model runs."""
import hashlib
import json
import os
import stat
import sys
import tarfile
from pathlib import Path

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from endpoint_retain import digest
from phase_profile_logic import require_closed
from source_manifest import verify

sha = lambda raw: hashlib.sha256(raw).hexdigest()
cases = [
    ('red001', 'missing', 1), ('green001', 'baseline', 1),
    ('green002', 'baseline2', 0), ('laws001', 'laws', 0),
    ('proof001', 'proof', 1), ('proof002', 'proof2', 0),
    ('wrong-target001', 'wrong-target', 1),
    ('omit-incoming001', 'omit-incoming', 1),
    ('forget-used001', 'forget-used', 1),
    ('benign001', 'benign', 0), ('wrong-root001', 'wrong-root', 1),
    ('axiom-root001', 'axiom-root', -9), ('axiom-root002', 'axiom-root2', 1)]
quality = json.loads(read(guarded(E / 'current-native-quality-015.json')))
verify(R, E, quality['files_manifest'])
previous = json.loads(read(guarded(E / 'boundary-coverage-sources-001/index.json')))
assert any(v['source_manifest'] == quality['files_manifest'] or
           all(v['source_manifest'][k] == quality['files_manifest'][k]
               for k in ['path', 'bytes', 'sha256']) for v in previous['runs'])
closures = []
paths = []
def small_files(base):
    base = guarded(base)
    for current, dirs, files in os.walk(base, followlinks=False):
        # Compiled .olean files and the large replay executable are reproducible
        # build products. Preserve their commands/hashes, not duplicate binaries.
        dirs[:] = [n for n in dirs if n not in
                   {'compiled', 'parameters.bin', 'compression_prover_key.bin'}]
        for name in sorted(files):
            if name in {'parameters.bin', 'compression_prover_key.bin'}:
                continue
            path = guarded(Path(current) / name)
            assert stat.S_ISREG(path.lstat().st_mode)
            assert path.stat().st_size <= 32 * 1024**2
            yield path

for suffix, case, code in cases:
    name = 'reference-model-' + suffix
    rr = read(guarded(E / name / 'receipt.json'))
    aa = read(guarded(E / (name + '-source-after.json')))
    receipt, after = json.loads(rr), json.loads(aa)
    if suffix == 'axiom-root001':
        assert receipt['exit_code'] == -9 and receipt['stop_reason'] == 'CacheGrowthLimit'
        assert receipt['tree_empty'] and receipt['group_empty'] and receipt['leftovers_killed']
        assert after['source_unchanged']
    else:
        require_closed(receipt, after, {code})
    assert all(after['manifest'][k] == quality['files_manifest'][k]
               for k in ['path', 'bytes', 'sha256'])
    closures.append({'run': name, 'case_directory': case, 'exit_code': code,
        'stop_reason': receipt['stop_reason'], 'leftovers_killed': receipt['leftovers_killed'],
        'wall_ns': receipt['wall_ns'], 'receipt_sha256': sha(rr),
        'source_after_sha256': sha(aa), 'native_source_manifest': after['manifest']})
    paths.extend(small_files(P / 'reference-model-checks' / case))

for case in ['proof2', 'benign']:
    base = guarded(P / 'reference-model-checks' / case)
    subject = json.loads(read(guarded(base / 'subject.json')))
    assert subject['controller_sha256'] == sha(read(guarded(base / 'controller.py')))
    assert subject['plan_sha256'] == sha(read(guarded(base / 'plan.json')))
    assert read(guarded(base / 'roots.json')) == read(guarded(F / 'inputs/reference-model-roots.json'))
    for row in subject['sources']:
        raw = read(guarded(base / 'project' / (row['module'].replace('.', '/') + '.lean')))
        assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
    result = json.loads(read(guarded(base / 'check/result.json')))
    assert result['status'] == 'proved_for_declared_subject' and len(result['audit']) == 15
    assert result['kernel_scope'] == 'selected_expected_root_transitive_dependencies'
    assert not result['feature_complete'] and result['feature_native_status'] == 'unestablished'
    assert result['literal_replay_control']['rejection_exit_code'] == 1
    assert b'fresh default kernel accepts' in read(guarded(base / 'check/fresh-kernel/stdout.txt'))
assert b'Wrong expected theorem type' in read(guarded(P / 'reference-model-checks/wrong-root/check/lean-Audit/stdout.txt'))
assert b'Unexpected transitive axiom' in read(guarded(P / 'reference-model-checks/axiom-root2/check/lean-Audit/stdout.txt'))
for case, module, diagnostic in [
        ('wrong-target', 'ReferenceChecks', b'is false'),
        ('omit-incoming', 'References', b'not definitionally equal'),
        ('forget-used', 'References', b'Not a definitional equality')]:
    assert diagnostic in read(guarded(P / 'reference-model-checks' / case /
                                       ('Core038.' + module + '.stdout.txt')))

paths.extend(small_files(E / 'reference-model-controller-sources-001'))
paths.extend(guarded(F / 'model' / (module.replace('.', '/') + '.lean'))
             for module in ['Core038.Numeric', 'Core038.ValueDomain',
                            'Core038.References', 'Core038.ReferenceChecks'])
paths.extend(guarded(F / 'inputs' / name) for name in
             ['reference_model_gate.py', 'reference_model_retain.py',
              'reference-model-001.json', 'reference-model-roots.json', 'cleanup119.py'])
paths.extend([guarded(E / 'cleanup119-plan.json'), guarded(E / 'cleanup119-manifest.json')])
entries, payloads = [], {}
for path in sorted(set(paths), key=str):
    size, h = digest(path)
    member = h + '.payload'
    payloads.setdefault(member, path)
    entries.append({'path': str(path), 'root_id': 'private' if path.is_relative_to(P) else 'repository',
        'relative_path': str(path.relative_to(P if path.is_relative_to(P) else R)),
        'bytes': size, 'sha256': h, 'mode': stat.S_IMODE(path.stat().st_mode),
        'archive_member': member})
out = guarded(E / 'reference-model-pilot-001')
out.mkdir(mode=0o700, exist_ok=False)
archive = guarded(out / 'inputs.tar.xz')
members = []
with tarfile.open(archive, 'w:xz') as tar:
    for name, path in sorted(payloads.items()):
        size, h = digest(path)
        info = tarfile.TarInfo(name)
        info.size, info.mode, info.mtime = size, 0o600, 0
        with guarded(path).open('rb') as stream:
            tar.addfile(info, stream)
        members.append({'name': name, 'bytes': size, 'sha256': h})
with tarfile.open(archive, 'r:xz') as tar:
    assert tar.getnames() == [v['name'] for v in members]
    for row in members:
        with tar.extractfile(row['name']) as stream:
            raw = stream.read(32 * 1024**2 + 1)
        assert len(raw) == row['bytes'] and sha(raw) == row['sha256']
for row in entries:
    path = guarded(Path(row['path']))
    assert digest(path) == (row['bytes'], row['sha256'])
    assert stat.S_IMODE(path.stat().st_mode) == row['mode']
size, h = digest(archive)
manifest = {'format': 'core038.reference-model-retention.v1', 'entries': entries,
    'members': members, 'archive_bytes': size, 'archive_sha256': h, 'closures': closures,
    'controller_sha256': sha(read(guarded(Path(__file__)))),
    'native_source_retention': 'evidence/boundary-coverage-sources-001/index.json',
    'compiled_products': 'Excluded from archive; private build files remain. Exact source, commands, compiler/checker pins, executable hashes and proof exports are retained. The unique quota-failed partial executable is untouched.',
    'early_controller_limitation': 'Initial smoke runs predate controller self-copy/hash binding. Their complete module/test sources, commands and actual logs are retained, but no contemporaneous full-controller hash is claimed. Full self-bound baseline proof002 and all later controls are retained.',
    'scope': 'Independent raw complete-state reference interpretation only. Native ordering/deduplication, input acquisition, schema/state validity, full error construction, generic execution and Rust correspondence remain open. The quota stop and missing-root setup failure are not semantic rejections.',
    'whole_product_complete': False}
guarded(out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
print(json.dumps({'files': len(entries), 'unique_payloads': len(members),
                  'archive_bytes': size, 'closed_runs': len(closures),
                  'all_bytes_verified': True, 'whole_product_complete': False}))
