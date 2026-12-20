"""Verify migration, changed-program continuation, and cold delivery receipts."""

import argparse
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tarfile
import tempfile

SOURCE = {'commit': '42003d56d72d38ef83177634b52a956372626cd4',
          'tree': '919aa091db78e3a2331f121c0ccd27f77c0e8010'}
CLI = 'behavior-0.16.0-x86_64-linux-musl'
CLI_SHA = '98c4982c45909e67a53729183a385c644bc72a8403168a778dafde8e3878bb25'
EXCLUDED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json', 'protected-source'}
MODES = ('before-publication', 'after-publication')
CELLS = [(mode, count, 2) for count in (1, 8, 32, 128) for mode in MODES] + [
    (mode, 8, 256) for mode in MODES
]
FAILURES = ('injected partial delivery write', 'injected final flush failure')


def binding(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def load(path):
    return json.loads(path.read_bytes())


def extract(archive, manifest, directory):
    seen = set()
    with tarfile.open(archive, 'r:xz') as packed:
        for member in packed:
            name = Path(member.name)
            assert member.isfile() and not name.is_absolute() and '..' not in name.parts
            assert not EXCLUDED.intersection(name.parts) and member.name not in seen
            assert member.name in manifest['files']
            assert member.size == manifest['files'][member.name]['bytes'] <= 2 * 1024**2
            raw = packed.extractfile(member).read()
            assert binding(raw) == manifest['files'][member.name]
            seen.add(member.name)
            path = directory / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
    assert seen == manifest['files'].keys()


def state_ref(history):
    return {key: history[key] for key in ('state', 'position')}


def positions(run, cell):
    assert [run['mode'], run['prefix_count'], run['population']] == list(cell)
    mode, count, _ = cell
    observed = mode == 'after-publication'
    origin, parent, migration, head = (run[name] for name in ('origin', 'parent', 'migration_history', 'head'))
    assert [row['position'] for row in (origin, parent, migration, head)] == [0, count, count + 1, count + 2]
    assert all(row['store'] == origin['store'] for row in (origin, parent, migration, head))
    assert origin['record'] == origin['store']
    assert migration['state'] == parent['state'] and migration['record'] != parent['record']
    assert head['state'] != migration['state']
    assert run['already'] is observed
    assert run['after_fault'] == (migration if observed else parent)
    assert (run['timings_ns']['retry'] is None) is observed
    error = ('injected lost acknowledgment after Journal publication' if observed
             else 'injected refusal before Journal compare-and-set')
    assert run['fault'] == 'BACKEND_ERROR: ' + error
    assert run['old_prepared']['parent'] == parent
    assert run['old_refusal']['code'] == 'SESSION_HISTORY_MOVED'
    assert run['exact_metadata_refusal'] == 'SESSION_PROGRAM_MISMATCH'
    assert run['same_schema_invalid_behavior'].startswith('BUNDLE_INVALID: STATE_INVALID: ')
    assert 'constraint `at_least_two_hundred` is violated' in run['same_schema_invalid_behavior']
    assert run['source_schema'] != run['target_schema']
    assert run['source_behavior'] != run['target_behavior'] != run['same_schema_alternate_program']
    assert run['changed_policy_refusal'] == 'SESSION_HISTORY_MISMATCH'
    changed = run['changed_policy_origin']
    assert changed['state'] == origin['state'] and changed['store'] != origin['store']
    assert changed['position'] == 0 and changed['record'] == changed['store']
    return [origin, *(row['history'] for row in run['prefix']), migration, head]


def command_items(run):
    records = run['commands']
    assert records['after'] == run['origin'] and records['complete']
    assert records['next_after'] == records['observed_head'] == run['head']
    first, second = records['items']
    for index, item in enumerate((first, second)):
        assert item['history_position'] == run['head']['position']
        assert item['commit_record_hash'] == run['head']['record'] and item['store'] == run['origin']['store']
        assert item['multiplicity_index'] == index and item['intent']['payload'] == {'value': 1000}
    assert first['intent'] == second['intent']
    assert first['command_occurrence_id'] != second['command_occurrence_id']
    alternate = json.loads(run['same_schema_alternate_response'])
    target = json.loads(run['target_response'])
    assert alternate['schema'] == target['schema'] == run['target_schema']
    assert alternate['behavior_version'] == run['same_schema_alternate_program']
    assert target['behavior_version'] == run['target_behavior']
    legacy = alternate['outcome']['record']
    actual = target['outcome']['record']
    assert legacy['result'] == actual['result'] == 'ALLOW'
    assert 'commands' not in legacy
    assert actual['commands']['intents'] == [first['intent'], second['intent']]


def delivery_check(raw, expected):
    assert raw == expected


def inventory(path):
    files = {}
    for file in sorted(path.iterdir()):
        assert file.is_file() and not file.is_symlink()
        files[file.name] = binding(file.read_bytes())
    return files


def inspect_cell(folder, cell):
    original_path = folder / 'work/case'
    run = load(original_path / 'result.json')
    recovery = load(original_path / 'recovery.json')
    histories = positions(run, cell)
    command_items(run)
    origin, migration, head = histories[0], histories[-2], histories[-1]
    assert len(run['prefix']) == cell[1] and len(histories) == cell[1] + 3
    assert run['prefix'][-1]['history'] == run['parent']
    journal = original_path / 'journal'
    other = original_path / 'changed-policy'
    sealed = load(folder / 'journal-inventory.json')
    assert sealed['before'] == sealed['after'] == inventory(journal)
    assert sealed['changed_policy_before'] == sealed['changed_policy_after'] == inventory(other)
    assert sealed['original'] == binding((original_path / 'result.json').read_bytes())
    assert sealed['recovery'] == binding((original_path / 'recovery.json').read_bytes())
    files = {f'journal-{index:020}.json' for index in range(len(histories))}
    assert sealed['before'].keys() == files | {'writer.lock', 'operation-old-program.json',
                                               'operation-schema-transition.json', 'operation-target-action.json'}
    assert sealed['changed_policy_before'].keys() == {'writer.lock', 'journal-00000000000000000000.json'}
    for phase in ('exercise', 'restart'):
        receipt = load(folder / (phase + '-receipt.json'))
        assert receipt['exit'] == 0 and receipt['stop'] is None
        for kind in ('stdout', 'stderr'):
            assert receipt[kind] == binding((folder / f'{phase}.{kind}').read_bytes())

    genesis = load(journal / 'journal-00000000000000000000.json')
    changed = load(other / 'journal-00000000000000000000.json')
    assert genesis['head']['state_ref'] == changed['head']['state_ref'] == state_ref(origin)
    assert genesis['head']['last_record'] == origin['record']
    assert changed['head']['last_record'] == run['changed_policy_origin']['record']
    normal_policy = genesis['genesis']['evidence_policy']
    assert normal_policy['require'] == 'none'
    assert changed['genesis'] == (genesis['genesis'] | {'evidence_policy': normal_policy | {'require': 'commit_authorization'}})
    for position, history in enumerate(histories[1:], start=1):
        assert history['position'] == position
        entry = load(journal / f'journal-{position:020}.json')
        previous = histories[position - 1]
        record = entry['record']
        assert entry['head']['last_record'] == history['record'] and entry['head']['state_ref'] == state_ref(history)
        assert record['position'] == position and record['previous_record'] == previous['record']
        assert record['committed_on'] == record['evaluated_against'] == state_ref(previous)
        assert record['result_state'] == state_ref(history)
        if position < migration['position']:
            assert record['kind'] == 'action' and 'schema' not in entry['head']
            reply = json.loads(run['prefix'][position - 1]['response'])['outcome']['record']
            assert record['bundle']['record'] == reply and reply['result'] == 'ALLOW'
            assert 'commands' not in reply
        elif position == migration['position']:
            assert record['kind'] == 'migration' and record == run['migration_event']
            assert record['new_versions'] == []
            assert entry['head']['schema']['hash'] == run['target_schema']
            assert entry['head']['schema']['since'] == position
            assert entry['head']['schema']['migration_record'] == migration['record']
            assert record['migration']['source'] == run['source_schema']
        else:
            assert record['kind'] == 'action' and record == run['target_event']
            assert record['bundle']['record'] == json.loads(run['target_response'])['outcome']['record']
            assert [version['value'] for version in record['new_versions']] == [{'id': 'c1', 'value': 1000}]

    support = load(journal / 'operation-schema-transition.json')
    obsolete = load(journal / 'operation-old-program.json')
    target = load(journal / 'operation-target-action.json')
    assert support['binding'] == run['original_support_binding']
    assert support['parent'] == obsolete['parent'] == run['parent']
    assert support['observation'] == run['response']
    assert support['candidate'] == run['migration_event']['migration']['candidate']
    assert support['operation_id'] == 'schema-transition' and obsolete['operation_id'] == 'old-program'
    assert json.loads(support['source_program'])['ir_version'] == '0.4'
    assert json.loads(support['target_program'])['ir_version'] == '0.8'
    assert obsolete['observation'] == run['old_prepared']['response']
    assert target['observation'] == run['target_response'] and target['parent'] == migration
    assert target['operation_id'] == 'target-action'
    observation = json.loads(run['response'])
    expected_entities = [{'entity': 'Counter', 'id': f'c{index}', 'migrated': False,
                          'value': {'id': f'c{index}', 'value': cell[1] if index == 1 else 0}}
                         for index in range(1, cell[2] + 1)]
    assert observation['result'] == 'MIGRATED'
    assert observation['entities'] == sorted(expected_entities, key=lambda row: row['id'])
    assert observation['report'] == run['migration_event']['migration']['report']

    assert recovery['migration_history'] == migration and recovery['head'] == head
    assert recovery['data_replay'] and recovery['behavior_replay'] and recovery['target_current']
    assert recovery['old_continuation_refusal'] == 'SESSION_NOT_READY'
    assert recovery['stale_recovery_refusal'] == 'SESSION_OPERATION_CONFLICT'
    original = run['response'].encode()
    assert [failure['kind'] for failure in recovery['failures']] == list(FAILURES)
    assert [failure['written'] for failure in recovery['failures']] == [13, len(original)]
    delivery = original_path / 'deliveries'
    for name in ('migration.reply', 'migration-flush.reply', 'migration-restarted.reply'):
        delivery_check((delivery / name).read_bytes(), original)
    delivery_check((delivery / 'migration-partial.reply').read_bytes(), original[:13])
    delivery_check((delivery / 'target.reply').read_bytes(), run['target_response'].encode())

    # Confirm the direct reviewer discriminates changed acceptance, commands, and delivery.
    if cell == CELLS[0]:
        wrong_status = deepcopy(run)
        wrong_status['after_fault'] = migration
        wrong_commands = deepcopy(run)
        items = wrong_commands['commands']['items']
        items[1]['command_occurrence_id'] = items[0]['command_occurrence_id']
        for control in (lambda: positions(wrong_status, cell), lambda: command_items(wrong_commands),
                        lambda: delivery_check(original[:-1], original)):
            try:
                control()
            except AssertionError:
                continue
            raise ValueError('reviewer accepted changed history, commands, or delivery')

    times = {key: value for key, value in run['timings_ns'].items() if value is not None}
    times.update({'cold_recovery': recovery['recover_ns'], 'partial_write': recovery['failures'][0]['duration_ns'],
                  'flush_failure': recovery['failures'][1]['duration_ns'],
                  'cold_delivery_retry': recovery['retry_delivery_ns'],
                  'stale_recovery_refusal': recovery['stale_recovery_refusal_ns']})
    assert all(type(value) is int and value > 0 for value in times.values())
    assert all(type(row['elapsed_ns']) is int and row['elapsed_ns'] > 0 for row in run['prefix'])
    return {'events': head['position'], 'commands': len(run['commands']['items']),
            'delivery_failures': len(recovery['failures']), 'reference_prefix_actions': len(run['prefix']),
            'times_ns': times}


def inspect(root, manifest):
    assert manifest['source'] == SOURCE
    build = load(root / 'build.json')
    release = load(root / 'release-status.json')
    freeze = load(root / 'matrix/freeze.json')
    result = load(root / 'matrix/result.json')
    assert build['subject'] == release['source'] == freeze['subject'] == result['subject'] == SOURCE
    assert release['status'] == 'passed' and release['artifacts'][CLI]['sha256'] == CLI_SHA
    assert build['release_receipt'] == binding((root / 'release-status.json').read_bytes())
    assert build['build_log'] == binding((root / 'build.log').read_bytes())
    assert set(build['libraries']) == {'libbehavior_store-f91429d23f46d33e.rlib',
                                       'libbehavior_engine-4f99e3b25b9b6b35.rlib',
                                       'libserde_json-ecf8ea9ee6d1a04b.rlib'}
    for name, metadata in build['inputs'].items():
        assert metadata == binding((root / name).read_bytes())
    assert freeze['endpoint'] == build['endpoint']
    assert freeze['driver'] == binding((root / 'campaign.py').read_bytes())
    assert result['freeze'] == binding((root / 'matrix/freeze.json').read_bytes())
    assert freeze['host']['mount'][:3] == ['/data', 'ext4', '/dev/vdb']
    assert result['status'] == 'passed_exact_migration_lifecycle'
    assert freeze['order'] == [list(cell) for cell in CELLS]
    checks = []
    aggregate = defaultdict(list)
    for index, (cell, row) in enumerate(zip(CELLS, result['cells'], strict=True), start=1):
        mode, count, population = cell
        name = f'{index:02}-{mode}-{count}-{population}'
        assert row == {'name': name, 'mode': mode, 'count': count, 'population': population}
        summary = inspect_cell(root / 'matrix' / name, cell)
        checks.append(summary)
        for key, value in summary['times_ns'].items():
            aggregate[key].append(value)
    return {
        'subject': SOURCE, 'host': freeze['host'], 'cells': len(checks),
        'events': sum(row['events'] for row in checks),
        'commands': sum(row['commands'] for row in checks),
        'delivery_failures': sum(row['delivery_failures'] for row in checks),
        'reference_prefix_actions': sum(row['reference_prefix_actions'] for row in checks),
        'duration_ranges_ns': {name: [min(values), max(values)] for name, values in sorted(aggregate.items())},
        'verifier_controls_rejected': 3,
    }


def verify(archive, manifest):
    assert binding(archive.read_bytes()) == manifest['archive']
    with tempfile.TemporaryDirectory(prefix='core-migration-lifecycle-') as name:
        target = Path(name)
        extract(archive, manifest, target)
        return inspect(target, manifest)


if __name__ == '__main__':
    assert __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('manifest', type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.archive, load(args.manifest)), indent=2))
