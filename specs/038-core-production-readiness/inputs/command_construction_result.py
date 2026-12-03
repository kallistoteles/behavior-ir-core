"""Rederive the command-phase result with explicit source and scope boundaries."""
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from phase_profile_logic import require_closed
from command_scalar_result import closure
from command_construction_controls import CASES
import command_construction_native as native
from command_variant_bridge import verify_variant
from endpoint_baseline import executable_digest

RUNS = {
    'allocation-phase35-red001': 1, 'allocation-phase35-green001': 0,
    'command-construction-smoke001': 1, 'command-construction-smoke002': 1,
    'command-construction-smoke003': 0, 'command-construction-proof001': 1,
    'command-type-diagnostic001': 1, 'command-type-diagnostic002': 0,
    'command-construction-proof004': 0, 'command-construction-native001': 1,
    'command-construction-native002': 0, 'command-construction-controls001': 0,
    'command-construction-controls002': 0, 'command-construction-controls003': 0,
    'command-construction-benign001': 0,
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(read(guarded(path)))


def complete_export(path):
    path = guarded(path)
    if path.exists():
        return read(path)
    compressed = guarded(Path(str(path) + '.gz'))
    with gzip.GzipFile(fileobj=io.BytesIO(read(compressed))) as stream:
        raw = stream.read(32 * 1024**2 + 1)
    assert len(raw) <= 32 * 1024**2
    return raw


def derive():
    closed = [closure(run, code) for run, code in RUNS.items()]
    roots = load(F / 'inputs/command-construction-roots.json')
    assert len(roots) == 31
    proofs = []
    for run, name, producer_name in [
        ('command-construction-proof004', 'command059proof004', 'typing-extractions/command058001'),
        ('command-construction-benign001', 'command059benign001', 'typing-translations/command058benign002'),
    ]:
        work, producer = P / 'command-construction-proofs' / name, P / producer_name
        result, subject = load(work / 'check/result.json'), load(work / 'subject.json')
        assert result['status'] == 'proved_for_declared_subject' and result['expected_roots'] == roots
        assert len(result['audit']) == 31 and result['export_policy']['declaration_count'] == 5822
        assert result['all_imported_constants_rechecked'] is False
        assert result['literal_replay_control']['rejection_exit_code'] == 1
        assert set(result['export_policy']['axioms']) == {'Classical.choice', 'Quot.sound', 'propext'}
        assert all(row['exit_code'] == (1 if row['label'] == 'fresh-kernel-wrong-proof' else 0)
                   for row in result['commands'])
        assert any(row['label'] == 'fresh-kernel' for row in result['commands'])
        assert sha(complete_export(work / 'check/export-roots/stdout.txt')) == result['export_sha256']
        assert sha(complete_export(work / 'check/wrong-root-proof.jsonl')) == result['literal_replay_control']['wrong_proof_sha256']
        assert sha(read(work / 'project/KernelLiteralReplay.lean')) == result['literal_replay_control']['source_sha256']
        assert sha(read(work / 'project/KernelLiteralReplay.c')) == result['literal_replay_control']['c_source_sha256']
        for row in subject['sources']:
            relative = row['module'].replace('.', '/') + '.lean'
            raw = read(work / 'project' / relative)
            assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
            assert result['source_sha256'][row['module']] == row['sha256']
            if row['module'] == 'BehaviorCore.TypesExternal':
                expected = read(F / 'model/TypingPrimitives/TypesExternal.lean')
            elif row['module'].startswith('BehaviorCore.'):
                expected = read(producer / 'generated' / (row['module'].split('.')[-1] + '.lean'))
            else:
                expected = read(F / 'model' / relative)
            assert raw == expected
        proofs.append(dict(run=run, work=name, roots=31, selected_declarations=5822,
                           result_sha256=sha(read(work / 'check/result.json')), invalid_proof_rejected=True))
    owner = load(P / 'typing-extractions/command058001/subject.json')['config']['owner']
    assert sha(read(R / owner['path'])) == owner['sha256']
    root, projection = verify_variant('command058benign001', 'benign')
    assert read(root / owner['path']) == read(P / 'typing-translations/command058benign002/owner.rs')
    controls = []
    for group in [1, 2, 3]:
        stage = P / ('command059controls' + f'{group:03d}')
        result = load(stage / 'result.json')
        assert result['complete'] and result['group'] == group
        assert read(stage / 'controller.py') == read(F / 'inputs/command_construction_controls.py')
        expected_cases = CASES[(group - 1) * 4:group * 4]
        assert len(result['controls']) == len(expected_cases)
        for row, (case, name, expected) in zip(result['controls'], expected_cases, strict=True):
            work = P / 'command-construction-proofs' / name
            assert (row['case'], row['work'], row['required_rejection'], row['exit_code']) == (case, name, expected, 1)
            assert load(work / 'subject.json')['case'] == case
            if group == 3:
                assert load(work / 'Core038.CommandConstructionScalar.command.json')['exit_code'] == 0
                assert load(work / 'Audit.command.json')['exit_code'] == 1
                assert expected in read(work / 'Audit.stdout.txt').decode()
                assert load(work / 'roots.json') == roots
            else:
                assert load(work / 'Core038.CommandConstruction.command.json')['exit_code'] == 1
                source = read(work / 'project/Core038/CommandConstruction.lean').decode().splitlines()
                start = next(i + 1 for i, line in enumerate(source) if line.startswith('theorem ' + expected + ' '))
                end = next((i + 1 for i, line in enumerate(source) if i + 1 > start and line.startswith('theorem ')), len(source) + 1)
                output = read(work / 'Core038.CommandConstruction.stdout.txt').decode()
                errors = [int(value) for value in re.findall(r'\.lean:(\d+):\d+: error(?:\([^)]*\))?:', output)]
                assert any(start <= line < end for line in errors)
                assert any(phrase in output for phrase in ['unsolved goals', 'Type mismatch', 'type mismatch', 'Tactic `rfl` failed', 'Tactic `decide` proved that the proposition'])
            controls.append(row)
    work = P / 'command-construction-native/command059native002'
    result = load(work / 'result.json')
    fixtures, models = native.fixtures(), load(work / 'model2.stdout.txt')
    assert read(work / 'controller.py') == read(F / 'inputs/command_construction_native.py')
    assert result['cases'] == len(fixtures) == len(models) == 56 and result['accepted'] == 26
    assert result['all_complete_native_admission_bytes_match'] and result['actual_model_two_pass_finite_sha256']
    for phase in [1, 2]:
        assert load(work / f'model{phase}.command.json')['exit_code'] == 0
        assert not read(work / f'model{phase}.stderr.txt')
    for i, ((label, wire), model, row) in enumerate(zip(fixtures, models, result['rows'], strict=True)):
        packet = work / f'{i:04d}'
        assert (row['index'], row['label']) == (i, label) and load(packet / 'request.json') == wire
        assert load(packet / 'result.json') == row
        for item in model['candidates']:
            if item['present']:
                assert bytes(item['digest']) == hashlib.sha256(bytes(item['message'])).digest()
                assert item['fields'] == sorted(item['source_fields'])
        if model['problems']:
            expected = dict(ok=False, errors=sorted(model['problems'], key=lambda e: (e['loc']['file'], e['loc']['line'], e['code'])), evaluation_order=[], items={})
        else:
            entries = native.information(wire)[1] + [(9, item['name'], bytes(item['digest'])) for item in model['items']]
            entries.sort(key=lambda entry: (entry[0], entry[1].encode()))
            body = native.text('0.8') + native.count(len(entries)) + b''.join(bytes([kind]) + native.text(key) + value for kind, key, value in entries)
            kinds = {1: 'enum', 2: 'nominal', 3: 'entity', 9: 'command'}
            expected = dict(ok=True, errors=[], evaluation_order=[], items={kinds[kind] + ':' + key: 'sha256:' + value.hex() for kind, key, value in entries}, behavior_version='sha256:' + hashlib.sha256(native.tagged('behavior.module.v2', body)).hexdigest())
        raw = json.dumps(expected, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
        assert read(packet / 'expected.json') == read(packet / 'stdout.txt') == raw
        assert not read(packet / 'stderr.txt') and row['exit_code'] == (2 if model['problems'] else 0)
        assert sha(raw) == row['stdout_sha256'] == row['expected_sha256']
    quality = load(F / 'evidence/current-native-quality-017.json')
    assert result['application'] in quality['compiled_applications']
    for app in quality['compiled_applications']:
        assert executable_digest(Path(app['path'])) == app['sha256']
    failures = []
    for run in ['command-construction-proof002', 'command-construction-proof003']:
        receipt_raw, after_raw = read(F / 'evidence' / run / 'receipt.json'), read(F / 'evidence' / (run + '-source-after.json'))
        receipt, after = json.loads(receipt_raw), json.loads(after_raw)
        assert receipt['exit_code'] == -9 and receipt['stop_reason'] == 'CacheGrowthLimit'
        assert receipt['tree_empty'] and receipt['group_empty'] and after['source_unchanged']
        failures.append(dict(run=run, exit_code=-9, stop_reason='CacheGrowthLimit', acceptance=False,
                             leftovers_killed=receipt['leftovers_killed'], receipt_sha256=sha(receipt_raw), source_after_sha256=sha(after_raw)))
    return dict(format='core038.command-construction-result.v1', proofs=proofs, closed_runs=closed,
        semantic_controls=controls[:8], audit_controls=controls[8:],
        native=dict(cases=56, accepted=26, complete_bytes_match=True, application=result['application'], result_sha256=sha(read(work / 'result.json'))),
        actual_scalar_source=owner, benign_native_source_files=len(projection['files']),
        retained_resource_failures=failures,
        other_retained_failures=dict(smoke001='Initial split/prefix/order/Except elaboration errors.', smoke002='Remaining total-order and Except reduction errors.', proof001='Expected-type lambda projection lacked an explicit Field binder; no proof acceptance.', diagnostic001='Actual and independently expected type expressions exposed unresolved lambda metavariables.', native001='Opaque DigestValid could not synthesize Decidable; ordinary evaluation refused the failed witness. Replaced only its witness proof with definitional simplification.', preparation='Cache-preparation and recorder-anchor failures remain separately recorded; no failed preparation authorizes a dependent operation.'),
        scope='Independent concrete command declaration phase with actual production-generated scalar-classifier composition. Original and benign actual Rust helper subjects pass the same31 expected roots and fresh selected-root dependency kernel checks. Complete native command-phase comparisons use a finite SHA256 lookup keyed by exact model-derived bytes, not native observed identities. The generic native hash, complete Rust constructor, wire/behavior/native memory/compiler/library/cfg and P1-P8/Safety correspondences remain open. No runtime speedup or product acceptance follows.',
        native_runtime_source_changed=False, whole_product_complete=False)


if __name__ == '__main__':
    mode = sys.argv[1]
    assert mode in ['write', 'check']
    result = derive()
    path = guarded(F / 'evidence/command-construction-001.json')
    if mode == 'write':
        assert not path.exists()
        path.write_text(json.dumps(result, indent=2) + '\n')
    else:
        assert load(path) == result
    print(json.dumps(dict(roots=31, fresh_subjects=2, semantic_controls=8, audit_controls=2,
                          native_cases=56, whole_product_complete=False)))
