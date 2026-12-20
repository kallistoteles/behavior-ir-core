"""Verify the frozen cross-process Journal race and recovery evidence."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import tarfile

SUBJECT = {
    'commit': '42003d56d72d38ef83177634b52a956372626cd4',
    'tree': '919aa091db78e3a2331f121c0ccd27f77c0e8010',
}
MODES = ('a-first', 'b-first', 'concurrent', 'concurrent', 'concurrent', 'concurrent',
         'same-original', 'same-original', 'conflicting-key', 'conflicting-key')
STATE_FIELDS = ('state', 'position')


def binding(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def read_archive(path, index):
    assert binding(path.read_bytes()) == index['archive']
    files = {}
    with tarfile.open(path, 'r:xz') as archive:
        for member in archive:
            assert member.isfile() and member.name in index['files']
            assert member.name not in files and member.size <= 1024**2
            data = archive.extractfile(member).read()
            assert binding(data) == index['files'][member.name]
            files[member.name] = data
    assert files.keys() == index['files'].keys()
    return files


def audit(files):
    def load(name):
        return json.loads(files[name])

    profile = load('native/matrix/profile.json')
    build = load('native/build.json')
    assert profile['subject'] == build['source'] == SUBJECT and tuple(profile['modes']) == MODES
    assert profile['endpoint'] == build['endpoint']
    assert binding(files['native/build.log']) == build['compiler_log']
    assert binding(files['native/run.py']) == profile['driver']
    for name, expected in build['inputs'].items():
        assert binding(files['native/' + name]) == expected

    results = {}
    refusals = Counter()
    for number, mode in enumerate(MODES, 1):
        trial = f'{number:02}-{mode}'
        prefix = f'native/matrix/{trial}/'
        case = prefix + 'work/case/'
        original, recovery = (load(case + name + '.json') for name in ('result', 'recovery'))
        assert original['mode'] == recovery['mode'] == mode
        for verb in ('exercise', 'restart'):
            receipt = load(prefix + verb + '-receipt.json')
            assert receipt['exit'] == 0 and receipt['stop'] is None
            assert receipt['argv'][-3] == verb and receipt['argv'][-1] == mode
            for stream in ('stdout', 'stderr'):
                assert binding(files[prefix + verb + '.' + stream]) == receipt[stream]

        origin, head = original['origin'], original['head']
        assert origin == load(case + 'origin.json') and (origin['position'], head['position']) == (0, 1)
        assert head == recovery['head'] and head['store'] == origin['store'] and head['record'] != origin['record']
        [a, b] = original['workers']
        assert a['prepared']['worker'] != b['prepared']['worker']
        assert a['prepared']['origin'] == b['prepared']['origin'] == origin
        assert a['prepared']['phase'] == b['prepared']['phase'] == 'prepared'
        assert (a['prepared']['id'], b['prepared']['id']) == (
            ('same', 'same') if mode in ('same-original', 'conflicting-key') else ('a', 'b'))
        assert (a['prepared']['value'], b['prepared']['value']) == ((7, 7) if mode == 'same-original' else (7, 9))
        [winner] = [row for row in (a, b) if row['result'].get('already') is False]
        [other] = [row for row in (a, b) if row is not winner]
        assert winner['result']['outcome'] == 'accepted' and winner['result']['history'] == head
        if mode in ('a-first', 'b-first'):
            assert winner is (a if mode == 'a-first' else b)
        other_outcome = other['result']['outcome']
        if other_outcome == 'accepted':
            assert mode == 'same-original' and other['result']['already'] is True
            assert other['result']['history'] == head
        else:
            assert other_outcome in ('state_conflict', 'SESSION_HISTORY_MOVED', 'backend_refusal')
            if other_outcome == 'backend_refusal':
                assert mode == 'conflicting-key'
            refusals[other_outcome] += 1
        accepted = winner['prepared']
        assert accepted == original['accepted'] and accepted['id'] == recovery['id']
        assert accepted['response'] == recovery['response'] and accepted['value'] == original['value']
        loser = other['prepared']
        expected_refusals = [] if loser['id'] == accepted['id'] else [
            {'id': loser['id'], 'outcome': 'SESSION_OPERATION_CONFLICT'}]
        assert recovery['refused'] == expected_refusals

        names = {'writer.lock', *(f'journal-{position:020}.json' for position in range(2))}
        for prepared in (accepted, loser) if expected_refusals else (accepted,):
            operation = f'operation-{prepared["id"]}.json'
            names.add(operation)
            support = load(case + 'journal/' + operation)
            assert support['operation_id'] == prepared['id'] and support['parent'] == origin
            assert support['observation'] == prepared['response']
        event = load(case + 'journal/journal-00000000000000000001.json')['record']
        response = json.loads(accepted['response'])
        assert event == original['event'] and event['bundle']['record'] == response['outcome']['record']
        assert event['bundle']['evaluated_history'] == origin and event['previous_record'] == origin['record']
        assert event['new_versions'][0]['value'] == {'id': 'c1', 'value': accepted['value']}

        for kind in ('data', 'behavior'):
            assert recovery[kind + '_replay'] == {
                'format': 'behavior.replay_report.v1', 'kind': kind,
                'from': {field: origin[field] for field in STATE_FIELDS},
                'to': {field: head[field] for field in STATE_FIELDS},
                'checked': 1, 'ok': True, 'divergence': None,
            }
        page = recovery['commands']
        first, second = page['items']
        assert page['complete'] is True and page['after'] == origin
        assert page['observed_head'] == page['next_after'] == head
        assert first['intent'] == second['intent']
        assert first['command_occurrence_id'] != second['command_occurrence_id']
        for index, item in enumerate((first, second)):
            assert item['multiplicity_index'] == index and item['history_position'] == 1
            assert item['commit_record_hash'] == head['record'] and item['intent']['payload'] == {'value': accepted['value']}

        inventory = load(prefix + 'journal-inventory.json')
        assert set(inventory['before']) == names and inventory['before'] == inventory['after']
        for name in names:
            assert binding(files[case + 'journal/' + name]) == inventory['before'][name]
        assert binding(files[case + 'result.json']) == inventory['original']
        assert binding(files[case + 'recovery.json']) == inventory['recovery']
        results[trial] = {'accepted_value': accepted['value'], 'other_live_outcome': other_outcome,
                          'journal_files_unchanged': len(names), 'losing_recoveries_refused': len(expected_refusals)}
    return {'subject': SUBJECT, 'trials': results, 'live_refusals': dict(sorted(refusals.items())),
            'events': len(results), 'originals_recovered': len(results), 'preserved_occurrences': 2 * len(results)}


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('run with assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('index', type=Path)
    args = parser.parse_args()
    index = json.loads(args.index.read_bytes())
    report = audit(read_archive(args.archive, index))
    assert report == index['checks']
    print(json.dumps(report, indent=2))
