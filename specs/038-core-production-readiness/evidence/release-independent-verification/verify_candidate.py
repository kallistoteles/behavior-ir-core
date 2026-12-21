"""Reproduce the published Core candidate evidence in a new directory."""

import argparse
from hashlib import sha256
import io
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tarfile


REVISION = '2ce432df181fd37826e669b41a9ca411b937af75'
SPEC = 'specs/038-core-production-readiness/'
SOURCE = {'commit': '5d4e3c5a577e9419ea7337163afbbe7a9889e3ef',
          'tree': '3071b6b162bee496eb075737a2b9c31be7c64d3d'}
ARCHIVED = 'evidence/release-archived-uniqueness/'
REPLAY_LEAN = '4.36.0-rc2, x86_64-unknown-linux-gnu, commit b35cb10cf2ced51a2fd1880cfdbf75c71ab7a35a'
CORE_LEAN = 'version 4.30.0, commit v4.30.0'
PKG = 'behavior-0.16.0-x86_64-linux-musl'
PYTHON = Path(sys.executable).absolute()


def check(condition, message):
    if not condition:
        raise ValueError(message)


def binding(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def load(path):
    return json.loads(path.read_bytes())


def command(argv, cwd, timeout=180):
    env = dict(os.environ, LC_ALL='C', TZ='UTC', PYTHONNOUSERSITE='1', PYTHONHASHSEED='0',
               GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0')
    env.pop('LEAN_PATH', None)
    process = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, timeout=timeout)
    if process.returncode:
        message = (process.stdout + process.stderr).decode(errors='replace')[-3500:]
        raise RuntimeError(f'{Path(str(argv[0])).name} exited {process.returncode}\n{message}')
    return process.stdout


class Evidence:
    def __init__(self, repository, work):
        self.repository = repository
        self.work = work
        self.bytes = {}

    def read(self, path):
        if path not in self.bytes:
            self.bytes[path] = command(
                ['git', 'show', REVISION + ':' + SPEC + path], self.repository, timeout=90
            )
        return self.bytes[path]

    def write(self, path):
        output = self.work / 'published' / path
        output.parent.mkdir(exist_ok=True, parents=True)
        output.write_bytes(self.read(path))
        return output

    def packet(self, directory, name, suffix='tar.gz'):
        manifest_path = f'evidence/{directory}/{name}.json'
        manifest = json.loads(self.read(manifest_path))
        if 'source' in manifest:
            subject = manifest['source']
            if 'current' in subject:
                subject = subject['current']
            check(all(subject.get(key) == value for key, value in SOURCE.items()),
                  f'{name} uses a different source')
        raw = self.read(f'evidence/{directory}/{name}.{suffix}')
        check(binding(raw) == manifest['archive'], f'{name} archive binding differs')
        return unpack(raw, self.work / name, manifest['files'])

    def restore_source(self):
        raw = self.read(ARCHIVED + 'archived-uniqueness-source.tar.gz')
        directory = unpack(raw, self.work / 'source-inputs',
                           names={'candidate-source.pack', 'source-manifest.json', 'restore-source.py'})
        restored = self.work / 'source'
        output = command([PYTHON, '-B', directory / 'restore-source.py', restored], directory)
        check(output.decode().split() == [*SOURCE.values(), '1687', 'tracked', 'files'],
              'Restored source identity differs')
        return restored


def unpack(raw, target, receipts=None, *, names=None):
    target.mkdir()
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        members = archive.getmembers()
        expected = set(receipts) if receipts is not None else names
        check(len(members) == len(expected) and {member.name for member in members} == expected,
              f'Archive member set differs for {target.name}')
        for member in members:
            relative = PurePosixPath(member.name)
            check(member.isfile() and relative.parts and not relative.is_absolute() and '..' not in relative.parts
                  and member.name == '/'.join(relative.parts), f'Unsafe archive member in {target.name}')
            if receipts is not None:
                check(member.size == receipts[member.name]['bytes'], f'Unexpected size for {member.name}')
            data = archive.extractfile(member).read()
            if receipts is not None:
                check(binding(data) == receipts[member.name], f'Unexpected bytes for {member.name}')
            output = target.joinpath(*relative.parts)
            output.parent.mkdir(parents=True, exist_ok=True)
            with output.open('xb') as stream:
                stream.write(data)
    return target


def invoke(directory, script, *args, expected=None, timeout=180):
    raw = command([PYTHON, '-B', directory / script, *args], directory, timeout)
    if expected is not None:
        check(raw == (directory / expected).read_bytes(), f'{directory.name} recomputation differs')
    return json.loads(raw)


def prepare_dist(dist, work):
    stage = work / 'dist'
    stage.mkdir()
    names = {PKG, 'SHA256SUMS', 'release-manifest.json', 'behavior-conformance-0.16.0.tar.gz'}
    check({member.name for member in dist.iterdir()} == names, 'Unexpected build output inventory')
    for name in sorted(names):
        source = dist / name
        check(source.is_file() and not source.is_symlink(), f'Unexpected output type for {name}')
        target = stage / name
        target.write_bytes(source.read_bytes())
        if name == PKG:
            target.chmod(0o700)
    return stage


def verify_release(evidence, dist, source, options):
    names = {'SHA256SUMS', 'comparison.json', 'provenance.json', 'release-manifest.json',
             'release-status.json', 'release.log', 'verify.py'}
    continuous = unpack(evidence.read(ARCHIVED + 'continuous-locked-run.tar.gz'),
                        evidence.work / 'continuous-locked-run', names=names)
    manifest = ARCHIVED + 'release-manifest.json'
    checksums = ARCHIVED + 'SHA256SUMS'
    for name, path in (('release-manifest.json', manifest), ('SHA256SUMS', checksums)):
        check(evidence.read(path) == (continuous / name).read_bytes() == (dist / name).read_bytes(),
              f'Package binding differs for {name}')
    locked = invoke(continuous, 'verify.py', continuous, '--dist', dist)
    path = evidence.write(ARCHIVED + 'verify-archived-uniqueness.py')
    original = evidence.write(ARCHIVED + 'archived-uniqueness.tar.xz')
    receipt = evidence.write(ARCHIVED + 'archived-uniqueness.json')
    replay = invoke(path.parent, path.name, original, receipt, '--clis', options.v012,
                    options.earlier_cli, dist / PKG, '--lean', options.legacy_lean,
                    '--source', source, '--solver', options.solver, timeout=430)
    check(replay['linked_cli_reproduction'] is True, 'Archive CLI comparison did not run')
    check(replay['public_corpus']['exact_cases'] == 433, 'Frozen public corpus coverage differs')
    return {'locked_release': locked, 'archived_replay': replay}


def verify_proofs(evidence, source, lean):
    compiler = evidence.packet('release-compiler-impact', 'release-compiler-impact')
    captures = evidence.work / 'compiler-captures'
    command([PYTHON, '-B', compiler / 'materialize.py', captures], compiler, timeout=180)
    compiled = invoke(compiler, 'verify.py', captures, timeout=200)
    current = captures / 'current'
    rows = [('local-overlay', '--compiler-captures', current),
            ('reference-integrity', '--compiler-capture', current / 'behavior-store.txt'),
            ('selected-count', '--compiler-capture', current / 'behavior-core.txt'),
            ('prepared-carry', '--compiler-captures', current)]
    formal = {}
    for name, flag, capture in rows:
        directory = evidence.packet('release-' + name, name)
        result = invoke(directory, 'verify.py', '--lean', lean, '--source', source,
                        flag, capture, expected='results.json', timeout=200)
        check(result['source'] == SOURCE, f'{name} result uses a different source')
        formal[name] = result['proof']
    for name, capture in (('recovery-provenance', 'behavior-store.txt'), ('core-retained-reuse', 'behavior-core.txt')):
        directory = evidence.packet('release-' + name, name)
        result = invoke(directory, 'verify.py', '--lean', lean, '--fresh-capture',
                        current / capture, expected='results.json', timeout=200)
        check(result['source'] == SOURCE, f'{name} result uses a different source')
        formal[name] = result['proof']
    return {'compiler_comparison': compiled, 'proofs': formal}


def verify_guest(evidence):
    contract_path = evidence.write('inputs/performance.json')
    verifier = evidence.write('inputs/verify-performance-campaign.py')
    selection = load(contract_path)['selected_release_campaign']
    for key in ('kit', 'kit_manifest', 'release_manifest'):
        evidence.write(selection[key]['path'])
    for path in selection['reviewers']:
        evidence.write(path)
    for label, receipt in selection['observed_guest_environments'].items():
        evidence.write(receipt['manifest'])
        evidence.write(receipt['archive'])
    contract = invoke(verifier.parent, verifier.name, '--contract', contract_path)
    check(contract['subject'] == SOURCE and contract['p95_limit_ns'] == 65_000_000,
          'Frozen deployment selection changed')
    headroom = evidence.packet('release-archived-uniqueness', 'resident-latency-headroom', 'tar.xz')
    cases = invoke(headroom, 'analyze_headroom.py', 'first', 'repeat', 'observed', expected='analysis.json')
    latest = {}
    for name in ('matched-resident', 'matched-commit-phases'):
        directory = evidence.packet('release-' + name, name)
        result = invoke(directory, 'analyze.py', 'guest', expected='analysis.json')
        check(result['qualification'] is False, 'Diagnostic guest evidence grants qualification')
        latest[name] = {
            'products': result['compared_products'], 'observations': result['compared_observations'],
            'restarts': result['exact_restarts'],
            'p95_ns': {case: item['p95_ns'] for case, item in result['trials'].items()},
        }
    return {'contract': contract,
            'unchanged_guest_latency': {case: result['latency'] for case, result in cases['runs'].items()},
            'matched_guest_diagnostics': latest}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('repo', 'work', 'dist', 'lean', 'legacy-lean', 'v012', 'earlier-cli', 'solver'):
        parser.add_argument('--' + name, type=lambda value: Path(value).absolute(), required=True)
    options = parser.parse_args()
    check(options.work.parent.is_dir(), 'Use a new directory under an existing owned path')
    options.work.mkdir(mode=0o700)
    evidence = Evidence(options.repo, options.work)
    new_version = command([options.lean, '--version'], options.work).decode()
    old_version = command([options.legacy_lean, '--version'], options.work).decode()
    check(CORE_LEAN in new_version and REPLAY_LEAN in old_version, 'Pinned Lean versions are required')
    source = evidence.restore_source()
    dist = prepare_dist(options.dist, options.work)
    release = verify_release(evidence, dist, source, options)
    proofs = verify_proofs(evidence, source, options.lean)
    guest = verify_guest(evidence)
    clean = command(['git', 'status', '--porcelain'], source)
    check(not clean, 'Restored source changed during reproduction')
    print(json.dumps({'evidence_revision': REVISION, 'source': SOURCE, 'restored_tracked_files': 1687,
                      'release': release, 'compiled_and_formal': proofs, 'guest': guest,
                      'production_acceptance': 'open',
                      'remaining': ['complete P1-P8 correspondence', 'production host latency and device interruption',
                                    'independent end-to-end acceptance of the complete release']}, indent=2))


if __name__ == '__main__':
    check(__debug__, 'Run Python with assertions enabled')
    main()
