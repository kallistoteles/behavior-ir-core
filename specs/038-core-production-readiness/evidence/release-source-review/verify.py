"""Check the exact Core candidate tree from the hosted review commit."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tempfile

BASE = '395c6fc2296cce60b85f1c0f28ec9577437c5292'
BASE_TREE = 'a19dacd632b25858d16155ab56d85928f1818a2f'
REVIEW = 'd6558a2396ec1a6c242a4bf9892ca9659f701bc5'
SOURCE = '5d4e3c5a577e9419ea7337163afbbe7a9889e3ef'
TREE = '3071b6b162bee496eb075737a2b9c31be7c64d3d'
PATCH_FLAGS = ('--no-ext-diff', '--no-renames', '--src-prefix=a/', '--dst-prefix=b/',
               '--binary', '--full-index')


def git(repo, *args, index=None, input_data=None):
    env = os.environ | {'LC_ALL': 'C', 'GIT_OPTIONAL_LOCKS': '0'}
    if index is not None:
        env['GIT_INDEX_FILE'] = str(index)
    return subprocess.check_output(
        ['git', '-C', repo, '-c', 'core.attributesFile=/dev/null', *args],
        env=env, input=input_data, timeout=100,
    )


def binding(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def lines(raw):
    return raw.decode().splitlines()


def validate(repo, candidate):
    assert lines(git(repo, 'rev-parse', REVIEW, REVIEW + '^{tree}', REVIEW + '^',
                     BASE + '^{tree}')) == [REVIEW, TREE, BASE, BASE_TREE]
    assert lines(git(candidate, 'rev-parse', 'HEAD', 'HEAD^{tree}')) == [SOURCE, TREE]
    assert git(candidate, 'status', '--porcelain') == b''
    assert git(repo, 'diff', '--check', BASE, REVIEW) == b''
    patch = git(repo, 'diff', *PATCH_FLAGS, BASE, REVIEW)
    rows = []
    for line in lines(git(repo, 'diff', '--no-renames', '--numstat', BASE, REVIEW)):
        adds, removes, path = line.split('\t')
        rows.append({'path': path, 'added': int(adds), 'removed': int(removes)})
    source_entries = git(candidate, 'ls-tree', '-r', '-z', 'HEAD')
    review_entries = git(repo, 'ls-tree', '-r', '-z', REVIEW)
    assert source_entries == review_entries
    assert review_entries.count(b'\0') == 1687
    assert len(rows) == 27
    with tempfile.TemporaryDirectory(prefix='core038-source-index-') as name:
        index = Path(name) / 'index'
        git(repo, 'read-tree', BASE, index=index)
        git(repo, 'apply', '--cached', '--whitespace=error-all', '-', index=index, input_data=patch)
        assert lines(git(repo, 'write-tree', index=index)) == [TREE]
        git(repo, 'apply', '--cached', '--reverse', '-', index=index, input_data=patch)
        assert lines(git(repo, 'write-tree', index=index)) == [BASE_TREE]
        # An admissible edit to one golden file must change the candidate tree.
        fixture = b'diff --git a/tests/fixtures/commands/archived_unique/allowed.json'
        _, present, tail = patch.partition(fixture)
        original = next(line for line in tail.splitlines() if line.startswith(b'+{'))
        assert present and patch.count(original) == 1
        edited = patch.replace(original, b'+ ' + original[1:], 1)
        assert edited != patch
        git(repo, 'apply', '--cached', '--whitespace=error-all', '-', index=index, input_data=edited)
        assert lines(git(repo, 'write-tree', index=index)) != [TREE]
    return {
        'base': {'commit': BASE, 'tree': BASE_TREE},
        'review': {'commit': REVIEW, 'tree': TREE},
        'candidate': {'commit': SOURCE, 'tree': TREE},
        'tracked_files_matched': 1687,
        'tracked_entries': binding(review_entries),
        'patch': binding(patch),
        'changes': rows,
        'whitespace_check': 'passed',
        'forward_patch_reproduced_candidate_tree': True,
        'reverse_patch_reproduced_base_tree': True,
        'modified_fixture_produced_a_different_tree': True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review-repo', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    args = parser.parse_args()
    if not __debug__:
        parser.error('run with assertions enabled')
    print(json.dumps(validate(args.review_repo, args.candidate), indent=2))


if __name__ == '__main__':
    main()
