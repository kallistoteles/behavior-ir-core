"""Derive the bounded whole-admission diagnostic; refuse proof/readiness promotion."""
import hashlib
import json
import os
from pathlib import Path
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded

mode = sys.argv[1]
assert len(sys.argv) == 2 and mode in ['write', 'check']
work = guarded(P / 'admission-feasibility072-result001')
if mode == 'write':
    work.mkdir(mode=0o700, exist_ok=False)
    with guarded(work / 'controller.py').open('xb') as output:
        output.write(read(Path(__file__))); output.flush(); os.fsync(output.fileno())
else:
    assert read(work / 'controller.py') == read(Path(__file__))
from phase_profile_logic import require_closed
from source_manifest import verify

sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(guarded(path)))
quality = load(F / 'evidence/current-native-quality-019.json')
assert len(verify(R, F / 'evidence', quality['files_manifest'])) == 1631
cases = [
    ('admission072-capture-red001', 1), ('admission072-capture-green001', 0),
    ('admission072-corelimit-red001', 1), ('admission072-corelimit-green001', 0),
    ('admission072-selfcapture-red001', 1), ('admission072-selfcapture-green001', 0),
    ('admission072-extract001', -9), ('admission072-extract002', 1),
    ('admission072-extract003', 1), ('admission072-constructor001', 1),
    ('admission072-baseline001', 0), ('admission072-library-restore001', 0),
]
closures = []
for run, code in cases:
    receipt_raw = read(F / 'evidence' / run / 'receipt.json')
    after_raw = read(F / 'evidence' / (run + '-source-after.json'))
    subject_raw = read(F / 'evidence' / (run + '-subject.json'))
    receipt, after, subject = map(json.loads, [receipt_raw, after_raw, subject_raw])
    if run == 'admission072-extract001':
        assert receipt['exit_code'] == -9 and receipt['stop_reason'] == 'RootFreeFloor'
        assert receipt['leftovers_killed'] is True
        assert receipt['tree_empty'] and receipt['group_empty'] and after['source_unchanged']
    else:
        require_closed(receipt, after, {code})
    assert subject['files_manifest'] == quality['files_manifest']
    ref = receipt['source_subject_ref']
    assert (len(subject_raw), sha(subject_raw)) == (ref['bytes'], ref['sha256'])
    for channel in ['stdout', 'stderr']:
        assert sha(read(F / 'evidence' / run / (channel + '.txt'))) == receipt[channel + '_sha256']
    closures.append(dict(run=run, exit_code=receipt['exit_code'], stop_reason=receipt['stop_reason'],
                         leftovers_killed=receipt['leftovers_killed'],
                         receipt_sha256=sha(receipt_raw), source_after_sha256=sha(after_raw),
                         subject_sha256=sha(subject_raw)))
assert 'FAILED (failures=3)' in read(F / 'evidence/admission072-capture-red001/stderr.txt').decode()
assert 'FAILED (failures=1)' in read(F / 'evidence/admission072-corelimit-red001/stderr.txt').decode()
assert 'FAILED (failures=1)' in read(F / 'evidence/admission072-selfcapture-red001/stderr.txt').decode()
assert 'Ran 6 tests' in read(F / 'evidence/admission072-selfcapture-green001/stderr.txt').decode()
assert read(P / 'setup-capture072/capture072selfgreen001/controller.py') == read(F / 'inputs/test_setup_capture072.py')
attempts = []
for run, name in [('admission072-extract001', 'admission072001'),
                  ('admission072-extract002', 'admission072002'),
                  ('admission072-extract003', 'admission072003'),
                  ('admission072-constructor001', 'constructor072001')]:
    root = guarded(P / 'typing-extractions' / name)
    subject = load(root / 'subject.json')
    assert subject['source_mode'] == 'production' and subject['projection'] is None
    owner = subject['config']['owner']
    assert read(root / 'types.rs') == read(R / owner['path'])
    raw = read(root / 'controller.py')
    expected = load(F / 'evidence' / ('admission072-controller-frame001.json' if name == 'admission072001' else 'admission072-corelimit-frame001.json'))
    assert sha(raw) == expected['next_sha256' if name == 'admission072001' else 'after_sha256']
    stderr = read(root / 'charon.stderr.txt').decode()
    assert 'memory allocation of 35136 bytes failed' in stderr
    assert not guarded(root / 'behavior_core.llbc').exists()
    if name != 'admission072001':
        result = load(root / 'result.json')
        assert not result['charon_succeeded'] and not result['aeneas_succeeded']
        assert len(result['commands']) == 1 and result['commands'][0]['exit_code'] == 101
        assert result['commands'][0]['timeout'] is False
        assert load(root / 'resource-limits.json')['core_bytes'] == [0, 0]
    attempts.append(dict(run=run, work=name, roots=subject['config']['roots'],
                         controller_sha256=sha(raw), config_sha256=subject['config_sha256'],
                         translated=False, proved=False))
baseline = guarded(P / 'typing-extractions/admission072baseline001')
old = guarded(P / 'typing-extractions/dispatch071001')
result = load(baseline / 'result.json')
assert result['charon_succeeded'] and result['aeneas_succeeded']
assert load(baseline / 'body-closure.json')['complete']
generated = []
for name in ['Types.lean', 'Funs.lean', 'BehaviorCore.lean', 'TypesExternal_Template.lean', 'FunsExternal_Template.lean']:
    raw = read(baseline / 'generated' / name)
    assert raw == read(old / 'generated' / name)
    generated.append(dict(path=name, bytes=len(raw), sha256=sha(raw)))
library = load(P / 'library-restoration072/library072restore001/result.json')
assert library['files'] == 3600 and library['payload_bytes'] == 201918398
assert library['fresh_lean_import_exit_code'] == 0 and len(library['controls']) == 3
assert library['newly_copied_payload_bytes'] == 0
assert read(P / 'library-restoration072/library072restore001/controller.py') == read(F / 'inputs/restore_library072.py')
assert sha(read(F / 'inputs/typing_extract.py')) == load(F / 'evidence/admission072-controller-frame001.json')['original_sha256']
for name in ['admission_extract072.py', 'test_setup_capture072.py', 'restore_library072.py', 'admission_result072.py']:
    compile(read(F / 'inputs' / name), name, 'exec')
value = dict(format='core038.complete-admission-feasibility072.v1', closures=closures,
             actual_native_source_manifest=quality['files_manifest'], native_inputs_rechecked=1631,
             attempts=attempts, positive_control_generated_sources=generated,
             positive_control_raw_ir_identical=read(baseline / 'behavior_core.llbc') == read(old / 'behavior_core.llbc'),
             complete_library_restoration=library,
             early_test_source_capture_scope=load(P / 'setup-capture072-test-frames001/scope.json'),
             implementation_changes='Analysis capture/resource/restoration only; native runtime unchanged.',
             conclusion='Pinned analysis acquires the old small source control but not the complete admission or Module constructor within8GiB. Removing explicit mutable specialization did not avoid failure. No claim identifies a specific transformation as the cause or proves a general lower bound.',
             whole_admission_p1='open', whole_product_complete=False,
             new_core_proof_roots=0, new_performance_acceptance=False,
             controller_sha256=sha(read(Path(__file__))))
path = guarded(F / 'evidence/admission-feasibility-072.json')
if mode == 'write':
    assert not path.exists(); path.write_text(json.dumps(value, indent=2) + '\n')
else:
    assert load(path) == value
print(json.dumps(dict(attempts=len(attempts), controls=6, generated_sources=len(generated),
                      restored_library_files=library['files'], whole_product_complete=False)))
