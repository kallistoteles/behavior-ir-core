"""Reconstruct the full public079 packet, then check original products and sources.

This checks retained evidence; it does not independently execute Core or establish
the remaining native mathematical correspondence or release requirements.
"""
import copy
import gzip
import hashlib
import io
import json
import math
from pathlib import Path
import re
import sys
import tarfile

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from source_manifest import verify
from phase_profile_logic import require_closed
from retention_io068 import sync_retained

sha = lambda raw: hashlib.sha256(raw).hexdigest()
canonical = lambda value: json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)
CASES = ['smoke', 'n2-h8', 'n256-h8', 'n2-h128', 'n256-h128']
PRODUCTS = {'invocation', 'bundle', 'commit_arguments', 'transition_record',
            'before_history', 'after_history', 'post_state', 'original_property_outcomes'}
HOOKS = [str(F.relative_to(R) / 'inputs' / name) for name in
         ['run_guarded079.py', 'run.py', 'supervisor_capture079.py',
          'guarded_process079.py', 'guarded_storage079.py']]
HOOKS += ['experiments/kernel037/runner.py', 'experiments/transition-study036/recorder.py']


def need(condition, code):
    if not condition:
        raise ValueError(code)


def integer(value):
    need(type(value) is int and value >= 0, 'NonnegativeIntegerRequired')
    return value


def product(value):
    need(set(value) == PRODUCTS, 'CompleteOriginalProductsRequired')
    need(value['transition_record'] == value['commit_arguments']['record'], 'CommitRecordMismatch')
    need(value['original_property_outcomes'] == {'status': 'Valid'}, 'OriginalSafetyMismatch')
    return dict(before=integer(value['before_history']['position']),
                after=integer(value['after_history']['position']),
                phase=value['post_state']['children']['c0000']['phase'])


def supervisor(frame, values):
    rows = frame['files']
    need([row['path'] for row in rows] == HOOKS, 'CompleteSupervisorSourcesRequired')
    need(len({row['copy'] for row in rows}) == 7, 'DuplicateSupervisorCopy')
    for row in rows:
        raw = values[row['copy']]
        need((len(raw), sha(raw)) == (integer(row['bytes']), row['sha256']), 'SupervisorSourceMismatch')


def closure(receipt, after):
    require_closed(receipt, after, {0})


def decode(root, result):
    index = json.loads(read(root / 'index.json'))
    compressed = read(root / 'manifest.json.gz')
    need(sha(compressed) == index['manifest_gzip_sha256'], 'ManifestTransportMismatch')
    with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as stream:
        raw = stream.read(32 * 1024**2 + 1)
    need(len(raw) <= 32 * 1024**2, 'ManifestLimit')
    manifest = json.loads(raw)
    need(index['format'] == manifest['format'] == 'core038.complete-products-retention.v1', 'PacketFormat')
    need(result['format'] == 'core038.complete-original-endpoint.v1', 'ResultFormat')
    need(result['whole_product_complete'] is False and result['complete_workload_harness'] is False, 'ScopeChanged')
    archive = read(root / 'inputs.tar.xz')
    need((len(archive), sha(archive)) == (integer(index['archive_bytes']), index['archive_sha256']), 'ArchiveMismatch')
    need((index['archive_bytes'], index['archive_sha256']) == (manifest['archive_bytes'], manifest['archive_sha256']), 'ArchiveManifestMismatch')
    files = {row['name']: row for row in manifest['files']}
    members = {row['payload']: row for row in manifest['members']}
    need(len(files) == len(manifest['files']) == integer(index['files']), 'FileIndexMismatch')
    need(len(members) == len(manifest['members']) == integer(index['members']), 'MemberIndexMismatch')
    need(sum(integer(row['bytes']) for row in members.values()) <= 512 * 1024**2, 'RawPacketLimit')
    aliases = {}
    for row in files.values():
        need(row['payload'] in members and row['encoding'] in ['raw', 'gzip-level1-mtime0'], 'PayloadAliasMismatch')
        need(row['payload'] == row['payload_sha256'] + '.payload', 'PayloadNameMismatch')
        aliases.setdefault(row['payload'], []).append(row)
    need(set(aliases) == set(members), 'UnreferencedPayload')
    seen = set()
    values = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode='r|xz') as tar:
        for member in tar:
            need(member.isfile() and re.fullmatch('[0-9a-f]{64}\\.payload', member.name), 'UnsafeMember')
            need(member.name in members and member.name not in seen and member.size <= 32 * 1024**2, 'UnexpectedMember')
            data = tar.extractfile(member).read(32 * 1024**2 + 1)
            expected = members[member.name]
            need((len(data), sha(data)) == (integer(expected['bytes']), expected['sha256']), 'MemberBytesMismatch')
            for row in aliases[member.name]:
                original = gzip.compress(data, compresslevel=1, mtime=0) if row['encoding'] == 'gzip-level1-mtime0' else data
                need((len(original), sha(original)) == (integer(row['original_bytes']), row['original_sha256']), 'OriginalRoundtripMismatch')
                need((len(data), sha(data)) == (integer(row['payload_bytes']), row['payload_sha256']), 'AliasBytesMismatch')
                values[row['name']] = data
            seen.add(member.name)
    need(seen == set(members), 'MissingMember')
    need(canonical(json.loads(values['result.json'])) == canonical(result), 'PublishedResultArchiveMismatch')
    return files, values, len(seen)


def validate(files, values, result):
    load = lambda name: json.loads(values[name])
    need([c['case'] for c in result['cohorts']] == CASES, 'CompleteCohortSetRequired')
    facts = {name: product(load(name)) for name in files if name.startswith('roots/') and '/observations/' in name}
    pairs = measured = warmups = 0
    for cohort in result['cohorts']:
        case = cohort['case']
        native = load('roots/' + case + '/result.json')
        rows = cohort['all_samples']
        need(canonical(native['all_samples']) == canonical(rows), 'CohortSampleArchiveMismatch')
        need(canonical(native) == canonical(load('project/cell-' + case + '.result.json')['native_result']), 'ProjectResultArchiveMismatch')
        need(canonical(load('roots/' + case + '/restart-result.json')) == canonical(cohort['restart']), 'RestartArchiveMismatch')
        for field in ['population', 'initial_history', 'warmup', 'sample_count', 'establishment_ns', 'history_acquisition_ns', 'amortization']:
            need(canonical(native[field]) == canonical(cohort[field]), 'CohortFieldArchiveMismatch:' + field)
        count = integer(cohort['sample_count'])
        warmup = integer(cohort['warmup'])
        need((count, warmup) == ((2, 0) if case == 'smoke' else (128, 8)), 'FrozenSampleCountsChanged')
        need(len(rows) == count + warmup, 'SampleCountMismatch')
        need(canonical(native['samples']) == canonical(rows[warmup:]), 'MeasuredSampleSelectionMismatch')
        for offset, row in enumerate(rows):
            need(integer(row['index']) == offset and integer(row['position']) == cohort['initial_history'] + offset + 1, 'SampleOrderMismatch')
            for key, value in row.items():
                if key.endswith('_ns'):
                    integer(value)
            a = f'roots/{case}/observations/actual-{offset:04}.json.gz'
            b = f'roots/{case}/observations/reference-{offset:04}.json.gz'
            need(values[a] == values[b], 'OriginalObservationMismatch')
            need(files[a]['payload_sha256'] == files[b]['payload_sha256'] == row['all_eight_sha256'], 'ObservationIdentityMismatch')
            need(files[a]['payload_bytes'] == integer(row['all_eight_bytes']), 'ObservationLengthMismatch')
            need(facts[a] == facts[b] == dict(before=row['position'] - 1, after=row['position'], phase='Terminal' if offset % 2 == 0 else 'Active'), 'OriginalLifecycleMismatch')
            need(row['product_plus_audit_ns'] == row['complete_ns'] + row['audit_ns'], 'TimedAuditMismatch')
            need(row['exact_reply_history_record_support'] is True, 'IncompleteProduct')
            pairs += 1
        for key, prefix in [('complete_ns', 'product'), ('product_plus_audit_ns', 'product_plus_timed_audit')]:
            times = sorted(row[key] for row in rows[warmup:])
            for q in [50, 95]:
                need(integer(cohort[f'{prefix}_p{q}_ns']) == times[math.ceil(count * q / 100) - 1], 'QuantileMismatch')
        for q, limit in [(50, 50_000_000), (95, 100_000_000)]:
            need(cohort[f'p{q}_target_met'] is (cohort[f'product_p{q}_ns'] <= limit), 'TargetMismatch')
        restart = cohort['restart']
        need(restart['exact_original_response'] is True and restart['no_append'] is True, 'RestartNotExact')
        need(restart['history'] == native['final_history'] and restart['history']['position'] == cohort['initial_history'] + len(rows), 'RestartHistoryMismatch')
        if case != 'smoke':
            measured += count
            warmups += warmup
    need((pairs, measured, warmups) == (546, 512, 32), 'AggregateCountsMismatch')
    for key, expected in [('exact_complete_observation_pairs', pairs), ('measured_operations', measured), ('recorded_warmups', warmups), ('exact_restarts_without_append', 5)]:
        need(integer(result[key]) == expected, 'AggregateFieldMismatch:' + key)
    need(result['all_cells_meet_product_targets'] is all(c['product_p50_ns'] <= 50_000_000 and c['product_p95_ns'] <= 100_000_000 for c in result['cohorts'] if c['case'] != 'smoke'), 'AggregateTargetMismatch')
    expected_runs = ['candidate079-endpoint-prepare001', 'candidate079-endpoint-build001']
    expected_runs += ['candidate079-' + mode + '-' + case for case in CASES for mode in ['cell', 'restart', 'compare']]
    need([row['run'] for row in result['closures']] == expected_runs, 'CompleteRunSetRequired')
    for row in result['closures']:
        run = row['run']
        raw = values['runs/' + run + '/receipt.json']
        after_raw = values['runs/' + run + '-source-after.json']
        receipt, after = json.loads(raw), json.loads(after_raw)
        closure(receipt, after)
        need((sha(raw), sha(after_raw)) == (row['receipt_sha256'], row['source_after_sha256']), 'ClosureIdentityMismatch')
        subject_raw = values['runs/' + run + '-subject.json']
        subject = json.loads(subject_raw)
        need((len(subject_raw), sha(subject_raw)) == (receipt['source_subject_ref']['bytes'], receipt['source_subject_ref']['sha256']), 'SubjectIdentityMismatch')
        need(subject['files_manifest'] == result['native_source_manifest'], 'NativeSubjectMismatch')
        need(after['manifest'] == {k: v for k, v in result['native_source_manifest'].items() if k != 'root_id'}, 'AfterManifestMismatch')
        frame_raw = values['supervisor/' + run + '/index.json']
        frame = json.loads(frame_raw)
        need((len(frame_raw), sha(frame_raw)) == (subject['supervisor_frame']['bytes'], subject['supervisor_frame']['sha256']), 'SupervisorFrameIdentityMismatch')
        supervisor(frame, {r['copy']: values['supervisor/' + run + '/' + r['copy']] for r in frame['files']})
    subject_raw = values['project/subject.json']
    subject = json.loads(subject_raw)
    need(sha(subject_raw) == result['build_subject_sha256'], 'BuildSubjectMismatch')
    need(subject['native_source_manifest'] == result['native_source_manifest'], 'BuildNativeMismatch')
    need(subject['model_source_commit'] == result['model_source_commit'] == '8c0849fb82343ddf5a4dd99b5070ee985f8ebff0', 'ModelCommitMismatch')
    need(sha(values['inputs/performance079.json']) == subject['workload_sha256'] == result['workload_sha256'], 'WorkloadMismatch')
    for row in subject['sources']:
        raw = values['project/' + row['path']]
        need((len(raw), sha(raw)) == (row['bytes'], row['sha256']), 'HarnessSourceMismatch')
    models = subject['unchanged_external_model_sources']
    need(len(models) == result['exact_model_source_files'] == 120 and len({r['path'] for r in models}) == 120, 'CompleteModelSourcesRequired')
    for row in models:
        raw = values['models/' + row['path'].split('8c0849f/', 1)[1]]
        need((len(raw), sha(raw)) == (row['bytes'], row['sha256']), 'ModelSourceMismatch')
    return dict(full_original_pairs=pairs, measured_operations=measured, warmups=warmups,
                exact_restarts=5, closed_runs=len(expected_runs), model_source_files=len(models))


def controls(files, values, result, stage):
    outcomes = []
    sample = json.loads(values['roots/smoke/observations/actual-0000.json.gz'])
    receipt = json.loads(values['runs/candidate079-cell-smoke/receipt.json'])
    after = json.loads(values['runs/candidate079-cell-smoke-source-after.json'])
    frame = json.loads(values['supervisor/candidate079-cell-smoke/index.json'])
    hook_values = {row['copy']: values['supervisor/candidate079-cell-smoke/' + row['copy']] for row in frame['files']}

    def rejected(name, value, fn, expected):
        raw = (json.dumps(value, indent=2) + '\n').encode()
        path = guarded(stage / (name + '.json'))
        path.write_bytes(raw)
        try:
            fn()
        except ValueError as error:
            need(str(error) == expected, 'WrongControlRejection:' + name)
            outcomes.append(dict(name=name, fixture_sha256=sha(raw), rejection=str(error)))
        else:
            raise ValueError('ControlAccepted:' + name)

    omitted = copy.deepcopy(sample)
    del omitted['invocation']
    rejected('missing-product', omitted, lambda: product(omitted), 'CompleteOriginalProductsRequired')
    changed = copy.deepcopy(sample)
    changed['transition_record'] = {}
    rejected('changed-commit-product', changed, lambda: product(changed), 'CommitRecordMismatch')
    boolean = copy.deepcopy(sample)
    boolean['before_history']['position'] = False
    rejected('boolean-history-position', boolean, lambda: product(boolean), 'NonnegativeIntegerRequired')
    failed = dict(receipt, exit_code=False)
    rejected('boolean-worker-exit', failed, lambda: closure(failed, after), 'PhaseProfileUnclosed')
    stale = dict(after, source_unchanged=False)
    rejected('changed-native-source', stale, lambda: closure(receipt, stale), 'PhaseProfileUnclosed')
    changed_hooks = dict(hook_values)
    changed_hooks[frame['files'][0]['copy']] += b'\n# changed control\n'
    rejected('changed-supervisor-source', dict(frame=frame, source=changed_hooks[frame['files'][0]['copy']].decode()),
             lambda: supervisor(frame, changed_hooks), 'SupervisorSourceMismatch')
    missing_frame = dict(frame, files=frame['files'][:-1])
    rejected('missing-supervisor-source', missing_frame, lambda: supervisor(missing_frame, hook_values), 'CompleteSupervisorSourcesRequired')
    # The unmodified controls use the same checked values, not constructed stand-ins.
    product(sample)
    closure(receipt, after)
    supervisor(frame, hook_values)
    return outcomes


def main():
    stage = guarded(P / 'candidate-public-check079001')
    stage.mkdir(mode=0o700, exist_ok=False)
    source = read(Path(__file__))
    guarded(stage / 'controller.py').write_bytes(source)
    result = json.loads(read(E / 'complete-original-endpoint-079.json'))
    files, values, members = decode(guarded(E / 'complete-original-endpoint-079'), result)
    facts = validate(files, values, result)
    negative = controls(files, values, result, stage)
    verify(R, E, result['native_source_manifest'])
    report = dict(format='core038.complete-original-public-validation079.v1', **facts,
                  archive_members=members, reconstructed_files=len(files),
                  controller_sha256=sha(source), rejection_controls=negative,
                  public_only_payload_reconstruction=True, native_source_unchanged=True,
                  complete_workload_harness=False, whole_product_complete=False,
                  scope='Public packet bytes and retained result/source frames rechecked; no independent Core execution, native theorem or release reproduction.')
    target = guarded(E / 'complete-original-public-validation-079.json')
    with target.open('x') as stream:
        stream.write(json.dumps(report, indent=2) + '\n')
    sync_retained([target, stage / 'controller.py'] + [stage / (r['name'] + '.json') for r in negative], [stage, E])
    print(json.dumps(report))


if __name__ == '__main__':
    main()
