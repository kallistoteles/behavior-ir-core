"""Independently rederive068 proof/control retention and unchanged Native scope."""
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
from evaluation_operator_controls068 import CASES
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
    assert raw == read(E / (name + '-storage068.json'))
    plan = json.loads(raw)
    assert plan['work'] == name
    archive = guarded(Path(plan['compiled_archive']))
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
    files = [archive, stage / 'plan.json', E / (name + '-storage068.json')]
    directories = [stage, stage.parent, E]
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
    records = []
    stage = guarded(P / 'evaluation-compiled-preservation068001')
    plan = load(stage / 'plan.json')
    files = [stage / 'plan.json']
    for row in plan['rows']:
        path = guarded(Path(row['gzip_path']))
        encoded = read(path)
        assert (len(encoded), sha(encoded)) == (row['gzip_bytes'], row['gzip_sha256'])
        with gzip.GzipFile(fileobj=io.BytesIO(encoded)) as stream:
            payload = stream.read(32 * 1024**2 + 1)
        assert (len(payload), sha(payload)) == (row['bytes'], row['sha256'])
        files.append(path)
    sync_retained(files, [stage, stage.parent])
    records.append(dict(kind='development-compiled', files=len(plan['rows']), complete=True))
    private, public = P / 'prepared-replay-retention067001', E / 'prepared-replay-pilot-067'
    manifestRaw = read(private / 'manifest.json')
    assert manifestRaw == read(public / 'manifest.json')
    manifest = json.loads(manifestRaw)
    for archive in [private, public]:
        validate067(archive, manifest)
        sync_retained([archive / 'manifest.json', archive / 'inputs.tar.xz'], [archive, archive.parent])
    indexed = {row['path']: row for row in manifest['entries']}
    capacity = P / 'evaluation-capacity068001'
    removed = load(capacity / 'plan.json')
    assert removed['manifest_sha256'] == sha(manifestRaw)
    assert all(indexed[row['path']] == row for row in removed['files'])
    assert len(removed['files']) == 422
    sync_retained([capacity / 'plan.json', capacity / 'result.json'], [capacity, capacity.parent])
    parked = P / 'evaluation-baseline-capacity068001'
    baseline = load(parked / 'plan.json')
    assert baseline['manifest_sha256'] == sha(manifestRaw)
    assert indexed[baseline['file']['path']] == baseline['file']
    sync_retained([parked / 'plan.json', parked / 'park.json'], [parked, parked.parent])
    records += [dict(kind='candidate067-raw', files=422, complete_copies=2, complete=True),
        dict(kind='baseline065-executable', bytes=baseline['file']['bytes'], complete_copies=2,
             restoration_required_before_publication=True, complete=True)]
    return records

def derive():
    quality = load(E / 'current-native-quality-019.json')
    native = quality['files_manifest']
    nativeRows = verify(R, E, native)
    assert len(nativeRows) == 1631
    roots = load(F / 'inputs/evaluation-operator-roots068.json')
    plan = load(F / 'inputs/evaluation-operator-plan068.json')
    assert len(roots) == 30
    closed, proofs, stored = [], [], []
    for run, name, benign in [('evaluation-operator-proof001', 'operator068proof001', False),
                              ('evaluation-operator-benign001', 'operator068benign001', True)]:
        closed.append(closure(run, 0, native))
        work = guarded(P / 'registry-construction-checks' / name)
        subject = load(work / 'subject.json')
        out = guarded(Path(subject['check_output']))
        result = load(out / 'result.json')
        assert result['status'] == 'proved_for_declared_subject' and result['expected_roots'] == roots
        assert len(result['audit']) == 30 and result['export_policy']['declaration_count'] == 4409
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
        assert read(work / 'controller.py') == read(F / 'inputs/evaluation_operator_gate068.py')
        for row in subject['sources']:
            relative = row['module'].replace('.', '/') + '.lean'
            expected = read(F / 'model' / relative)
            if benign and row['module'] == 'Core038.EvaluationOperatorChecks':
                expected += b'\n-- Benign changed source; every frozen expected root must recheck.\n'
            actual = read(work / 'project' / relative)
            assert actual == expected and (len(actual), sha(actual)) == (row['bytes'], row['sha256'])
            assert result['source_sha256'][row['module']] == row['sha256']
        proofs.append(dict(run=run, work=name, roots=30, selected_declarations=4409,
            result_sha256=sha(read(out / 'result.json')), invalid_proof_rejected=True))
        stored.append(retention(name))
    controls = load(P / 'evaluation-operator-controls068001/result.json')
    assert controls['complete'] and len(controls['controls']) == len(CASES)
    for row, (case, module, required) in zip(controls['controls'], CASES, strict=True):
        assert (row['case'], row['module'], row['required_rejection'], row['exit_code'], row['stop_reason']) == (
            case, module, required, 1, None)
        closed.append(closure(row['run'], 1, native))
        work = guarded(P / 'registry-construction-checks' / row['work'])
        assert load(work / 'subject.json')['case'] == case
        assert read(work / 'roots.json') == read(F / 'inputs/evaluation-operator-roots068.json')
        stored.append(retention(row['work']))
    for i in range(1, 20):
        closed.append(closure(f'evaluation-operator-development{i:03d}', 0 if i in [6, 11, 13, 16, 19] else 1, native))
    closed += [closure('retention-io068-red001', 1, native), closure('retention-io068-green001', 0, native),
               closure('evaluation-capacity068001', 0, native)]
    assert 'FAILED (failures=2)' in read(E / 'retention-io068-red001/stderr.txt').decode()
    assert 'Ran 2 tests' in read(E / 'retention-io068-green001/stderr.txt').decode()
    return dict(format='core038.evaluation-operators-result068.v1', proofs=proofs,
        universal_expected_roots=20, concrete_exact_roots=10, controls=controls['controls'],
        closed_runs=closed, retention=stored, earlier_retention_revalidated_and_synced=prior_retention(),
        native_quality='evidence/current-native-quality-019.json', current_native_inputs=len(nativeRows),
        scope='Independent successful results for Boolean operators, checked integer/exact arithmetic, optional operations, derived environment/body composition, nominal wrap/unwrap/rescale, decimal conversion, enum migration and integer/exact sums/extrema. Annotation, representation/declaration-shape and child-preservation obligations remain explicit. Ten exact fixtures discriminate values, lazy fallback, errors, performed events, binding metadata, intermediate overflow and first-on-tie payload. This is not a complete normalized-typing/structural induction, decimal/fixed sum theorem, actual Rust relation, full observation encoding, P1-P8/Safety or production performance/lifecycle/release result.',
        native_runtime_source_changed=False, t007_complete=False, whole_product_complete=False)

if __name__ == '__main__':
    mode = sys.argv[1]
    assert mode in ['write', 'check']
    result = derive()
    path = guarded(E / 'evaluation-operators-068.json')
    if mode == 'write':
        assert not path.exists()
        path.write_text(json.dumps(result, indent=2) + '\n')
        sync_retained([path], [path.parent])
    else:
        assert load(path) == result
    print(json.dumps(dict(mode=mode, roots=30, controls=7, current_native_inputs=1631,
        prior_retention_payloads_verified_and_synced=True, t007_complete=False, whole_product_complete=False)))
