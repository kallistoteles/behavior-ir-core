"""Independently rederive069 proof/control retention and unchanged Native scope."""
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from phase_profile_logic import require_closed
from source_manifest import verify
from command_construction_result import complete_export
from normalization_controls069 import CASES
from retention_io068 import sync_retained
from prepared_replay_retain067 import validate as validate067

sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(guarded(path)))

def closure(run, code, native):
    raw, afterRaw = read(E / run / 'receipt.json'), read(E / (run + '-source-after.json'))
    receipt, after = json.loads(raw), json.loads(afterRaw)
    require_closed(receipt, after, {code})
    subjectRaw = read(E / (run + '-subject.json'))
    reference = receipt['source_subject_ref']
    assert (len(subjectRaw), sha(subjectRaw)) == (reference['bytes'], reference['sha256'])
    assert json.loads(subjectRaw)['files_manifest'] == native
    return dict(run=run, exit_code=code, receipt_sha256=sha(raw), source_after_sha256=sha(afterRaw))

def retention(name):
    stage = guarded(P / 'tmp' / (name + '-compiled-retention'))
    raw = read(stage / 'plan.json')
    assert raw == read(E / (name + '-storage069.json'))
    plan = json.loads(raw)
    assert plan['work'] == name
    archive = guarded(Path(plan['compiled_archive']))
    if not archive.exists():
        relocation = load(P / 'normalization-compiled-relocation069001/plan.json')
        matches = [row for row in relocation['files'] if row['original_path'] == str(archive)]
        assert len(matches) == 1 and matches[0]['source_plan_sha256'] == sha(raw)
        archive = guarded(Path(matches[0]['retained_path']))
    encoded = read(archive)
    assert (len(encoded), sha(encoded)) == (plan['compiled_archive_bytes'], plan['compiled_archive_sha256'])
    rows = plan['compiled']
    with tarfile.open(archive, 'r:gz') as tar:
        assert tar.getnames() == [row['archive_member'] for row in rows]
        for row in rows:
            item = tar.getmember(row['archive_member'])
            assert item.isfile() and (item.size, item.mode, item.uid, item.gid) == (
                row['bytes'], row['mode'], row['uid'], row['gid'])
            with tar.extractfile(item) as stream:
                payload = stream.read(32 * 1024**2 + 1)
            assert (len(payload), sha(payload)) == (row['bytes'], row['sha256'])
    files = [archive, stage / 'plan.json', E / (name + '-storage069.json')]
    directories = [stage, stage.parent, E, archive.parent, archive.parent.parent]
    for row in plan['complete_exports']:
        compressed = guarded(Path(row['gzip_path']))
        encoded = read(compressed)
        assert (len(encoded), sha(encoded)) == (row['gzip_bytes'], row['gzip_sha256'])
        with gzip.GzipFile(fileobj=io.BytesIO(encoded)) as stream:
            payload = stream.read(32 * 1024**2 + 1)
        assert (len(payload), sha(payload)) == (row['bytes'], row['sha256'])
        files.append(compressed)
        directories += [compressed.parent, compressed.parent.parent]
    # Current independent validation and barriers remediate the early068
    # retention gap without claiming that the earlier producer synced names.
    sync_retained(files, directories)
    return dict(work=name, compiled_files=len(rows), exports=len(plan['complete_exports']),
        plan_sha256=sha(raw), all_payloads_verified=True, names_synced_now=True)

def prior_retention():
    capacity = load(P / 'normalization-capacity069001/plan.json')
    archive = guarded(Path(capacity['archive']))
    assert sha(read(archive)) == capacity['archive_sha256']
    with tarfile.open(archive, 'r:xz') as tar:
        for row in capacity['files']:
            with tar.extractfile(row['archive_member']) as stream:
                payload = stream.read(32 * 1024**2 + 1)
            assert (len(payload), sha(payload)) == (row['bytes'], row['sha256'])
    assert len(capacity['files']) == 422
    relocation = load(P / 'test-executable-relocation069001/plan.json')
    original = load(P / 'tmp/test-executable-preservation-normalization069001/plan.json')
    indexed = {row['gzip_path']: row for row in original['rows']}
    for row in relocation['files']:
        encoded = read(guarded(Path(row['retained_path'])))
        assert (len(encoded), sha(encoded)) == (row['bytes'], row['sha256'])
        with gzip.GzipFile(fileobj=io.BytesIO(encoded)) as stream:
            payload = stream.read(32 * 1024**2 + 1)
        expected = indexed[row['original_path']]
        assert (len(payload), sha(payload)) == (expected['bytes'], expected['sha256'])
    assert len(relocation['files']) == 8
    failed = load(P / 'normalization-failed-exports069001/plan.json')
    assert failed['exit_code'] == -9 and failed['stop_reason'] == 'TemporaryGrowthLimit' and not failed['acceptance']
    for row in failed['rows']:
        encoded = read(guarded(Path(row['gzip_path'])))
        assert (len(encoded), sha(encoded)) == (row['gzip_bytes'], row['gzip_sha256'])
        with gzip.GzipFile(fileobj=io.BytesIO(encoded)) as stream:
            payload = stream.read(32 * 1024**2 + 1)
        assert (len(payload), sha(payload)) == (row['bytes'], row['sha256'])
    return [dict(kind='closed065-measurement', files=422, complete=True),
        dict(kind='closed-test-executables', files=8, complete=True),
        dict(kind='failed-benign-proof-exports', files=2, complete=True, acceptance=False)]


def derive():
    quality = load(E / 'current-native-quality-019.json')
    native = quality['files_manifest']
    nativeRows = verify(R, E, native)
    assert len(nativeRows) == 1631
    roots = load(F / 'inputs/normalization-roots069.json')
    plan = load(F / 'inputs/normalization-plan069.json')
    assert len(roots) == 11
    closed, proofs, stored = [], [], []
    for run, name, benign in [('normalization-proof069002', 'normalization069proof002', False),
                              ('normalization-benign069002', 'normalization069benign002', True)]:
        closed.append(closure(run, 0, native))
        work = guarded(P / 'registry-construction-checks' / name)
        subject = load(work / 'subject.json')
        out = guarded(Path(subject['check_output']))
        result = load(out / 'result.json')
        assert result['status'] == 'proved_for_declared_subject' and result['expected_roots'] == roots
        assert len(result['audit']) == 11 and result['export_policy']['declaration_count'] == 4533
        assert result['all_imported_constants_rechecked'] is False
        assert set(result['export_policy']['axioms']) <= {'Classical.choice', 'Quot.sound', 'propext'}
        labels = ['compile-kernel-replay', 'reuse-kernel-replay',
            *['lean-' + module.replace('.', '-') for module in plan['model_modules']],
            'lean-Audit', 'export-roots', 'fresh-kernel', 'fresh-kernel-wrong-proof']
        assert [row['label'] for row in result['commands']] == labels
        assert all(row['exit_code'] == (1 if row['label'] == 'fresh-kernel-wrong-proof' else 0)
                   for row in result['commands'])
        assert result['literal_replay_control']['rejection_exit_code'] == 1
        assert sha(complete_export(out / 'export-roots/stdout.txt')) == result['export_sha256']
        assert sha(complete_export(out / 'wrong-root-proof.jsonl')) == result['literal_replay_control']['wrong_proof_sha256']
        controller = read(work / 'controller.py')
        current = read(F / 'inputs/normalization_gate069.py')
        if controller != current:
            frame = load(P / 'normalization-gate-source069003/frame.json')
            assert sha(controller) == frame['before_sha256'] and sha(current) == frame['after_sha256']
            restored = current.decode()
            for change in reversed(frame['changes']):
                assert restored.count(change['after']) == 1
                restored = restored.replace(change['after'], change['before'], 1)
            assert restored.encode() == controller
        for row in subject['sources']:
            relative = row['module'].replace('.', '/') + '.lean'
            expected = read(F / 'model' / relative)
            if benign and row['module'] == 'Core038.NormalizationConsequencesChecks':
                expected += b'\n-- Benign changed source: all frozen expected roots must recheck.\n'
            actual = read(work / 'project' / relative)
            assert actual == expected and (len(actual), sha(actual)) == (row['bytes'], row['sha256'])
            assert result['source_sha256'][row['module']] == row['sha256']
        proofs.append(dict(run=run, work=name, roots=11, selected_declarations=4533,
            result_sha256=sha(read(out / 'result.json')), invalid_proof_rejected=True))
        stored.append(retention(name))
    controls = load(P / 'normalization-controls069004/result.json')
    assert controls['complete'] and len(controls['controls']) == len(CASES)
    for row, (case, module, required) in zip(controls['controls'], CASES, strict=True):
        assert (row['case'], row['module'], row['required_rejection'], row['exit_code'], row['stop_reason']) == (
            case, module, required, 1, None)
        closed.append(closure(row['run'], 1, native))
        work = guarded(P / 'registry-construction-checks' / row['work'])
        assert load(work / 'subject.json')['case'] == case
        assert read(work / 'roots.json') == read(F / 'inputs/normalization-roots069.json')
        stored.append(retention(row['work']))
    for i in range(1, 14):
        closed.append(closure(f'normalization-development069{i:03d}', 0 if i in [9, 13] else 1, native))
    for run, reason, name in [('normalization-proof069001', 'CacheGrowthLimit', 'normalization069proof001'),
        ('normalization-benign069001', 'TemporaryGrowthLimit', 'normalization069benign001')]:
        receipt = load(E / run / 'receipt.json'); after = load(E / (run + '-source-after.json'))
        assert receipt['exit_code'] == -9 and receipt['stop_reason'] == reason
        assert receipt['tree_empty'] and receipt['group_empty'] and not receipt['leftovers_killed'] and after['source_unchanged']
        closed.append(dict(run=run, exit_code=-9, stop_reason=reason, proof_acceptance=False))
        stored.append(retention(name))
    for run in ['normalization-control-some-type001', 'normalization-control-conversion-image001']:
        closed.append(closure(run, 1, native))
    refused = load(E / 'normalization-control-axiom-root001/receipt.json')
    refusedAfter = load(E / 'normalization-control-axiom-root001-source-after.json')
    assert refused['exit_code'] is None and refused['stop_reason'] == 'TemporaryGrowthLimit'
    assert refused['tree_empty'] and refused['group_empty'] and not refused['leftovers_killed'] and refusedAfter['source_unchanged']
    closed.append(dict(run='normalization-control-axiom-root001', exit_code=None, stop_reason='TemporaryGrowthLimit', proof_acceptance=False))
    return dict(format='core038.normalization-consequences-result069.v1', proofs=proofs,
        universal_expected_roots=10, concrete_nonvacuity_roots=1, controls=controls['controls'],
        closed_runs=closed, retention=stored, retained_capacity_payloads_revalidated=prior_retention(),
        native_quality='evidence/current-native-quality-019.json', current_native_inputs=len(nativeRows),
        scope='Five annotation consequences derived from the independent inference/conversion judgment and five typed normal-evaluation composition laws, plus one concrete nonvacuity case. Desired parent/fallback annotations are not premises. Proper-child representation remains explicit for some/valueOr/unwrap. Complete syntax induction, nominal/grid/fixed/exact cases, actual Rust P1-P8, full observations, latency/lifecycle and release remain open.',
        native_runtime_source_changed=False, t007_complete=False, whole_product_complete=False)

if __name__ == '__main__':
    mode = sys.argv[1]
    assert mode in ['write', 'check']
    result = derive()
    path = guarded(E / 'normalization-consequences-069.json')
    if mode == 'write':
        assert not path.exists()
        path.write_text(json.dumps(result, indent=2) + '\n')
        sync_retained([path], [path.parent])
    else:
        assert load(path) == result
    print(json.dumps(dict(mode=mode, roots=11, controls=5, current_native_inputs=1631,
        capacity_payloads_verified=True, t007_complete=False, whole_product_complete=False)))
