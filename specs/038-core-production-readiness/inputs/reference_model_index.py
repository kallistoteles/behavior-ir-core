"""Bind retained independent reference proofs and distinguish every failed attempt."""
import hashlib
import json
import sys
from pathlib import Path

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039/reference-model-checks')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from phase_profile_logic import require_closed
from source_manifest import verify

sha = lambda raw: hashlib.sha256(raw).hexdigest()
def load(path):
    return json.loads(read(guarded(path)))
def ref(path):
    raw = read(guarded(F / path))
    return {'path': path, 'bytes': len(raw), 'sha256': sha(raw)}

quality = load(E / 'current-native-quality-015.json')
verify(R, E, quality['files_manifest'])
manifest = load(E / 'reference-model-pilot-001/manifest.json')
archive = read(guarded(E / 'reference-model-pilot-001/inputs.tar.xz'))
assert len(archive) == manifest['archive_bytes'] and sha(archive) == manifest['archive_sha256']
assert manifest['controller_sha256'] == sha(read(guarded(F / 'inputs/reference_model_retain.py')))
assert len(manifest['closures']) == 13
closures = list(manifest['closures'])
run = 'reference-model-retain001'
rr = read(guarded(E / run / 'receipt.json'))
aa = read(guarded(E / (run + '-source-after.json')))
receipt, after = json.loads(rr), json.loads(aa)
require_closed(receipt, after, {0})
closures.append({'run': run, 'exit_code': 0, 'stop_reason': None,
    'leftovers_killed': False, 'wall_ns': receipt['wall_ns'],
    'receipt_sha256': sha(rr), 'source_after_sha256': sha(aa),
    'native_source_manifest': after['manifest']})
for row in closures:
    receipt_raw = read(guarded(E / row['run'] / 'receipt.json'))
    after_raw = read(guarded(E / (row['run'] + '-source-after.json')))
    assert sha(receipt_raw) == row['receipt_sha256'] and sha(after_raw) == row['source_after_sha256']
    assert all(row['native_source_manifest'][k] == quality['files_manifest'][k]
               for k in ['path', 'bytes', 'sha256'])
roots = load(F / 'inputs/reference-model-roots.json')
baseline = load(P / 'proof2/check/result.json')
benign = load(P / 'benign/check/result.json')
assert len(roots) == 15 and len(baseline['audit']) == len(benign['audit']) == 15
for result in [baseline, benign]:
    assert result['status'] == 'proved_for_declared_subject'
    assert result['kernel_scope'] == 'selected_expected_root_transitive_dependencies'
    assert not result['feature_complete'] and result['feature_native_status'] == 'unestablished'
    assert result['literal_replay_control']['rejection_exit_code'] == 1
for case in ['proof2', 'benign']:
    subject = load(P / case / 'subject.json')
    executed = read(guarded(P / case / 'controller.py'))
    assert subject['controller_sha256'] == sha(executed)
    current = read(guarded(F / 'inputs/reference_model_gate.py'))
    if case == 'proof2':
        old = b"  if case=='omit-incoming':text=replace_once(text,'edges.filter (fun edge => decide (edge.target = target))','edges.filter (fun edge => decide (edge.target = target) && false)')"
        new = b"  if case=='omit-incoming':text=replace_once(text,'(allEdges schema state).map (fun edges => edges.filter (fun edge => decide (edge.target = target)))','(allEdges schema state).map (fun edges => edges.filter (fun edge => decide (edge.target = target) && false))')"
        assert executed.count(old) == 1 and current.count(new) == 1
        assert executed.replace(old, new, 1) == current
    else:
        assert executed == current
    for row in subject['sources']:
        raw = read(guarded(P / case / 'project' / (row['module'].replace('.', '/') + '.lean')))
        assert len(raw) == row['bytes'] and sha(raw) == row['sha256']
        if case == 'proof2':
            assert raw == read(guarded(F / 'model' / (row['module'].replace('.', '/') + '.lean')))
assert read(guarded(F / 'model/Core038/ReferenceChecks.lean')).count(b'example :') == 19
result = {'format': 'core038.independent-reference-model-result.v1',
    'source_git_parent': '033ebb31d8f1af823e25ad50f227ebed33075906',
    'roots': roots, 'expected_roots': ref('inputs/reference-model-roots.json'),
    'plan': ref('inputs/reference-model-001.json'),
    'retention': ref('evidence/reference-model-pilot-001/manifest.json'),
    'native_quality': ref('evidence/current-native-quality-015.json'),
    'native_source_retention': ref('evidence/boundary-coverage-sources-001/index.json'),
    'cleanup': [ref('evidence/cleanup119-plan.json'), ref('evidence/cleanup119-manifest.json')],
    'checks': closures, 'universal_expected_roots': 15, 'closed_elaboration_examples': 19,
    'positive_fresh_kernel_checks': 2,
    'semantic_controls': ['wrong-target', 'omit-incoming', 'forget-used'],
    'audit_controls': ['wrong-root', 'axiom-root2'],
    'failed_attempts': {
        'red001': 'Expected missing-module/API failure before References.lean exists.',
        'green001': 'Four initial proof scripts leave Except bind/map goals; retained proof-development failure.',
        'proof001': 'Missing expected-root file; setup failure, not a proof rejection.',
        'axiom-root001': 'CacheGrowthLimit; supervisor kills remaining descendants, then confirms tree/group closure. Not evidence of axiom rejection.',
        'axiom-root002': 'After lossless closed-build sharing, independent audit rejects the injected transitive axiom with no resource stop or killed leftovers.'},
    'early_controller_limitation': manifest['early_controller_limitation'],
    'controller_version_frame': 'Baseline proof002 used the retained earlier driver. Its only difference from the current/benign driver is the unused omit-incoming mutation anchor, verified by exact replacement. Baseline model bytes equal the current model.',
    'index_initial_attempt': ref('evidence/reference-model-index-attempt001/observation.json'),
    'scope': manifest['scope'], 'native_correspondence': 'unestablished',
    'task_T007_complete': False, 'completed_tasks': 15, 'total_tasks': 37,
    'controller_sha256': sha(read(guarded(Path(__file__)))),
    'whole_product_complete': False}
out = guarded(E / 'reference-model-001.json')
assert not out.exists()
out.write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({'closed_runs': len(closures), 'expected_roots': 15,
    'closed_examples': 19, 'full_native_source_unchanged': True,
    'task_T007_complete': False, 'whole_product_complete': False}))
