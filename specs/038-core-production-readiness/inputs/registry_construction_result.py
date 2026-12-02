"""Rederive registry evidence; keep model, native and product claims separate."""
import hashlib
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
from registry_construction_controls import CASES
from registry_construction_native import fixtures

RUNS = {**{'registry-construction-smoke' + f'{i:03d}': 1 if i < 5 else 0 for i in range(1, 6)},
        'registry-construction-proof001': 0, 'registry-construction-benign002': 0,
        'registry-construction-native001': 0, 'registry-construction-controls001g1': 0,
        'registry-construction-controls001g2': 1, 'registry-construction-controls002g2': 0,
        'registry-construction-controls002g3': 0}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(read(guarded(path)))


def closure(run, code):
    raw = read(F / 'evidence' / run / 'receipt.json')
    after_raw = read(F / 'evidence' / (run + '-source-after.json'))
    receipt, after = json.loads(raw), json.loads(after_raw)
    require_closed(receipt, after, {code})
    assert sha(read(F / 'evidence' / (run + '-subject.json'))) == receipt['source_subject_ref']['sha256']
    for channel in ['stdout', 'stderr']:
        assert sha(read(F / 'evidence' / run / (channel + '.txt'))) == receipt[channel + '_sha256']
    return dict(run=run, exit_code=code, receipt_sha256=sha(raw), source_after_sha256=sha(after_raw))


def derive():
    closed = [closure(run, code) for run, code in RUNS.items()]
    roots = load(F / 'inputs/registry-construction-roots.json')
    assert len(roots) == 20
    proofs = []
    for run, name, benign in [('registry-construction-proof001', 'registry057proof001', False),
                              ('registry-construction-benign002', 'registry057benign002', True)]:
        work = P / 'registry-construction-checks' / name
        result = load(work / 'check/result.json')
        assert result['status'] == 'proved_for_declared_subject' and result['expected_roots'] == roots
        assert len(result['audit']) == 20 and result['export_policy']['declaration_count'] == 3157
        assert result['all_imported_constants_rechecked'] is False
        assert result['literal_replay_control']['rejection_exit_code'] == 1
        for module, digest in result['source_sha256'].items():
            path = module.replace('.', '/') + '.lean'
            raw, expected = read(work / 'project' / path), read(F / 'model' / path)
            if benign and module == 'Core038.RegistryConstruction':
                expected += b'\n-- Benign registry source change; recheck every original expected root.\n'
            assert raw == expected and sha(raw) == digest
        proofs.append(dict(run=run, work=name, roots=20, selected_declarations=3157,
                           result_sha256=sha(read(work / 'check/result.json')), invalid_proof_rejected=True))
    controls = []
    groups = [(1, 1, 'registry057controls001a'), (2, 2, 'registry057controls002b'), (3, 2, 'registry057controls002c')]
    for group, version, stage in groups:
        result = load(P / stage / 'result.json')
        assert result['complete'] and result['group'] == group
        selected = CASES[(group - 1) * 3:group * 3]
        assert len(result['controls']) == len(selected)
        for row, (case, base, expected) in zip(result['controls'], selected, strict=True):
            assert row['case'] == case and row['work'] == base[:-3] + f'{version:03d}'
            assert row['exit_code'] == 1 and row['required_rejection'] == expected
            work = P / 'registry-construction-checks' / row['work']
            subject = load(work / 'subject.json')
            assert subject['case'] == case and subject['controller_sha256'] == sha(read(work / 'controller.py'))
            for source in subject['sources']:
                path = source['module'].replace('.', '/') + '.lean'
                raw = read(work / 'project' / path)
                assert (len(raw), sha(raw)) == (source['bytes'], source['sha256'])
                assert (raw != read(F / 'model' / path)) == (source['module'] == 'Core038.RegistryConstruction')
            if case in ['weak-root', 'axiom-root']:
                assert load(work / 'Core038.RegistryConstruction.command.json')['exit_code'] == 0
                assert load(work / 'Audit.command.json')['exit_code'] == 1
                assert expected in read(work / 'Audit.stdout.txt').decode()
                assert load(work / 'roots.json') == roots
            else:
                assert load(work / 'Core038.RegistryConstruction.command.json')['exit_code'] == 1
                lines = read(work / 'project/Core038/RegistryConstruction.lean').decode().splitlines()
                start = next(i + 1 for i, line in enumerate(lines) if line.startswith('theorem ' + expected + ' '))
                end = next((i + 1 for i, line in enumerate(lines) if i + 1 > start and line.startswith('theorem ')), len(lines) + 1)
                output = read(work / 'Core038.RegistryConstruction.stdout.txt').decode()
                errors = [int(n) for n in re.findall(r'\.lean:(\d+):\d+: error(?:\([^)]*\))?:', output)]
                assert any(start <= n < end for n in errors)
                assert any(text in output for text in ['unsolved goals', 'Type mismatch', 'type mismatch',
                    'Tactic `rfl` failed', 'Tactic `decide` proved that the proposition'])
            controls.append(dict(case=case, work=row['work'], rejection=row['rejection'], required=expected,
                                 completed_group_run=f'registry-construction-controls{version:03d}g{group}'))
    assert len({row['case'] for row in controls}) == 8
    native_work = P / 'registry-construction-native/registry057native001'
    native = load(native_work / 'result.json')
    assert native['declaration_messages'] == 70 and native['native_cases'] == len(native['rows']) == 140
    assert native['complete_native_admission_bytes_match']
    assert read(native_work / 'controller.py') == read(F / 'inputs/registry_construction_native.py')
    messages_raw = read(native_work / 'model.stdout.txt')
    assert sha(messages_raw) == native['model_messages_sha256']
    assert load(native_work / 'model.command.json')['exit_code'] == 0
    assert read(native_work / 'model.stderr.txt') == b''
    messages = json.loads(messages_raw)
    for index, (case, message) in enumerate(zip(fixtures(), messages, strict=True)):
        assert message['index'] == index and message['clean'] is True
        digest = hashlib.sha256(bytes(message['message'])).digest()
        name = case['name'].encode()
        item = bytes([1 if case['kind'] == 'enum' else 2]) + len(name).to_bytes(4, 'big') + name + digest
        for offset, version in enumerate(['0.7', '0.8']):
            packet = native_work / f'{index:03d}-{version}'
            actual, expected = read(packet / 'stdout.txt'), read(packet / 'expected.json')
            assert actual == expected and read(packet / 'stderr.txt') == b''
            output, request = json.loads(actual), load(packet / 'request.json')
            assert request['ir_version'] == version
            assert output['items'] == {case['kind'] + ':' + case['name']: 'sha256:' + digest.hex()}
            body = (1).to_bytes(4, 'big') + item
            tag = b'behavior.module.v1'
            if version == '0.8':
                tag, body = b'behavior.module.v2', (3).to_bytes(4, 'big') + b'0.8' + body
            assert output['behavior_version'] == 'sha256:' + hashlib.sha256(tag + b'\x00' + body).hexdigest()
            row = native['rows'][index * 2 + offset]
            assert (row['index'], row['version'], row['stdout_sha256'], row['message_sha256']) == (index, version, sha(actual), digest.hex())
    failed = load(F / 'evidence/registry-construction-benign001/receipt.json')
    after = load(F / 'evidence/registry-construction-benign001-source-after.json')
    assert failed['exit_code'] == -9 and failed['stop_reason'] == 'CacheGrowthLimit'
    assert failed['tree_empty'] and failed['group_empty'] and after['source_unchanged']
    partial = load(P / 'registry057controls001b/result.json')
    assert partial['complete'] is False and len(partial['controls']) == 2
    return dict(format='core038.registry-construction-result.v1', proofs=proofs, controls=controls, closed_runs=closed,
        native=dict(run='registry-construction-native001', declaration_messages=70, cases=140,
                    complete_admission_bytes_match=True, hashes_from_actual_model_messages=True,
                    result_sha256=sha(read(native_work / 'result.json'))),
        retained_failures=dict(smoke001='Shadowed membership names rejected.',
            smoke002='Untyped fold binder and schema wrapper heartbeat exhaustion.',
            smoke003_smoke004='Schema wrapper heartbeat exhaustion; explicit projection equation fixes elaboration without raised limits.',
            benign001=dict(exit_code=-9, stop_reason='CacheGrowthLimit', leftovers_killed=failed['leftovers_killed'], acceptance=False),
            controls001g2='Actual permission-bit theorem rejected by decide; initial diagnostic whitelist did not recognize the false-proposition message. Entire group rerun.',
            cache_preservation002_prepare='No eligible single-link release libraries; failed before mutation. Corrected explicit owned metadata/library policy retained.'),
        model_sha256=sha(read(F / 'model/Core038/RegistryConstruction.lean')),
        scope='Twenty universal laws compose declaration validation into name-bound registries, resolution and concrete entity/schema construction. The byte hasher is an explicit 32-byte-output parameter: correct native SHA256 instantiation is not proved. Actual Lean byte encodings plus standard Python SHA256 match 140 complete native admission outputs. Full command/behavior admission, evaluation safety, Rust/library/compiler correspondence, P1-P8/Safety, original observations, performance/lifecycle and independent release remain open.',
        native_source_changed=False, whole_product_complete=False)


if __name__ == '__main__':
    mode = sys.argv[1]
    assert mode in ['write', 'check']
    result = derive()
    path = guarded(F / 'evidence/registry-construction-001.json')
    if mode == 'write':
        assert not path.exists()
        path.write_text(json.dumps(result, indent=2) + '\n')
    else:
        assert load(path) == result
    print(json.dumps(dict(roots=20, fresh_subjects=2, controls=8, native_cases=140, whole_product_complete=False)))
