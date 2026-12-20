"""Run the frozen candidate's documented release check in its locked Nix shell."""

from hashlib import file_digest
import json
import os
from pathlib import Path
import runpy
import shutil
import signal
import subprocess
import time

ROOT = Path(__file__).resolve().parent
LAB = ROOT.parent
RUN = ROOT / 'reproduction'
SOURCE = RUN / 'source'
TARGET = SOURCE / 'target'
DIST = RUN / 'dist'
RECEIPTS = RUN / 'receipts'
QUALITY = LAB / 'release-fresh-quality/final/remote-readback/verify-quality.py'
WALL_LIMIT = 7200
DATA_RESERVE = 20 * 1024**3
ROOT_RESERVE = 15 * 1024**3
WORKSPACE_LIMIT = 10 * 1024**3


def digest(path):
    with path.open('rb') as stream:
        return {'bytes': path.stat().st_size, 'sha256': file_digest(stream, 'sha256').hexdigest()}


def clean(subject):
    env = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', LC_ALL='C')
    def git(*args):
        return subprocess.check_output(['git', '-C', SOURCE, *args], env=env, timeout=30)
    assert git('rev-parse', 'HEAD', 'HEAD^{tree}').decode().splitlines() == list(subject.values())
    assert not git('status', '--porcelain', '--untracked-files=normal')
    return {path: digest(SOURCE / path) for path in
            ('flake.lock', 'flake.nix', 'rust-toolchain.toml', 'Cargo.lock', 'consumer/Cargo.lock',
             'scripts/gates.sh', 'scripts/release-check.sh', 'scripts/release-build.sh')}


def reserve():
    assert shutil.disk_usage(RUN).free >= DATA_RESERVE
    assert shutil.disk_usage('/').free >= ROOT_RESERVE
    allocated = int(subprocess.check_output(['du', '-skx', RUN], timeout=30).split()[0]) * 1024
    assert allocated <= WORKSPACE_LIMIT
    return allocated


def save(report):
    draft = RECEIPTS / 'release-status.tmp'
    draft.write_text(json.dumps(report, indent=2) + '\n')
    draft.replace(RECEIPTS / 'release-status.json')


def main():
    conformance = runpy.run_path(str(QUALITY))
    subject = conformance['SOURCE']
    inputs = clean(subject)
    assert not TARGET.exists() and not DIST.exists()
    assert not (RUN / 'cargo/registry/src').exists()
    assert Path(ROOT / 'shell-profile').is_symlink()
    log = RECEIPTS / 'release.log'
    argv = [
        'nix', 'develop', '--offline', '--no-write-lock-file', '--option', 'max-jobs', '2',
        '--option', 'fallback', 'false', '--command', 'bash', '-c',
        'set -euo pipefail\n'
        'printf "source tree %s\\n" "$(git rev-parse HEAD^{tree})"\n'
        'scripts/release-check.sh "$1"\n'
        '(cd "$1" && sha256sum --check --strict SHA256SUMS)\n',
        'run-release-check', str(DIST),
    ]
    supplied_env = {
        'LC_ALL': 'C', 'TZ': 'UTC', 'RUST_TEST_THREADS': '1',
        'GIT_NO_LAZY_FETCH': '1', 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null',
        'CARGO_HOME': str(RUN / 'cargo'), 'CARGO_TARGET_DIR': str(TARGET), 'TMPDIR': str(RUN / 'tmp'),
        'CARGO_NET_OFFLINE': 'true', 'CARGO_INCREMENTAL': '0', 'CARGO_BUILD_JOBS': '2',
        'CARGO_PROFILE_DEV_DEBUG': '0', 'CARGO_PROFILE_TEST_DEBUG': '0',
        'CARGO_PROFILE_DEV_OPT_LEVEL': '1', 'CARGO_PROFILE_TEST_OPT_LEVEL': '1',
        'PYTHONDONTWRITEBYTECODE': '1',
    }
    run_env = {name: os.environ[name] for name in ('PATH', 'HOME', 'USER', 'NIX_REMOTE') if name in os.environ}
    run_env.update(supplied_env)
    maximum = reserve()
    report = {
        'source': subject, 'inputs': inputs, 'shell_profile': str((ROOT / 'shell-profile').resolve(strict=True)),
        'argv': argv, 'environment': supplied_env, 'empty_build_directories': True,
        'max_workspace_bytes': maximum, 'limits': {'wall_seconds': WALL_LIMIT,
        'workspace_bytes': WORKSPACE_LIMIT, 'data_reserve_bytes': DATA_RESERVE, 'root_reserve_bytes': ROOT_RESERVE},
    }
    start = time.monotonic()
    with log.open('xb') as output:
        with subprocess.Popen(argv, cwd=SOURCE, env=run_env, stdout=output, stderr=subprocess.STDOUT,
                              stdin=subprocess.DEVNULL, start_new_session=True) as proc:
            report.update(status='running', pid=proc.pid, start_epoch=time.time(), stop=None)
            save(report)
            try:
                while True:
                    try:
                        report['exit'] = proc.wait(timeout=30)
                        break
                    except subprocess.TimeoutExpired:
                        try:
                            assert time.monotonic() - start < WALL_LIMIT
                            maximum = max(maximum, reserve())
                        except AssertionError as error:
                            raise RuntimeError('release-check resource limit reached') from error
                        report['max_workspace_bytes'] = maximum
                        save(report)
            except BaseException as error:
                report['stop'] = str(error)
                os.killpg(proc.pid, signal.SIGTERM)
                try:
                    report['exit'] = proc.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    report['exit'] = proc.wait(timeout=15)
    report.update(status='failed' if report['exit'] or report['stop'] else 'passed', log=digest(log),
                  elapsed_seconds=time.monotonic() - start)
    try:
        report['unchanged_source'] = clean(subject) == inputs
        assert report['unchanged_source']
        if report['status'] == 'passed':
            text = log.read_text()
            lines = text.splitlines()
            start = lines.index(f"source tree {subject['tree']}")
            finish = lines.index('gates: OK', start)
            gate_log = [lines[start], *[line for line in lines[start + 1:finish + 1]
                                       if not line.startswith('release-check:')]]
            report['gates'] = conformance['canonical_counts']('\n'.join(gate_log))
            assert f'release-check: OK ({DIST})' in lines
            report['artifacts'] = {file.name: digest(file) for file in sorted(DIST.iterdir())}
            assert len(report['artifacts']) == 4
            report['matches_qualified_checksums'] = ((DIST / 'SHA256SUMS').read_bytes() ==
                    (RUN / 'inputs/qualified-SHA256SUMS').read_bytes())
            assert report['matches_qualified_checksums'], 'official shell package differs from the qualified package'
    except Exception as error:
        report.update(status='failed', verification_error=str(error) or type(error).__name__)
    save(report)
    print(json.dumps(report, indent=2))
    if report['status'] != 'passed':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
