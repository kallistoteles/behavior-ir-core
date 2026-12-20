"""Verify the frozen Core schema replay and extended state test evidence."""

import argparse
from hashlib import sha256
from itertools import combinations_with_replacement
import json
from pathlib import Path
import re
import tarfile

SUBJECT = {
    'commit': '42003d56d72d38ef83177634b52a956372626cd4',
    'tree': '919aa091db78e3a2331f121c0ccd27f77c0e8010',
}
KINDS = ('data', 'behavior', 'references')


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

    build = load('native/build.json')
    profile = load('native/matrix/profile.json')
    previous = load('previous-reference-delta-evidence.json')
    assert build['source'] == profile['subject'] == previous['source']['subject'] == SUBJECT
    assert profile['endpoint'] == build['endpoint']
    assert binding(files['native/build.log']) == build['compiler_log']
    assert binding(files['native/run.py']) == profile['driver']
    for name, expected in build['inputs'].items():
        assert binding(files['native/' + name]) == expected

    answers = {}
    for version in ('0.7', '0.8'):
        prefix = f'native/matrix/{version}/'
        case = prefix + 'work/case/'
        original = load(case + 'expected.json')
        replay = load(case + 'replay.json')
        inventory = load(prefix + 'journal-inventory.json')
        receipt = load(prefix + 'replay-receipt.json')
        assert receipt['exit'] == 0 and receipt['stop'] is None
        assert receipt['argv'][-3] == 'replay' and receipt['argv'][-1] == version
        for stream in ('stdout', 'stderr'):
            assert binding(files[prefix + 'replay.' + stream]) == receipt[stream]
        assert original['profile'] == replay['profile'] == version
        assert inventory['expected'] == previous['files'][case + 'result.json']
        assert binding(files[case + 'expected.json']) == inventory['expected']
        assert binding(files[case + 'replay.json']) == inventory['replay']
        expected_names = {'writer.lock'} | {f'journal-{position:020}.json' for position in range(12)}
        assert set(inventory['before']) == expected_names
        assert inventory['before'] == inventory['after']
        for name in expected_names:
            path = case + 'journal/' + name
            assert binding(files[path]) == inventory['before'][name] == previous['files'][path]

        history = [view['head'] for view in original['rows'][-1]['views']]
        assert [ref['position'] for ref in history] == list(range(12))
        assert history[0] == original['origin'] and history[-1] == original['head'] == replay['head']
        migrated = [row['event']['migration'] for row in original['rows']
                    if row['event'] is not None and row['event'].get('kind') == 'migration']
        [migration] = migrated

        def state(position):
            return {key: history[position][key] for key in ('state', 'position')}

        intervals = list(combinations_with_replacement(range(len(history)), 2))
        for (start, stop), reports in zip(intervals, replay['intervals'], strict=True):
            assert reports == [
                {'format': 'behavior.replay_report.v1', 'kind': kind,
                 'from': state(start), 'to': state(stop), 'ok': True,
                 'checked': stop - start, 'divergence': None}
                for kind in KINDS]

        for key, route, kind, expected, found in (
            ('missing_migration', 'behavior', 'record',
             migration['migration_hash'], 'no migration for this hash'),
            ('missing_target_schema', 'references', 'schema',
             original['target_schema'], 'no module for this schema'),
        ):
            assert replay[key] == {
                'format': 'behavior.replay_report.v1', 'kind': route,
                'from': state(0), 'to': state(11), 'checked': 5, 'ok': False,
                'divergence': {'position': 6, 'kind': kind, 'expected': expected, 'found': found},
            }
        assert replay['session'] == {
            'ready_at': original['head'], 'refused': ['SESSION_PREFIX_INVALID', 'SESSION_HISTORY_MISMATCH'],
        }
        answers[version] = {'intervals': len(intervals), 'reports': len(intervals) * len(KINDS),
                            'journal_files_unchanged': len(expected_names), 'refusals': 4}

    suite = 'state_properties_10k'
    extended = load('property/long-test-receipt.json')
    test = extended['tests'][suite]
    log = files[f'property/{suite}.log']
    assert extended['source'] == SUBJECT and (extended['case_count'], extended['seed']) == (10000, '42382213')
    assert (test['passed'], test['ignored'], test['run']['exit']) == (1, 0, 0)
    test_name = 'derived_resulting_state_queries_match_full_reevaluation_10k'
    assert test['run']['argv'][-3:] == ['--ignored', '--exact', test_name]
    assert binding(log) == test['run']['log']
    assert f'test {test_name} ... ok' in log.decode()
    assert 'test result: ok. 1 passed; 0 failed; 0 ignored' in log.decode()
    source = files['property/result_state_props.rs'].decode()
    assert re.search(r'with_cases\(10_000\)\)\].*?fn ' + test_name + r'\(', source, re.S)
    return {'subject': SUBJECT, 'schema_replay': answers, 'state_property_cases': extended['case_count'],
            'seed': extended['seed'], 'test_elapsed_seconds': test['run']['elapsed_seconds']}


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
