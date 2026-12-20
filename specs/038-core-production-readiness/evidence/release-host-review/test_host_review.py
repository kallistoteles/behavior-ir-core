#!/usr/bin/env python3
"""Check host evidence review against altered copies of a complete campaign."""

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import verify_host_run as verifier


@contextmanager
def altered(path, change, saved):
    # Work on a private directory entry. The original data inode is never opened for writing.
    data = path.read_bytes()
    path.rename(saved)
    try:
        path.write_bytes(change(data))
        yield
    finally:
        saved.replace(path)


def changed_json(path, change, saved):
    def as_json(data):
        value = json.loads(data)
        change(value)
        return json.dumps(value).encode()
    return altered(path, as_json, saved)


def overlong_decode(report):
    row = report['all_samples'][0]
    row['decode_ns'] = row['complete_ns'] + 1


def run(kit, original_resident, original_lifecycle, label, directory):
    options = (kit, original_resident, original_lifecycle, label)
    before = verifier.review(*options)
    with tempfile.TemporaryDirectory(prefix='host-review-controls-', dir=directory) as work:
        arena = Path(work)
        resident, lifecycle = arena / 'resident', arena / 'lifecycle'
        shutil.copytree(original_resident, resident, copy_function=os.link)
        shutil.copytree(original_lifecycle, lifecycle, copy_function=os.link)
        observed = []

        def expect(name, message, host=label):
            command = [sys.executable, '-B', Path(verifier.__file__), kit, resident, lifecycle, '--host-label', host]
            result = subprocess.run(command, capture_output=True, text=True, timeout=30)
            verifier.check(result.returncode == 1 and not result.stdout and message in result.stderr,
                           f'{name} control returned {result.returncode} with {result.stderr}')
            observed.append({'control': name, 'exit': result.returncode, 'diagnostic': message})

        saved = arena / 'preserved-control-input'
        measured = resident / 'trials/06-n256-h8-candidate'
        lifecycle_prefix = lifecycle / 'n2-h8-k001/work/case'
        expect('different declared host', 'resident host profile or controller differs', label + '-other')
        with changed_json(resident / 'results.json', lambda obj: obj['trials'].pop(measured.name), saved):
            expect('removed final timing trial', 'frozen resident schedule differs')
        with changed_json(measured / 'work/case/result.json', lambda obj: obj.update(p95_ns=1), saved):
            expect('reported p95 inconsistent with retained timings', 'nearest-rank quantiles differ')
        with changed_json(measured / 'work/case/result.json', overlong_decode, saved):
            expect('operation steps exceed complete time', 'operation phases exceed complete time')
        with altered(measured / 'work/case/responses/response-0135.json', lambda data: data + b'\n', saved):
            expect('changed resident reply', 'original bytes differ at responses/response-0135.json')
        with changed_json(measured / 'restart-receipt.json', lambda obj: obj.update(exit=1), saved):
            expect('failed resident restart', 'worker receipt differs for 06-n256-h8-candidate restart')
        with altered(lifecycle_prefix / 'journal/journal-00000000000000000001.json', lambda data: data + b'\n', saved):
            expect('changed recovered Journal bytes', 'original bytes differ at journal-00000000000000000001.json')
        with altered(lifecycle_prefix / 'responses/restarted.json', lambda data: data + b'\n', saved):
            expect('changed recovered reply', 'recovered response or head differs')
        with changed_json(lifecycle / 'results.json', lambda obj: obj.update(controller_cpus=[]), saved):
            expect('recovery scope differs from resident campaign', 'lifecycle summary or campaign bindings differ')
        verifier.check(verifier.review(kit, resident, lifecycle, label) == before, 'restored copy differs')
    verifier.check(verifier.review(*options) == before, 'original campaign differs after controls')
    return {'controls': observed, 'restored_copy_verified': True, 'original_campaign_verified': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kit', type=Path)
    parser.add_argument('resident', type=Path)
    parser.add_argument('lifecycle', type=Path)
    parser.add_argument('--host-label', required=True)
    parser.add_argument('--work-parent', type=Path, required=True, help='a scratch directory on the same filesystem')
    args = parser.parse_args()
    print(json.dumps(run(args.kit, args.resident, args.lifecycle, args.host_label, args.work_parent), indent=2))


if __name__ == '__main__':
    main()
