"""Verify the frozen public Session lifecycle receipts and original journal bytes."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import tarfile

SUBJECT = {
    'commit': '42003d56d72d38ef83177634b52a956372626cd4',
    'tree': '919aa091db78e3a2331f121c0ccd27f77c0e8010',
}
PROFILES = ('0.4', '0.5', '0.6', '0.7', '0.8')
READ_ONLY = {'read', 'refusal'}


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


def state_ref(history):
    return {key: history[key] for key in ('state', 'position')}


def fixture_steps(level):
    common = [('update', {'c1': 7}), ('unchanged', {'c1': 7})]
    if level >= 5:
        common.append(('create', {'c1': 7, 'c2': 4}))
    if level >= 6:
        common.append(('query_update', {'c1': 2, 'c2': 4}))
    if level == 8:
        common.append(('duplicate_commands', {'c1': 2, 'c2': 4}))
    final = common[-1][1]
    if level >= 7:
        common.append(('read', final))
    return [*common, ('refusal', final)]


def audit(files):
    def load(name):
        return json.loads(files[name])

    build = load('native/build.json')
    profile = load('native/matrix/profile.json')
    assert profile['subject'] == build['source'] == SUBJECT and tuple(profile['profiles']) == PROFILES
    assert profile['endpoint'] == build['endpoint']
    assert binding(files['native/build.log']) == build['compiler_log']
    assert binding(files['native/run.py']) == profile['driver']
    for name, expected in build['inputs'].items():
        assert binding(files['native/' + name]) == expected

    results = {}
    for version in PROFILES:
        level = int(version[-1])
        prefix = f'native/matrix/{version}/'
        case = prefix + 'work/case/'
        original, recovery = (load(case + name + '.json') for name in ('original', 'recovery'))
        assert original['level'] == recovery['level'] == level
        assert original['program']['ir_version'] == version
        for verb in ('produce', 'restart'):
            receipt = load(prefix + verb + '-receipt.json')
            assert receipt['exit'] == 0 and receipt['stop'] is None
            assert receipt['argv'][-3] == verb and receipt['argv'][-1] == version
            for stream in ('stdout', 'stderr'):
                assert binding(files[prefix + verb + '.' + stream]) == receipt[stream]

        assert original['origin']['position'] == 0 and original['origin']['record'] == original['origin']['store']
        head = original['head']
        assert recovery['head'] == head and recovery['old_head_refusal'] == 'SESSION_HISTORY_MISMATCH'
        assert recovery['commands'] == original['commands']
        for kind in ('data', 'behavior'):
            assert recovery[kind] == {
                'format': 'behavior.replay_report.v1', 'kind': kind,
                'from': state_ref(original['origin']), 'to': state_ref(head),
                'checked': head['position'], 'ok': True, 'divergence': None,
            }
        names = {'writer.lock', 'journal-00000000000000000000.json'}
        last = original['origin']
        past_deliveries = 0
        steps = fixture_steps(level)
        for (name, cells), row, again in zip(steps, original['operations'], recovery['recovered'], strict=True):
            assert row['id'] == name and row['before'] == last
            assert row['seed'] == [{'entity': 'Cell', 'value': {'id': key, 'value': value}}
                                   for key, value in sorted(cells.items())]
            recorded = json.loads(row['observation'])
            committed = name not in READ_ONLY
            if committed:
                assert recorded['outcome']['record']['result'] == 'ALLOW'
                assert row['after']['store'] == last['store'] and row['after']['position'] == last['position'] + 1
                assert row['event']['committed_on'] == state_ref(last)
                assert row['event']['result_state'] == state_ref(row['after'])
                assert row['event']['previous_record'] == last['record'] != row['after']['record']
                assert row['event']['bundle']['record'] == recorded['outcome']['record']
                entry = f'journal-{row["after"]["position"]:020}.json'
                assert load(case + 'journal/' + entry)['record'] == row['event']
                names.add(entry)
                if name in ('unchanged', 'duplicate_commands'):
                    assert row['after']['state'] == last['state']
            else:
                assert row['event'] is None and row['after'] == last
                if name == 'read':
                    assert recorded['outcome']['record_kind'] == 'read'
                    assert recorded['outcome']['record']['value'] == 2
                else:
                    assert recorded['outcome']['kind'] == 'pre_evaluation_refusal'
                    assert recorded['outcome']['stage'] == 'BINDING'
            support = 'operation-' + name + '.json'
            names.add(support)
            saved = load(case + 'journal/' + support)
            assert saved['parent'] == last and saved['observation'] == row['observation']
            assert saved['operation_id'] == name
            assert (saved.get('bundle') is not None) == committed
            continuation = not committed or row['after'] == head
            assert again == {'id': name, 'observation': row['observation'], 'continuation_at_head': continuation}
            past_deliveries += not continuation
            last = row['after']
        assert last == head
        commands = original['commands']
        assert commands['complete'] is True and commands['next_after'] == head == commands['observed_head']
        assert commands['after'] == original['origin']
        if level == 8:
            first, second = commands['items']
            assert first['intent'] == second['intent'] and first['intent']['payload'] == {'value': 2}
            assert first['command_occurrence_id'] != second['command_occurrence_id']
            for index, item in enumerate((first, second)):
                assert (item['multiplicity_index'], item['commit_record_hash'], item['history_position']) == (
                    index, head['record'], head['position'])
        else:
            assert not commands['items']
        inventory = load(prefix + 'journal-inventory.json')
        assert set(inventory['before']) == names and inventory['before'] == inventory['after']
        for name in names:
            assert binding(files[case + 'journal/' + name]) == inventory['before'][name]
        for name in ('original', 'recovery'):
            assert binding(files[case + name + '.json']) == inventory[name]
        results[version] = {
            'committed': head['position'], 'recovered': len(steps),
            'noncommitting': len(steps) - head['position'],
            'historical_deliveries_without_continuation': past_deliveries,
            'unchanged_journal_files': len(names), 'command_occurrences': len(commands['items']),
        }
    return {'subject': SUBJECT, 'profiles': results}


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
