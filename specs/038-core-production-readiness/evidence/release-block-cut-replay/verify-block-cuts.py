"""Verify retained physical image and application recovery correspondence."""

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
    prior = load('inputs/archive-index.json')['files']
    for name in ('trace.log', 'base.ext4', 'expected.json', 'all-prefix-results.json', 'blocklog.py', 'probe.rs', 'ld8.rs'):
        assert bind(contents['inputs/' + name]) == prior[name]
    audit = load('inputs/audit.json')
    assert report['archived_source'] == audit['source']
    baseline = load('inputs/all-prefix-results.json')
    images = {row['index']: row['sha256'] for row in audit['images']}
    assert len(images) == 34 and sorted(images) == baseline['frontiers']
    for actual, expected in zip(report['outcomes'], baseline['observations'], strict=True):
        assert actual['image_sha256'] == images[expected['index']]
        assert actual['e2fsck_exit'] in (0, 1)
        for field in ('index', 'mode', 'control', 'stdout', 'stderr', 'before', 'after'):
            assert actual[field] == expected[field], (actual['index'], field)
        assert actual['exit'] == expected['returncode']
    counts = dict(Counter(row['mode'] for row in report['outcomes'] if row['control'] is None))
    controls = {row['control']: row['exit'] for row in report['outcomes'] if row['control'] is not None}
    assert counts == audit['classification'] == report['classification']
    assert counts == {'absent': 16, 'support-only': 16, 'accepted': 2}
    assert controls == {'delete-support': 1, 'replace-response': 1}
    return {'source': SOURCE, 'images': sum(counts.values()), 'outcomes': counts, 'rejected_controls': controls}


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit('usage: python3 verify-block-cuts.py ARCHIVE MANIFEST')
    archive, manifest = map(Path, sys.argv[1:])
    print(json.dumps(verify(archive, json.loads(manifest.read_bytes())), indent=2))
