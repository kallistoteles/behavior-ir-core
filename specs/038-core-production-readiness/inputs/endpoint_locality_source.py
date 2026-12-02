"""Reversible actual-source timing probes for the remaining endpoint cost."""
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from source_manifest import verify
from phase_profile_logic import require_closed, check_inverse_frame, expected_variant_inputs, restore_payload

sha = lambda data: hashlib.sha256(data).hexdigest()
load = lambda path: json.loads(read(guarded(path)))
plan = load(F / 'inputs/endpoint-locality-diagnosis-001.json')
quality = load(F / plan['quality'])
work = guarded(P / 'endpoint-locality-source001')

def closed(name, codes):
    receipt = load(E / name / 'receipt.json')
    after = load(E / (name + '-source-after.json'))
    require_closed(receipt, after, codes)
    return receipt, after

def replace(path, raw, mode):
    path = guarded(path)
    temp = guarded(path.with_name(path.name + '.core038-locality-tmp'))
    with temp.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    temp.chmod(mode)
    os.replace(temp, path)

assert not guarded(P / 'active-tree.json').exists()
if sys.argv[1:] == ['apply']:
    closed('allocation-phase29-green003', {0})
    closed('endpoint-locality-base-build001', {0})
    closed('endpoint-locality-base-run001', {0})
    closed('endpoint-locality-budget-red001', {1})
    verify(R, E, quality['files_manifest'])
    originals, values, patches = {}, {}, []

    def value(path):
        if path not in values:
            originals[path] = read(R / path)
            values[path] = originals[path]
        return values[path]

    def entry(path, marker, statement):
        raw = value(path)
        marker = marker.encode()
        assert raw.count(marker) == 1, (path, marker)
        start = raw.index(marker)
        end = raw.index(b'{\n', start) + 2
        before = raw[start:end]
        after = before + statement.encode() + b'\n'
        assert raw.count(before) == 1
        values[path] = raw.replace(before, after, 1)
        patches.append({'path': path, 'before': before.decode(), 'after': after.decode()})

    core = 'crates/behavior-core/src/'
    store = 'crates/behavior-store/src/'
    timers = [
        (core + 'canonical.rs', 'pub fn decode_closed<', 'core.decode_closed'),
        (core + 'canonical.rs', 'pub fn to_canonical_string(', 'core.canonical_encode'),
        (core + 'canonical.rs', 'pub fn tagged_hash(', 'core.tagged_hash'),
        (core + 'serialize.rs', 'pub fn to_wire_json(', 'core.wire_encode'),
        (core + 'record.rs', '    pub fn from_json(', 'core.record_parse'),
        (core + 'invocation.rs', '    pub fn to_json_string(', 'core.invocation_encode'),
        (core + 'invocation.rs', 'pub fn invoke_resolved_prepared(', 'core.invoke_prepared'),
        (core + 'invocation.rs', 'fn invoke_resolved_version(', 'core.invocation_envelope'),
        (core + 'invocation.rs', 'fn reproduce_record_with_retained(', 'core.invocation_replay'),
        (core + 'eval/prepared.rs', '    pub(crate) fn evaluate_value(', 'core.evaluate_prepared'),
        (store + 'store.rs', '    fn versions_for(', 'store.versions_for'),
        (store + 'store.rs', '    pub fn current_history(', 'store.current_history'),
        (store + 'store.rs', '    pub(crate) fn history_with_head(', 'store.history_with_head'),
        (store + 'store.rs', '    fn retained_record_hash(', 'store.retained_record_hash'),
        (store + 'store.rs', '    fn snapshot_identity(', 'store.snapshot_identity'),
        (store + 'store.rs', '    fn validate_snapshot(', 'store.validate_snapshot'),
        (store + 'store.rs', '    fn validate_snapshot_full(', 'store.validate_snapshot_full'),
        (store + 'store.rs', '    fn bind_schema(', 'store.bind_schema'),
        (store + 'store.rs', '    fn invoke_mode(', 'store.invoke'),
        (store + 'store.rs', '    fn bundle_from_evaluation(', 'store.bundle_from_evaluation'),
        (store + 'store.rs', '    fn capture_invocation_provenance(', 'store.capture_provenance'),
        (store + 'store.rs', '    fn commit_impl(', 'store.commit'),
        (store + 'recovery.rs', '    fn capture_with(', 'store.recovery_capture'),
        (store + 'muhash.rs', '    pub fn insert(', 'muhash.insert'),
        (store + 'muhash.rs', '    pub fn remove(', 'muhash.remove'),
        (store + 'muhash.rs', '    pub fn state_id(', 'muhash.state_id'),
        (store + 'journal.rs', '    fn refresh(', 'journal.refresh'),
        (store + 'journal.rs', '    fn with_cache<', 'journal.with_cache'),
        (store + 'journal.rs', '    fn read_document<', 'journal.read_document'),
        (store + 'journal.rs', '    fn publish_document<', 'journal.publish_document'),
        (store + 'memory.rs', '    fn head(', 'memory.head'),
        (store + 'memory.rs', '    fn record(', 'memory.record'),
        (store + 'memory.rs', '    fn version_at(', 'memory.version_at'),
        (store + 'memory.rs', '    fn keys_at(', 'memory.keys_at'),
        (store + 'memory.rs', '    fn removed_at(', 'memory.removed_at'),
    ]
    for path, marker, label in timers:
        function = 'crate::canonical::core038_span' if path.startswith(core) else 'behavior_core::canonical::core038_span'
        entry(path, marker, '        let _core038_locality_span = ' + function + '("' + label + '", "");')
    for marker, stage in [('    pub fn prepare(', 'prepare'), ('    pub fn commit_with_recovery(', 'commit'), ('    pub fn deliver<W: Write>(', 'delivery')]:
        entry(store + 'store/session.rs', marker, '        let _core038_context = behavior_core::canonical::core038_context("' + stage + '");')
    suffix = b'\n' + read(F / 'inputs/phase_profile_probe.rs')
    values[core + 'canonical.rs'] += suffix
    check_inverse_frame(originals, values, patches, core + 'canonical.rs', suffix)
    work.mkdir(mode=0o700, exist_ok=False)
    guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
    rows = []
    for index, path in enumerate(sorted(values)):
        st = guarded(R / path).lstat()
        assert stat.S_ISREG(st.st_mode) and st.st_uid == os.getuid() and st.st_nlink == 1
        before, after = str(index) + '-before.rs', str(index) + '-after.rs'
        guarded(work / before).write_bytes(originals[path])
        guarded(work / after).write_bytes(values[path])
        rows.append({'path': path, 'mode': stat.S_IMODE(st.st_mode),
                     'before': {'snapshot': before, 'bytes': len(originals[path]), 'sha256': sha(originals[path])},
                     'after': {'snapshot': after, 'bytes': len(values[path]), 'sha256': sha(values[path])}})
    manifest = {'format': 'core038.endpoint-locality-source.v1', 'files': rows,
                'patches': patches, 'timers': timers, 'whole_file_inverse_frame_checked': True,
                'original_source_manifest': quality['files_manifest'],
                'plan_sha256': sha(read(F / 'inputs/endpoint-locality-diagnosis-001.json')),
                'controller_sha256': sha(read(Path(__file__))), 'probe_sha256': sha(suffix[1:]),
                'scope': 'Temporary instrumentation only; no product computation is replaced.'}
    guarded(work / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    guarded(E / 'endpoint-locality-source-001.json').write_bytes(read(work / 'manifest.json'))
    for row in rows:
        assert sha(read(R / row['path'])) == row['before']['sha256']
        replace(R / row['path'], values[row['path']], row['mode'])
    print(json.dumps({'instrumented_files': len(rows), 'timers': len(timers), 'exact_inverse_checked': True}))
elif len(sys.argv) == 3 and sys.argv[1] == 'restore':
    run = sys.argv[2]
    assert run.startswith('endpoint-locality-profile-build') and run.replace('-', '').isalnum()
    receipt, after = closed(run, {0, 1, 101})
    subject = load(E / (run + '-subject.json'))
    actual = verify(R, E, subject['files_manifest'])
    manifest = load(work / 'manifest.json')
    original = load(E / quality['files_manifest']['path'])
    assert actual == expected_variant_inputs(original, manifest['files'])
    for row in manifest['files']:
        path = guarded(R / row['path'])
        restore_payload(row, read(path), stat.S_IMODE(path.stat().st_mode), read(work / row['before']['snapshot']))
    for row in manifest['files']:
        replace(R / row['path'], read(work / row['before']['snapshot']), row['mode'])
    verify(R, E, quality['files_manifest'])
    result = {'format': 'core038.endpoint-locality-restoration.v1', 'after_run': run,
              'build_exit_code': receipt['exit_code'], 'restored_files': manifest['files'],
              'instrumented_source_manifest': subject['files_manifest'],
              'all_native_inputs_match_published': True, 'original_source_manifest': quality['files_manifest']}
    guarded(E / 'endpoint-locality-source-restored-001.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'restored_files': len(manifest['files']), 'all_native_inputs_match_published': True}))
else:
    raise ValueError('EndpointLocalitySourceMode')
