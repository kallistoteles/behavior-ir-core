"""Reproduce the canonical quality gates on a fresh restored Core checkout."""

from hashlib import file_digest
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import time

ROOT = Path(__file__).resolve().parent
LAB = ROOT.parent
RUN = ROOT / 'run'
SOURCE = RUN / 'source'
TARGET = RUN / 'target-quality'
SUBJECT = ('42003d56d72d38ef83177634b52a956372626cd4',
           '919aa091db78e3a2331f121c0ccd27f77c0e8010')
WALL_LIMIT = 5400
DATA_RESERVE = 20 * 1024**3
SCOPE_LIMIT = 8 * 1024**3
GATES = ('cargo fmt', 'clippy', 'cargo test', 'prepared state work', 'incremental validation work',
         'cargo build', 'determinism check', 'boundary', 'public surface', 'external consumer',
         'workflows', 'terms', 'script tests')


def binding(path):
    with path.open('rb') as stream:
        return {'bytes': path.stat().st_size, 'sha256': file_digest(stream, 'sha256').hexdigest()}


def git(*args):
    env = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', LC_ALL='C')
    return subprocess.check_output(['git', '-C', SOURCE, *args], env=env, timeout=30)


def source():
    assert tuple(git('rev-parse', 'HEAD', 'HEAD^{tree}').decode().splitlines()) == SUBJECT
    assert not git('status', '--porcelain', '--untracked-files=normal')
    return {path: binding(SOURCE / path) for path in ('Cargo.lock', 'consumer/Cargo.lock', 'scripts/gates.sh')}


def scope_bytes():
    return int(subprocess.check_output(['du', '-skx', RUN], timeout=30).split()[0]) * 1024


def save(path, data):
    draft = path.with_suffix('.tmp')
    draft.write_text(json.dumps(data, indent=2) + '\n')
    draft.replace(path)


def guard():
    if shutil.disk_usage(RUN).free < DATA_RESERVE:
        raise RuntimeError('available data storage fell below the declared reserve')
    allocated = scope_bytes()
    if allocated > SCOPE_LIMIT:
        raise RuntimeError('fresh quality scope exceeded its declared storage limit')
    return allocated


def gates_from(log):
    result = {}
    for name, detail in re.findall(r'^gates: ([^\n]+)\n(.*?)(?=^gates: |\Z)', log, re.M | re.S):
        if name == 'OK':
            continue
        assert name in GATES and name not in result
        rows = re.findall(r'test result: ok\. (\d+) passed; 0 failed; (\d+) ignored;', detail)
        result[name] = {key: sum(int(row[index]) for row in rows) for index, key in enumerate(('passed', 'ignored'))}
    assert tuple(result) == GATES and log.rstrip().endswith('gates: OK')
    return result


def main():
    before = source()
    assert not TARGET.exists(), 'quality target must start empty'
    assert not (RUN / 'cargo/registry/src').exists(), 'use offline dependency archives and index only'
    original = LAB / 'integrated720/full-qualification/test_native.sh'
    launcher = RUN / 'test_native.sh'
    assert launcher.read_bytes() == original.read_bytes()
    log = RUN / 'receipts/canonical.log'
    env = {
        'PATH': '/run/current-system/sw/bin', 'LC_ALL': 'C', 'TZ': 'UTC',
        'RUST_TEST_THREADS': '1', 'GIT_CONFIG_GLOBAL': '/dev/null', 'GIT_CONFIG_NOSYSTEM': '1',
        'GIT_TERMINAL_PROMPT': '0',
    }
    receipt = {
        'source': {'commit': SUBJECT[0], 'tree': SUBJECT[1]}, 'inputs': before,
        'source_archive': binding(RUN / 'candidate-source.tar.gz'), 'launcher': binding(launcher),
        'cargo_target_started_absent': True, 'cargo_registry': 'copied locked archive cache and index',
        'environment': env, 'limits': {'wall_seconds': WALL_LIMIT, 'data_reserve_bytes': DATA_RESERVE,
                                       'scope_bytes': SCOPE_LIMIT},
        'max_scope_bytes': guard(),
    }
    profile = RUN / 'receipts/status.json'
    start = time.monotonic()
    with log.open('xb') as output:
        with subprocess.Popen(['/run/current-system/sw/bin/bash', launcher, 'canonical'], cwd=RUN,
                              env=env, stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT,
                              start_new_session=True) as process:
            receipt.update(status='running', pid=process.pid, start_epoch=time.time(), stop=None)
            save(profile, receipt)
            try:
                while True:
                    try:
                        receipt['exit'] = process.wait(timeout=30)
                        break
                    except subprocess.TimeoutExpired:
                        if time.monotonic() - start >= WALL_LIMIT:
                            raise RuntimeError('canonical gate wall limit reached')
                        receipt['max_scope_bytes'] = max(receipt['max_scope_bytes'], guard())
                        save(profile, receipt)
            except BaseException as error:
                receipt['stop'] = str(error)
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    receipt['exit'] = process.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    receipt['exit'] = process.wait(timeout=15)
    receipt.update(status='failed' if receipt['exit'] or receipt['stop'] else 'passed',
                   elapsed_seconds=time.monotonic() - start, log=binding(log),
                   unchanged_source=source() == before)
    if receipt['status'] == 'passed':
        receipt['gates'] = gates_from(log.read_text())
    save(profile, receipt)
    if receipt['status'] != 'passed' or not receipt['unchanged_source']:
        raise SystemExit('canonical reproduction failed')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
