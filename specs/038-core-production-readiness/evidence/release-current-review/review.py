"""Reproduce the published Core candidate and its accumulated release evidence."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys

EVIDENCE_REVISION = 'fdd267a1d19f7be9a6f5e00222e0445624750be0'
SPEC = 'specs/038-core-production-readiness/'
SOURCE = {'commit': '5d4e3c5a577e9419ea7337163afbbe7a9889e3ef',
          'tree': '3071b6b162bee496eb075737a2b9c31be7c64d3d'}
ARCHIVED = 'evidence/release-archived-uniqueness/'
BASELINE = 'evidence/release-independent-verification/'
DOWNLOAD = 'evidence/release-candidate-download/'
SOURCE_REVIEW = 'evidence/release-source-review/'
PACKAGE = 'behavior-0.16.0-x86_64-linux-musl'
BUNDLE = 'behavior-core-0.16.0-candidate-5d4e3c5a577e-linux-x86_64.tar.xz'


def binding(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def load(path):
    return json.loads(path.read_bytes())


def check(condition, message):
    if not condition:
        raise ValueError(message)


def command(args, work, timeout=180):
    run = subprocess.run(args, cwd=work, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout)
    if run.returncode:
        raise RuntimeError(f'{Path(str(args[0])).name} exited {run.returncode}\n'
                           f'{(run.stdout + run.stderr).decode(errors="replace")[-3500:]}')
    return run.stdout


def git_read(repo, path):
    return command(['git', 'show', EVIDENCE_REVISION + ':' + SPEC + path], repo, timeout=150)


def stage_files(repo, work, manifest, directory):
    out = work / Path(directory).name
    out.mkdir()
    for name, metadata in manifest['files'].items():
        check(name == Path(name).name, 'Unexpected review file path')
        raw = git_read(repo, directory + name)
        check(binding(raw) == metadata, f'Changed file in {directory}{name}')
        (out / name).write_bytes(raw)
    return out


def invoke(directory, script, *args, timeout=200):
    return json.loads(command([sys.executable, '-B', directory / script, *args], directory, timeout))


def downloadable(repo, work):
    directory = work / 'download'
    directory.mkdir()
    code = git_read(repo, DOWNLOAD + 'verify.py')
    (directory / 'verify.py').write_bytes(code)
    verifier = runpy.run_path(str(directory / 'verify.py'))
    bundle = git_read(repo, DOWNLOAD + BUNDLE)
    index = json.loads(git_read(repo, DOWNLOAD + 'download.json'))
    official = git_read(repo, ARCHIVED + 'release-manifest.json')
    sums = git_read(repo, ARCHIVED + 'SHA256SUMS')
    result = verifier['verify'](bundle, index, official, sums)
    published = json.loads(git_read(repo, DOWNLOAD + 'results.json'))
    check(result == published['download_review'], 'Candidate download behavior changed')
    dist = work / 'dist'
    dist.mkdir()
    for name, raw in verifier['package_members'](bundle, index).items():
        file = dist / name
        file.write_bytes(raw)
        if name == PACKAGE:
            file.chmod(0o700)
    return dist, result


def baseline(options, dist):
    repo, work = options.repo, options.work
    metadata = json.loads(git_read(repo, BASELINE + 'manifest.json'))
    check(metadata['source'] == SOURCE, 'Different baseline source')
    staged = stage_files(repo, work, metadata, BASELINE)
    prepared = work / 'baseline'
    if options.reproduced_baseline:
        previous = options.reproduced_baseline
        prepared = previous / 'baseline'
        result = load(previous / 'baseline.json')
        source = prepared / 'source'
        coords = command(['git', 'rev-parse', 'HEAD', 'HEAD^{tree}'], source).decode().splitlines()
        check(coords == list(SOURCE.values()) and command(['git', 'status', '--porcelain'], source) == b'',
              'Previously restored source changed')
        capture = prepared / 'release-compiler-impact/capture-receipts.json'
        expected = json.loads(git_read(repo, 'evidence/release-compiler-impact/release-compiler-impact.json'))
        check(binding(capture.read_bytes()) == expected['files']['capture-receipts.json'],
              'Previously restored compiler receipt changed')
        parts = load(capture)['current']
        for name in ('behavior-core.txt', 'behavior-store.txt'):
            raw = (prepared / 'compiler-captures/current' / name).read_bytes()
            check(binding(raw) == parts[name], f'Previously restored {name} changed')
    else:
        result = invoke(staged, 'verify_candidate.py', '--repo', repo, '--work', prepared,
                        '--dist', dist, '--lean', options.lean, '--legacy-lean', options.legacy_lean,
                        '--v012', options.v012, '--earlier-cli', options.earlier_cli, '--solver', options.solver,
                        '--native-deps', options.candidate_build / 'target-release/release/deps', timeout=1300)
    check(result == load(staged / 'results.json'), 'Baseline independent review changed')
    return staged, result, prepared


def packet(repo, work, unpack, name):
    directory = 'evidence/release-' + name + '/'
    manifest = json.loads(git_read(repo, directory + name + '.json'))
    check(manifest['source'] == SOURCE, f'{name} uses a different source')
    raw = git_read(repo, directory + name + '.tar.xz')
    check(binding(raw) == manifest['archive'], f'{name} archive changed')
    return unpack(raw, work / name, manifest['files']), raw, manifest


def native_binding(harness, options, mode):
    receipt = load(harness / 'build-receipt.json')
    if mode == 'store-upgrade':
        libraries = receipt['libraries']['candidate']
        older = receipt['libraries']['archived']
        target = harness / 'target/release'
        target.mkdir(parents=True)
        (target / 'deps').symlink_to(options.archived_deps, target_is_directory=True)
        for name, meta in older.items():
            check(binding((options.archived_deps / name).read_bytes()) == meta, f'Changed archived library {name}')
    else:
        libraries = receipt['libraries']
    deps = (options.candidate_build / 'source/target/release-build/x86_64-unknown-linux-musl/release/deps'
            if mode == 'shared-recovery-id' else options.candidate_build / 'target-release/release/deps')
    for name, meta in libraries.items():
        check(binding((deps / name).read_bytes()) == meta, f'Changed candidate library {name}')
    script = 'build-probes.sh' if mode == 'store-upgrade' else 'build.sh'
    command(['bash', harness / script, options.candidate_build], harness, timeout=160)


def supplemental(options, dist, staged, prepared):
    repo, work = options.repo, options.work
    source = prepared / 'source'
    capture = prepared / 'compiler-captures/current'
    unpack = runpy.run_path(str(staged / 'verify_candidate.py'))['unpack']
    result = {}

    metadata = json.loads(git_read(repo, SOURCE_REVIEW + 'index.json'))
    check(metadata['candidate_commit'] == SOURCE['commit'] and metadata['tree'] == SOURCE['tree'],
          'The review commit has a different candidate tree')
    reviewed = stage_files(repo, work, metadata, SOURCE_REVIEW)
    result['source_review'] = invoke(reviewed, 'verify.py', '--review-repo', repo, '--candidate', source)
    check(result['source_review'] == load(reviewed / 'results.json'), 'Source review differs')

    root, _, _ = packet(repo, work, unpack, 'uniqueness-first-failure')
    observed = invoke(root, 'verify.py', '--source', source, '--cli', dist / PACKAGE,
                      '--archived', options.v012, '--compiler-capture', capture / 'behavior-core.txt',
                      '--lean', options.lean)
    check(observed == load(root / 'results.json'), 'First-failure evidence differs')
    result['uniqueness_first_failure'] = {'profiles': list(observed['records']),
        'exact_decisions': sum(len(schedules) for cases in observed['records'].values() for schedules in cases.values()),
        'exact_invocation_envelopes': sum(len(schedules) for cases in observed['records'].values() for schedules in cases.values()),
        'kernel': observed['proof']['kernel'],
        'rejected_native_control_profiles': sorted(observed['native_control'])}

    root, _, _ = packet(repo, work, unpack, 'shared-recovery-id')
    archived = invoke(root, 'verify.py', '--compiler-capture', capture / 'behavior-store.txt', '--lean', options.lean)
    check(archived == load(root / 'results.json'), 'Shared-ID proof differs')
    native_binding(root, options, 'shared-recovery-id')
    rerun = invoke(root, 'campaign.py', '--probe', root / 'probe')
    check(rerun['reference'] == load(root / 'cases.json')['reference'], 'Shared-ID reference changed')
    rerun_file = root / 'rerun.json'
    rerun_file.write_text(json.dumps(rerun))
    own = invoke(root, 'campaign.py', '--audit', rerun_file)
    for name in ('scenarios', 'competing_workers', 'fresh_recoveries'):
        check(own[name] == archived['native'][name], 'Shared-ID native coverage differs')
    result['shared_recovery_id'] = {name: own[name] for name in ('scenarios', 'competing_workers', 'fresh_recoveries')}
    result['shared_recovery_id']['kernel'] = archived['fresh_kernel']

    root, _, manifest = packet(repo, work, unpack, 'store-upgrade')
    native_binding(root, options, 'store-upgrade')
    observed = invoke(root, 'verify.py', '--archived-probe', root / 'archived', '--candidate-probe', root / 'candidate',
                      '--archived-cli', options.v012, '--current-cli', dist / PACKAGE)
    check(observed == load(root / 'results.json'), 'Native cross-version Store response differs')
    result['store_upgrade'] = invoke(root, 'verify.py', '--audit', root / 'results.json')
    check(result['store_upgrade'] == manifest['checks'], 'Store upgrade review differs')

    root, _, manifest = packet(repo, work, unpack, 'profile-migration-chain')
    native_binding(root, options, 'profile-migration-chain')
    observed = invoke(root, 'verify.py', '--probe', root / 'probe')
    check(observed == load(root / 'results.json'), 'Native wire migration chain differs')
    result['wire_migration_chain'] = invoke(root, 'verify.py', '--audit', root / 'results.json')
    check(result['wire_migration_chain'] == manifest['checks'], 'Migration chain review differs')

    root, raw, index = packet(repo, work, unpack, 'corrected-lifecycle')
    payload, idx = work / 'corrected-lifecycle.tar.xz', work / 'corrected-lifecycle.json'
    payload.write_bytes(raw)
    idx.write_text(json.dumps(index))
    observed = invoke(root, 'review.py', '--repo', repo, '--packet', payload, '--manifest', idx)
    check(observed == load(root / 'results.json'), 'Composed lifecycle receipt differs')
    native = observed['campaigns']
    result['fault_lifecycle_receipts'] = {
        'verified_events': native['combined']['native']['verified_tip_events'] + native['migration']['native']['events'],
        'performed_delivery_failures': native['combined']['native']['failed_deliveries'] + native['migration']['native']['delivery_failures'],
    }

    root, _, _ = packet(repo, work, unpack, 'root-ext4-repeat')
    observed = invoke(root, 'analyze.py', root)
    check(observed == load(root / 'results.json'), 'Root-volume timing review differs')
    result['root_guest_rehearsals'] = {'first': observed['first_review']['p95_ns'],
        'repeat': observed['repeat_review']['p95_ns'], 'paired_operations': observed['paired_complete_operations'],
        'repeat_latency': observed['repeat_review']['latency']}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('repo', 'work', 'candidate-build', 'archived-deps', 'lean', 'legacy-lean', 'v012',
                 'earlier-cli', 'solver'):
        parser.add_argument('--' + name, type=lambda s: Path(s).absolute(), required=True)
    parser.add_argument('--reproduced-baseline', type=lambda s: Path(s).absolute(),
                        help='reuse the completed earlier review output and its restored baseline directory')
    opt = parser.parse_args()
    check(__debug__, 'Run Python with assertions enabled')
    opt.work.mkdir(mode=0o700)
    dist, delivery = downloadable(opt.repo, opt.work)
    print('Candidate download and packaged CLI checked', file=sys.stderr, flush=True)
    stage, previous, prepared = baseline(opt, dist)
    print('Earlier release evidence checked', file=sys.stderr, flush=True)
    extended = supplemental(opt, dist, stage, prepared)
    print('Additional native and archived release evidence checked', file=sys.stderr, flush=True)
    result = {'source': SOURCE, 'evidence_revision': EVIDENCE_REVISION,
              'download': delivery, 'previous_review': previous, 'additional_evidence': extended,
              'previous_review_input': 'completed independent run' if opt.reproduced_baseline else 'fresh run',
              'production_acceptance': 'open',
              'remaining': previous['remaining']}
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
