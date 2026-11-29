"""Fixed32-slot Core036 architecture diagnostic; no acceptance or native proof."""
# ruff: noqa: E402
import json
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True
STARTED = time.monotonic_ns()
R = Path('/data/repos/behavior-ir-core-033')
E = R / 'experiments/transition-study036'
F = R / 'specs/036-core-transition-feasibility'
P = Path('/var/tmp/behavior-ir-core036-v2/w001')
N = Path('/var/tmp/behavior-ir-core036-evidence-v2/w001')
NAME = 'architecture-checkpoint-pilot-002'
BASE = N / 'bootstrap-runs' / NAME
OUT = P / 'tmp' / NAME
EXPECTED = {
    N / 'attempts/a0612/checkpoint.json': 'f9f7dfe238e955d95a4854cd42e49d4d14508e23c4ba5ded7557e2219ddc8130',
    N / 'attempts/a0612/child/receipt.json': '6e1872c65bfdf8813482a0ed39c4226261e191c6892d690bc22baa77ca0e8a66',
    P / 'native-builds/a0612/result.json': '0c4f0baa8bd7a00ecd6ccf8c43ea4f89b5d1aee8dbca5d47dcc555092d41cb89',
}
sys.path.insert(0, str(E))
from artifact_io import RootRegistry, digest, read, write_once
from controller_v2 import artifact_context_for, execution_control_paths, ref_for
from native_accessor_source_canary_v2 import guard_owned_path, _unlinked_parents
from recorder import V2Runner

def guarded(path):
    path = guard_owned_path(Path(path))
    _unlinked_parents(path)
    return path

def pilot_slots():
    slots = []
    for cell in ['D1', 'D2', 'D3', 'D5']:
        for mode, ordinal in [('timing', 1), ('timing', 2), ('timing', 3), ('diagnostic', 1)]:
            for role in (['R', 'GV'] if ordinal % 2 else ['GV', 'R']):
                slots.append(f'architecture-checkpoint-001-{cell}-{role}-{mode}-{ordinal}')
    return slots

def runtime_environment():
    environment = dict(read(guarded(P / 'native-builds/a0612/build-environment.json'))['environment'])
    environment['TMPDIR'] = str(OUT / 'runtime-tmp')
    environment['CORE036_INPUT_ROOTS_JSON'] = json.dumps({
        'pilot': str(OUT / 'inputs'), 'repository': str(R),
        'future_evidence': str(N), 'work': str(F / 'evidence/v2/w001'),
    })
    (OUT / 'runtime-tmp').mkdir()
    (OUT / 'samples').mkdir()
    return environment


def qualify_pilot(refs):
    for path, expected_sha in EXPECTED.items():
        if digest(guarded(path)) != expected_sha:
            raise ValueError('ArchitecturePilotActualClosedBytes')
    attempt = guarded(N / 'attempts/a0612')
    RootRegistry({'attempt': attempt}).verify_closed('attempt')
    cp = read(attempt / 'checkpoint.json')
    receipt = read(attempt / 'child/receipt.json', limit=32 * 1024**2)
    result = read(guarded(P / 'native-builds/a0612/result.json'))
    if (cp['stage_outcome'] != 'succeeded' or cp['source_validation_error'] is not None
            or receipt['exit_code'] != 0 or receipt['stop_reason'] is not None
            or not receipt['tree_empty'] or not receipt['group_empty']
            or receipt['final_storage_inventory_error'] is not None
            or receipt['final_incremental_storage_bytes']
            != receipt['final_resource_observation']['growth_apparent_unique_inode_bytes']
            or cp['source_subject_ref'] != receipt['source_subject_ref']
            or cp['source_subject_ref'] != result['source_subject_ref']
            or result['control_scope'] != 'architecture-checkpoint-001'
            or result['cargo_exit_code'] != 0
            or any(value != 0 for value in result['development_results'].values())
            or any(value != 0 for value in result['scoped_quality'].values())):
        raise ValueError('ArchitecturePilotUnqualifiedNative')
    from native_completion_v2 import checked_command
    import re
    for name in result['development_results']:
        folder = guarded(P / 'native-builds/a0612' / name)
        checked_command(folder)
        summaries = re.findall(r'test result: ok\. (\d+) passed; 0 failed;', (folder / 'stdout.txt').read_text())
        if not summaries or any(int(count) == 0 for count in summaries):
            raise ValueError('ArchitecturePilotEmptyControlSelection')
    if set(result['built_executables']) != {'R', 'GV', 'B', 'oracle'}:
        raise ValueError('ArchitecturePilotActualRoles')
    for executable in result['built_executables'].values():
        path = guarded(executable['path'])
        if (not path.is_relative_to(P / 'native-builds/a0612/retained')
                or path.stat().st_size != executable['bytes'] or digest(path) != executable['sha256']):
            raise ValueError('ArchitecturePilotExecutableIdentity')
    return cp, result


def pilot_child():
    import copy
    import hashlib
    import subprocess
    refs, _ = artifact_context_for('w001')
    intent = read(guarded(BASE / 'intent.json'))
    for reference in intent['bindings']:
        refs.verify(reference)
    cp, native = qualify_pilot(refs)
    OUT.mkdir(parents=True, exist_ok=False)
    inputs = OUT / 'inputs'
    inputs.mkdir()
    environment = runtime_environment()
    commands = []

    def put(name, value):
        path = guarded(inputs / name)
        write_once(path, value)
        if path.stat().st_size > 16 * 1024**2:
            raise ValueError('ArchitecturePilotGeneratedDocumentBound')
        raw = path.read_bytes()
        return {'root_id': 'pilot', 'path': name, 'bytes': len(raw),
                'sha256': hashlib.sha256(raw).hexdigest()}

    def command(name, argv):
        path = guarded(OUT / 'commands' / name)
        path.mkdir(parents=True)
        started = time.monotonic_ns()
        with (path / 'stdout.txt').open('xb') as stdout, (path / 'stderr.txt').open('xb') as stderr:
            completed = subprocess.run(argv, cwd=OUT, env=environment, stdout=stdout,
                                       stderr=stderr, check=False, timeout=900)
        result = {'argv': argv, 'actual_exit': completed.returncode,
                  'elapsed_ns': time.monotonic_ns() - started,
                  'stdout_sha256': digest(path / 'stdout.txt'),
                  'stderr_sha256': digest(path / 'stderr.txt')}
        write_once(path / 'result.json', result)
        commands.append({'name': name, **result})
        if completed.returncode != 0:
            raise ValueError('ArchitecturePilotActualCommandFailed:' + name)
        return result

    cells = [('D1', 2, 8), ('D2', 64, 8), ('D3', 256, 8), ('D5', 2, 128)]
    oracle = native['built_executables']['oracle']['path']
    legacy_ref = put('legacy-input.json', {
        'format': 'core035.oracle-input.v1',
        'cases': ['growth-' + cell for cell, _, _ in cells]})
    legacy = OUT / 'legacy-original'
    command('original-genesis', [oracle, 'prepare', '--input',
            str(inputs / legacy_ref['path']), '--out', str(legacy)])
    policy = {
        'ownership': [
            {'id': 'parents', 'entity': 'Parent', 'writers': {'phase': ['stop', 'reopen']},
             'creators': ['create_parent'], 'removers': ['remove_parent']},
            {'id': 'children', 'entity': 'Child', 'writers': {'phase': ['activate', 'finish'], 'owner': []},
             'creators': ['create_child'], 'removers': ['remove_child']}],
        'dependencies': [{'id': 'relation', 'parent': 'Parent', 'child': 'Child',
                          'owner_field': 'owner', 'parent_state': 'phase', 'child_state': 'phase',
                          'prohibited': ['Abandoned', 'Gone'], 'terminal': ['Terminal'],
                          'ownership': ['parents', 'children']}]}
    policy_ref = put('policy.json', policy)
    context_ref = put('context.json', {})
    metadata_ref = put('metadata.json', {
        'commit_time': '2026-10-18T00:00:00Z', 'evidence': None, 'at': None})
    def operation(action):
        binding = {'c': {'entity': 'Child', 'id': 'c0000'}}
        if action == 'activate':
            binding['p'] = {'entity': 'Parent', 'id': 'p0000'}
        request_ref = put(action + '.json', {
            'format': 'behavior.invocation.v1', 'capability': action,
            'bindings': binding, 'input': {}, 'context': {}})
        return {'request_ref': request_ref, 'context_ref': context_ref, 'metadata_ref': metadata_ref}
    finish = operation('finish')
    activate = operation('activate')
    specification = cp['specification_ref']
    common = {
        'work_id': 'w001', 'specification_ref': specification,
        'source_subject_ref': cp['source_subject_ref'], 'inputs': [specification],
        'product_adoption': 'unactivated',
        'outcome': {'operational': 'declared', 'acceptance': 'blocked'},
        'reason': 'Predeclared unaccepted architecture checkpoint diagnostic; no product latency quantile or native correspondence claim',
        'blocking_ref': specification}
    prepared = {}
    workloads = {}
    for cell, population, history in cells:
        original_case = read(guarded(legacy / ('growth-' + cell + '.json')), limit=32 * 1024**2)
        module_ref = put(cell + '-module.json', original_case['module'])
        initial = {'parents': {}, 'children': {}}
        for index in range(population // 2):
            parent_id, child_id = f'p{index:04}', f'c{index:04}'
            initial['parents'][parent_id] = 'Open'
            initial['children'][child_id] = {'owner': parent_id, 'phase': 'Active'}
        state = copy.deepcopy(initial)
        prefix, prefix_facts = [], []
        for index in range(history):
            phase = 'Terminal' if index % 2 == 0 else 'Active'
            prefix.append(finish if index % 2 == 0 else activate)
            state['children']['c0000']['phase'] = phase
            prefix_facts.append({'allowed': True, 'position': index + 1,
                                 'post_state': copy.deepcopy(state)})
        state['children']['c0000']['phase'] = 'Terminal'
        facts_ref = put(cell + '-facts.json', {
            'initial': initial, 'prefix': prefix_facts,
            'steps': [{'allowed': True, 'position': history + index + 1,
                       'post_state': copy.deepcopy(state)} for index in range(2)]})
        basis_ref = put(cell + '-basis.json', {
            'genesis': original_case['parent_packet']['creation']['genesis'], 'prefix': prefix})
        workload = {
            **common, 'format': 'core036.workload.v2', 'record_id': 'architecture-pilot-' + cell,
            'module_ref': module_ref, 'policy_ref': policy_ref, 'basis_ref': basis_ref,
            'expected_facts_ref': facts_ref, 'N': population, 'H': history,
            'requests': [finish, finish]}
        workload_ref = put(cell + '-workload.json', workload)
        destination = inputs / (cell + '-prepared')
        command('prepare-' + cell, [oracle, 'prepare', '--input',
                str(inputs / workload_ref['path']), '--out', str(destination)])
        manifest = destination / 'manifest.json'
        prepared[cell] = {'root_id': 'pilot', 'path': str(manifest.relative_to(inputs)),
                          'bytes': manifest.stat().st_size, 'sha256': digest(manifest)}
        workloads[cell] = workload
    rows = []
    for cell, population, history in cells:
        for mode, ordinal in [('timing', 1), ('timing', 2), ('timing', 3), ('diagnostic', 1)]:
            roles = ['R', 'GV'] if ordinal % 2 else ['GV', 'R']
            for role in roles:
                sample = f'architecture-checkpoint-001-{cell}-{role}-{mode}-{ordinal}'
                case = {'case_id': workloads[cell]['record_id'], 'kind': 'session',
                        'N': population, 'H': history, 'requests': [finish, finish]}
                request_ref = put(sample + '.json', {
                    **common, 'format': 'core036.request.v2', 'record_id': sample,
                    'inputs': [prepared[cell]], 'mode': mode,
                    'endpoint': 'legacy_full_delivery', 'cases': [case]})
                destination = OUT / 'samples' / sample
                performed = command(sample, [native['built_executables'][role]['path'],
                                    'execute', '--input', str(inputs / request_ref['path']),
                                    '--out', str(destination)])
                summary = read(guarded(destination / 'summary.json'), limit=16 * 1024**2)
                if summary['role'] != role or len(summary['cases']) != 1:
                    raise ValueError('ArchitecturePilotRoleOrCase')
                session = summary['cases'][0]['session']
                if summary['cases'][0]['views_active'] != (role == 'GV'):
                    raise ValueError('ArchitecturePilotViewMechanism')
                if session['completed_operations'] != 2:
                    raise ValueError('ArchitecturePilotIncompleteSession')
                for operation in session['operations']:
                    actual_counter = operation['delivery']['underlying_write_calls']
                    if (type(actual_counter) is int) != (mode == 'diagnostic'):
                        raise ValueError('ArchitecturePilotDiagnosticSeparation')
                comparisons = []
                for index in range(2):
                    name = f'observation-{index:03}.json'
                    actual = guarded(destination / 'case-000' / name)
                    expected = guarded(inputs / (cell + '-prepared') / name)
                    if actual.stat().st_size != expected.stat().st_size or digest(actual) != digest(expected):
                        raise ValueError('ArchitecturePilotCompleteBytesMismatch')
                    comparisons.append({'bytes': actual.stat().st_size, 'sha256': digest(actual)})
                if session['original_audit']['original_property_outcomes']['status'] != 'Valid':
                    raise ValueError('ArchitecturePilotOriginalAuditFailed')
                if role == 'GV' and session['original_audit']['maintained_views_equal_full_reconstruction'] is not True:
                    raise ValueError('ArchitecturePilotViewAuditFailed')
                offsets = session['offsets']
                acquisition_ns = offsets['acquisition_end'] - offsets['session_start']
                pair_ns = offsets['last_output_end'] - offsets['acquisition_end']
                if acquisition_ns < 0 or pair_ns < sum(row['complete_ns'] for row in session['operations']):
                    raise ValueError('ArchitecturePilotEnclosingClockRelation')
                rows.append({'sample_id': sample, 'cell': cell, 'N': population, 'H': history,
                             'role': role, 'mode': mode, 'ordinal': ordinal,
                             'controller_process_ns': performed['elapsed_ns'],
                             'fresh_state_acquisition_ns': acquisition_ns,
                             'fresh_worker_establishment_ns': offsets['acquisition_end'],
                             'direct_two_operation_ns': pair_ns,
                             'observations': comparisons, 'session': session,
                             'acceptance': 'unaccepted_engineering_diagnostic',
                             'native_proof': 'unestablished'})
                write_once(OUT / 'rows' / (sample + '.json'), rows[-1])
    if [row['sample_id'] for row in rows] != intent['pilot_slots']:
        raise ValueError('ArchitecturePilotPredeclaredSlots')
    qualify_pilot(refs)
    write_once(OUT / 'result.json', {
        'format': 'core036.architecture-checkpoint-pilot.v1',
        'compiled_source_subject_ref': cp['source_subject_ref'],
        'rows': rows, 'commands': commands, 'slots_completed': len(rows),
        'primary_acceptance_slots_filled': 0, 'p95_established': False,
        'native_proof': 'unestablished', 'feature_complete': False,
        'resources': 'Original native consumer capacity profile and one supervised process tree; complete final resource receipt separate',
        'endpoint': 'legacy_full_delivery with fresh process/program/state acquisition; process wall separate from session/direct operation costs'})
    return 0

def parent():
    refs, store = artifact_context_for('w001')
    if guarded(P / 'active-tree.json').exists():
        raise ValueError('ArchitecturePilotExistingTree')
    cp, _ = qualify_pilot(refs)
    profile_path = guarded(F / 'inputs/v2/profiles/native-consumer-capacity-001.json')
    profile = read(profile_path)
    baseline = read(guarded(P / 'bootstrap/architecture-checkpoint-pilot-001/receipt.json'), limit=32 * 1024**2)
    if baseline['exit_code'] != 1 or baseline['stop_reason'] is not None or not baseline['tree_empty'] or not baseline['group_empty']:
        raise ValueError('ArchitecturePilotClosedRepairBaseline')
    usage = baseline['final_resource_observation']['growth_apparent_unique_inode_bytes']
    if profile['limits']['temporary_bytes'] - usage['temporary'] < 448 * 1024**2:
        raise ValueError('ArchitecturePilotTemporaryHeadroom')
    sources = [Path(__file__), profile_path, *sorted(E.glob('*.py')), *sorted(E.glob('*.json')),
               *EXPECTED, P / 'native-builds/a0612/build-environment.json',
               F / 'research-notes/architecture-checkpoint-001/native-controls.md',
               P / 'bootstrap/architecture-checkpoint-pilot-001/receipt.json',
               N / 'bootstrap-runs/architecture-checkpoint-pilot-001/result.json']
    bindings = [ref_for(guarded(path), refs) for path in sources]
    BASE.mkdir(parents=True, exist_ok=False)
    from frozen_source_reuse_v2 import FrozenSourceWriter
    anchors = FrozenSourceWriter(refs, 'w001', root_id='future_evidence').anchors
    rows = []
    for reference in bindings:
        snapshot = anchors.get((reference['bytes'], reference['sha256']))
        # Reuse an already verified raw snapshot from cache retention. The
        #18.4MB receipt stays outside the4MiB frozen-source ingestion workflow.
        prior = guarded(N / 'bootstrap-runs/architecture-checkpoint-compiler-cache-001/sources' / reference['sha256'])
        if snapshot is None and prior.exists():
            if prior.stat().st_size != reference['bytes'] or digest(prior) != reference['sha256']:
                raise ValueError('ArchitecturePilotPriorSnapshotChanged')
            snapshot = ref_for(prior, refs)
        if snapshot is None:
            saved = BASE / 'sources' / reference['sha256']
            if not saved.exists():
                write_once(saved, refs.verify(reference).read_bytes())
            snapshot = ref_for(saved, refs)
        refs.verify(snapshot)
        rows.append({'logical_ref': reference, 'snapshot_ref': snapshot})
    write_once(BASE / 'source-index.json', {
        'format': 'core036.architecture-pilot-source.v1', 'files': rows})
    write_once(BASE / 'intent.json', {
        'bindings': bindings, 'pilot_slots': pilot_slots(),
        'compiled_source_subject_ref': cp['source_subject_ref'],
        'endpoint': 'legacy_full_delivery',
        'resource_scope': 'Unchanged native consumer capacity profile, one supervised process tree; existing aggregate temporary/cache/artifact caps enforced',
        'acceptance': 'unaccepted_engineering_diagnostic',
        'primary_slots_filled': 0, 'p95_established': False, 'feature_complete': False})
    python = read(guarded(E / 'native-environment-inputs-v2.json'))['tools']['python']
    if digest(guarded(python['path'])) != python['sha256']:
        raise ValueError('ArchitecturePilotPythonIdentity')
    argv = [python['path'], str(Path(__file__)), '--child']
    source_ref = ref_for(BASE / 'source-index.json', refs)
    write_once(BASE / 'declaration.json', {
        'stage': 'NATIVE', 'profile': profile, 'argv': argv, 'wall_seconds': 5400,
        'start_monotonic_ns': STARTED, 'source_subject_ref': source_ref,
        'scope': 'Fixed predeclared32-slot architecture diagnostic; not product/primary/native proof acceptance'})
    runner = V2Runner(profile, started_ns=STARTED,
                      control_paths=[*execution_control_paths(), N], artifact_store=store)
    receipt = runner.run(argv, P / 'bootstrap' / NAME, wall_seconds=5400,
                         child_kind='extended', source_subject_ref=source_ref,
                         env={'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONPATH': str(E)})
    for reference in bindings:
        refs.verify(reference)
    qualify_pilot(refs)
    result_path = guarded(OUT / 'result.json')
    write_once(BASE / 'result.json', {
        'receipt_ref': ref_for(P / 'bootstrap' / NAME / 'receipt.json', refs),
        'pilot_result_ref': ref_for(result_path, refs) if result_path.exists() else None,
        'actual_exit': receipt['exit_code'], 'stop_reason': receipt['stop_reason'],
        'tree_empty': receipt['tree_empty'], 'group_empty': receipt['group_empty'],
        'all_source_bytes_equal_after': True, 'feature_complete': False})
    print(json.dumps({key: receipt[key] for key in [
        'exit_code', 'stop_reason', 'tree_empty', 'group_empty',
        'final_storage_inventory_error', 'final_resource_observation']}))
    print(guarded(P / 'bootstrap' / NAME / 'stderr.txt').read_text()[-3000:])

if __name__ == '__main__':
    if sys.argv[1:] == ['--child']:
        raise SystemExit(pilot_child())
    if len(sys.argv) != 1:
        raise ValueError('ArchitecturePilotArguments')
    parent()
