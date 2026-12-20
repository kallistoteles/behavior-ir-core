#!/usr/bin/env python3
"""Restore the frozen Core release candidate to a new Git working directory."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import os
import subprocess

HERE = Path(__file__).resolve().parent
COMMIT = '42003d56d72d38ef83177634b52a956372626cd4'
TREE = '919aa091db78e3a2331f121c0ccd27f77c0e8010'
GIT_ENV = {
    'PATH': os.getenv('PATH', os.defpath),
    'LC_ALL': 'C',
    'GIT_CONFIG_GLOBAL': os.devnull,
    'GIT_CONFIG_NOSYSTEM': '1',
    'GIT_NO_LAZY_FETCH': '1',
    'GIT_TERMINAL_PROMPT': '0',
}


def restore(destination):
    manifest = json.loads((HERE / 'source-manifest.json').read_bytes())
    if (manifest['format'], manifest['commit'], manifest['tree'], manifest['tracked_files']) != (
        'behavior.core_candidate_source.v1', COMMIT, TREE, 1683
    ):
        raise ValueError('unexpected candidate source manifest')
    pack = manifest['pack']
    if pack['file'] != 'candidate-source.pack':
        raise ValueError('unexpected source pack filename')

    def git(*args, stdin=None):
        return subprocess.check_output(['git', '-C', destination, *args], stdin=stdin,
                                       env=GIT_ENV, timeout=90)

    with (HERE / pack['file']).open('rb') as stream:
        size = os.fstat(stream.fileno()).st_size
        checksum = file_digest(stream, 'sha256').hexdigest()
        if (size, checksum) != (pack['bytes'], pack['sha256']):
            raise ValueError('source pack checksum does not match the manifest')
        stream.seek(0)
        destination.mkdir()
        git('init', '--quiet', '--object-format=sha1', '--template=')
        git('index-pack', '--stdin', stdin=stream)
    observed_tree = git('rev-parse', COMMIT + '^{tree}').decode('ascii').strip()
    tracked_files = git('ls-tree', '-r', '-z', COMMIT).count(b'\0')
    if (observed_tree, tracked_files) != (TREE, manifest['tracked_files']):
        raise ValueError('restored tree does not match the manifest')
    (destination / '.git/shallow').write_text(COMMIT + '\n', encoding='ascii')
    git('checkout', '--quiet', '--detach', COMMIT)
    git('fsck', '--full', '--strict', '--no-dangling')
    if git('status', '--porcelain'):
        raise ValueError('restored working tree is dirty')
    print(f'{COMMIT} {TREE} {tracked_files} tracked files')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path, help='new directory for the candidate checkout')
    args = parser.parse_args()
    try:
        restore(args.destination.absolute())
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f'restore-source: {error}\n')


if __name__ == '__main__':
    main()
