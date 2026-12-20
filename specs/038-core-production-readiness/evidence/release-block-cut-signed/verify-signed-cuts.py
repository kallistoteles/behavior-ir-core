"""Verify recovered approved migration outcomes against the archived block images."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile

SOURCE = {'commit': '42003d56d72d38ef83177634b52a956372626cd4',
          'tree': '919aa091db78e3a2331f121c0ccd27f77c0e8010'}


def bind(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def same_outcome(actual, expected):
    for field in ('index', 'mode', 'control', 'stdout', 'stderr', 'before', 'after'):
        assert actual[field] == expected[field], (actual['index'], field)
    assert actual['exit'] == expected['returncode'] and actual['e2fsck_exit'] in (0, 1)


def verify(archive, manifest):
    assert bind(archive.read_bytes()) == manifest['archive']
    contents = {}
    with tarfile.open(archive, 'r:xz') as art:
        for member in art:
            assert member.isfile() and member.name in manifest['files']
            assert member.name not in contents and member.size <= 32 * 1024**2
            raw = art.extractfile(member).read()
            assert bind(raw) == manifest['files'][member.name]
            contents[member.name] = raw
    assert contents.keys() == manifest['files'].keys()

    def load(name):
        return json.loads(contents[name])

    report = load('report.json')
    receipt = load('native/build-receipt.json')
    assert report['candidate'] == receipt['source'] == SOURCE
    assert report['endpoint'] == receipt['endpoint']
    for name, binding in receipt['inputs'].items():
        assert bind(contents['native/' + name]) == binding
    assert bind(contents['native/build.log']) == receipt['log']
    assert contents['native/main.rs'] == contents['inputs/probe.rs']
    assert contents['native/ld8.rs'] == contents['inputs/ld8.rs']
    assert contents['native/signed.rs'] == contents['inputs/signed.rs']
    archived = load('inputs/archive-index.json')['files']
    audit = load('inputs/audit.json')
    for name in ('blocklog.py', 'probe.rs', 'ld8.rs', 'signed.rs'):
        assert bind(contents['inputs/' + name]) == archived[name]

    results = {}
    assert set(report['profiles']) == {'signed'}
    for profile, actual in report['profiles'].items():
        for name in ('trace.log', 'base.ext4', 'expected.json', 'results.json', 'nonprefix.json'):
            assert bind(contents[f'inputs/{profile}/{name}']) == archived[f'{profile}/{name}']
        baseline = load(f'inputs/{profile}/results.json')
        unordered = load(f'inputs/{profile}/nonprefix.json')['observations']
        prior_prefix = audit['prefix']['cases'][profile]
        prior_unordered = audit['nonprefix']['cases'][profile]
        images = {row['index']: row['sha256'] for row in prior_prefix['images']}
        assert actual['archived_source'] == prior_prefix['source']
        assert len(images) == 34 and sorted(images) == baseline['frontiers']
        expected_prefixes = [old for old in baseline['observations']
                             if old['control'] in (None, 'delete-support', 'omit-migration')]
        for run, old in zip(actual['prefixes'], expected_prefixes, strict=True):
            assert run['image_sha256'] == images[old['index']]
            same_outcome(run, old)
        for run, old, image in zip(actual['incomplete'], unordered, prior_unordered['images'], strict=True):
            for field in ('previous', 'next_flush', 'retained'):
                assert run[field] == image[field] == old[field]
            assert run['outcome']['image_sha256'] == image['sha256']
            same_outcome(run['outcome'], old['receipt'])
        regular = dict(Counter(row['mode'] for row in actual['prefixes'] if row['control'] is None))
        incomplete = dict(Counter(row['outcome']['mode'] for row in actual['incomplete']))
        assert regular == actual['prefix_outcomes'] == prior_prefix['classification']
        assert incomplete == actual['incomplete_outcomes'] == prior_unordered['classification']
        assert regular == {'absent': 16, 'support-only': 16, 'accepted': 2}
        assert incomplete == {'absent': 24, 'support-only': 24}
        controls = {row['control']: row['exit'] for row in actual['prefixes'] if row['control'] is not None}
        assert controls == {'delete-support': 1, 'omit-migration': 1}
        results[profile] = {'prefix_outcomes': regular, 'incomplete': incomplete, 'controls': controls}
    return {'source': SOURCE, 'images': 82, 'profiles': results}


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit('usage: python3 verify-migration-cuts.py ARCHIVE MANIFEST')
    archive, manifest = map(Path, sys.argv[1:])
    print(json.dumps(verify(archive, json.loads(manifest.read_bytes())), indent=2))
