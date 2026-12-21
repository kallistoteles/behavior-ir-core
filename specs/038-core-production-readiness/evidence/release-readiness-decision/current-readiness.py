"""Reproduce the production hold decision for the selected Core release evidence."""

import argparse
import copy
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tarfile
import tempfile

REVISION = '24944450080956ca84e217179861324b92242701'
MODEL_REVISION = 'eda0341fe1d539d92ade0a6a12ccb54e4fd809e9'
MODEL_CONSUMER = 'evidence/release-model-consumer/'
ADOPTION_REVISION = 'cebd44be1f3389037600308f43e594ad861abad9'
MODEL_ADOPTION = 'evidence/release-model-consumer-adoption/'
SPEC = 'specs/038-core-production-readiness'
PREVIOUS = 'evidence/release-archived-uniqueness/'
PATCHED = 'evidence/release-patched-package/'
REBUILT = 'evidence/release-published-rebuild/'
DEPLOY = 'evidence/release-patched-deployment/'
ENOSPC = 'evidence/release-journal-enospc/'
HANDOFF = 'evidence/release-migration-continuation-head/'
LIMIT = 65_000_000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def binding(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def gate_binding(raw, pin, name):
    require(binding(raw) == {key: pin[key] for key in ('bytes', 'sha256')}, f'{name} binding differs')


def read(repo, name, revision=REVISION):
    return subprocess.check_output(['git', '-C', repo, 'show', f'{revision}:{SPEC}/{name}'],
                                   env=dict(os.environ, GIT_NO_LAZY_FETCH='1'), timeout=45)


def load(path):
    return json.loads(path.read_bytes())


def fits_source(record, subject):
    require({key: record[key] for key in ('commit', 'tree')} == subject,
            'evidence belongs to a different source tree')


def unpack(repo, folder, archive_name, manifest_name, root, subject):
    manifest_bytes = read(repo, folder + manifest_name)
    manifest = json.loads(manifest_bytes)
    fits_source(manifest['source'], subject)
    extract_evidence(read(repo, folder + archive_name), manifest, folder + archive_name, root)
    return manifest, binding(manifest_bytes)


def extract_evidence(packed, manifest, archive_name, root):
    gate_binding(packed, manifest['archive'], archive_name)
    root.mkdir()
    with tarfile.open(fileobj=io.BytesIO(packed), mode='r:xz') as tar:
        listed = tar.getmembers()
        require(len(listed) == len({row.name for row in listed}), 'archive contains duplicate member names')
        require(all((row.isfile() or row.isdir()) and not Path(row.name).is_absolute()
                    and '..' not in Path(row.name).parts for row in listed),
                'archive contains unexpected path or file type')
        member_count = manifest.get('members', manifest['archive'].get('members'))
        if member_count is not None:
            require(sum(row.isfile() for row in listed) == member_count, 'archive member count differs')
        tar.extractall(root, filter='data')
    if 'files' in manifest:
        actual = {path.relative_to(root).as_posix(): binding(path.read_bytes()) for path in root.rglob('*')
                  if path.is_file()}
        require(actual == manifest['files'], 'archive file inventory differs')


def execute(root, *argv, timeout=60):
    result = subprocess.run([sys.executable, '-B', *argv], cwd=root, stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=timeout)
    require(result.returncode == 0 and not result.stderr,
            f'{Path(argv[0]).name} failed: {result.stderr.decode(errors="replace").strip()}')
    return result.stdout


def compare_dist(dist, expected):
    actual = {file.name: binding(file.read_bytes()) for file in dist.iterdir() if file.is_file()}
    require(actual == expected and len(list(dist.iterdir())) == len(expected),
            'distribution does not match the selected release package')


def restore_source(package, unpacked, receipt, repo, subject):
    archive_path = package / 'patched-source.tar.gz'
    source_bytes = read(repo, PATCHED + 'patched-source.tar.gz')
    gate_binding(source_bytes, receipt['source_archive']['archive'], 'published source archive')
    require(archive_path.read_bytes() == source_bytes, 'candidate package contains a different source archive')
    unpacked.mkdir()
    with tarfile.open(archive_path, 'r:gz') as tar:
        require(sorted(tar.getnames()) == ['candidate-source.pack', 'restore-source.py', 'source-manifest.json'],
                'unexpected source archive files')
        tar.extractall(unpacked, filter='data')
    checkout = unpacked / 'source'
    restored = execute(unpacked, 'restore-source.py', checkout)
    expected = f"{subject['commit']} {subject['tree']} 1687 tracked files\n".encode()
    require(restored == expected, 'freshly restored source differs from the release')
    return binding(source_bytes)


def stage_selection(repo, staging, document):
    selected = document['selected_release_campaign']
    names = {selected[key]['path'] for key in ('kit', 'kit_manifest', 'release_manifest')}
    names.update(selected['reviewers'])
    for guest in selected['observed_guest_environments'].values():
        names.update((guest['manifest'], guest['archive']))
    names.update(('inputs/performance.json', 'inputs/verify-performance-campaign.py'))
    for name in sorted(names):
        path = staging / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(read(repo, name))
    return runpy.run_path(str(staging / 'inputs/verify-performance-campaign.py'))['verify']


def check_controls(repo, staging, verify, document, release):
    results = []
    for name, message in (
        ('relabeled-guest', 'Guest receipt must keep its diagnostic scope'),
        ('dropped-repeat', 'Frozen trial order differs'),
        ('changed-latency-limit', 'Frozen latency threshold differs'),
    ):
        modified = copy.deepcopy(document)
        candidate = modified['selected_release_campaign']
        if name == 'relabeled-guest':
            for guest in candidate['observed_guest_environments'].values():
                guest['diagnostic_guest_only'] = False
        elif name == 'dropped-repeat':
            candidate['resident_trials'].pop()
        else:
            modified['statistics']['p95_limit_ns'] = LIMIT + 1
        try:
            verify(staging, modified)
        except ValueError as error:
            require(str(error) == message, f'{name} failed for an unexpected reason: {error}')
            results.append(name)
        else:
            raise ValueError(f'{name} evidence was accepted')
    previous = read(repo, PREVIOUS + 'release-manifest.json')
    require(json.loads(previous)['commit'] != release['source']['commit'],
            'predecessor control must identify a separate source')
    try:
        gate_binding(previous, release['release_dist']['release-manifest.json'], 'predecessor release manifest')
    except ValueError:
        results.append('predecessor-release-manifest')
    else:
        raise ValueError('predecessor release manifest was accepted')
    return results


def review_recent(repo, root, subject, endpoint, lean):
    root.mkdir()
    entries = [
        ('ordered-query-fallback', 'ordered-query-fallback', ('verify.py', '.'),
         'result.json', 'verification', ('steps_per_run', 'counts_per_run', 'repetitions', 'controls_refused')),
        ('storage-isolation', 'storage-isolation', ('analyze.py', '.'),
         'analysis.json', None, ('products', 'observations', 'restarts_without_append', 'production_qualification')),
        ('journal-inventory', 'journal-inventory', ('verify.py', '.'),
         'analysis.json', None, ('restores_per_run', 'repetitions', 'root_outcomes_per_run',
                                 'native_guard_blocks_checked', 'changed_native_gate_rejected')),
        ('device-snapshot-review', 'device-snapshot-review', ('check_snapshots.py', 'verify-device-recovery.py'),
         'checks.json', None, ('native_snapshots', 'controls_refused', 'production_device_qualification')),
        ('large-lifecycle', 'large-lifecycle', ('review.py', '.'),
         'results.json', None, ('verified_events', 'command_occurrences', 'restart_processes',
                                'delivery_failures', 'overlap_product_files', 'guest_only')),
        ('migration-byte-delivery', 'migration-byte-delivery', ('verify.py', '.'),
         'results.json', None, ('migration_routes', 'schedules_per_run', 'delivery_failures_per_run',
                                'fresh_process_recoveries_per_run', 'repetitions', 'controls_refused')),
    ]
    reviewed = {}
    for folder, archive, command, recorded, subfield, fields in entries:
        local = root / folder
        manifest, pin = unpack(repo, f'evidence/release-{folder}/', archive + '.tar.xz',
                               'manifest.json', local, subject)
        replayed = json.loads(execute(local, *command))
        expected = manifest[subfield] if subfield else {key: manifest[key] for key in replayed}
        require(replayed == expected == load(local / recorded), f'{folder} evidence does not reproduce')
        summary = {field: replayed[field] for field in fields}
        if 'endpoint' in replayed:
            require(replayed['endpoint'] == endpoint, 'recent timing evidence uses a different endpoint')
        if folder in ('journal-inventory', 'migration-byte-delivery'):
            kernel = load(local / 'kernel.json')
            require(kernel == manifest['kernel'], f'{folder} proof receipt differs')
            if lean:
                fresh = json.loads(execute(local, 'check_kernel.py', '--lean', lean, timeout=120))
                require(fresh == kernel, f'{folder} kernel replay differs')
            summary['kernel'] = {'checked_theorems': kernel['checked_theorems'],
                                 'review': 'fresh-replay' if lean else 'recorded'}
        summary['manifest'] = pin
        reviewed[folder] = summary
    return reviewed


def review_source_catalog(repo, source):
    name = 'coverage-release-candidate.json.gz'
    packed = read(repo, name, MODEL_REVISION)
    catalog = json.loads(gzip.decompress(packed))
    require(catalog['format'] == 'core038.source-coverage-inventory.v2', 'source catalog format differs')
    counts = {}
    for group in ('source_files', 'schemas', 'linked_sources'):
        entries = catalog[group]
        paths = {Path(row['path']) for row in entries}
        require(len(paths) == len(entries), f'{group} has repeated catalog paths')
        shipped = 0
        for row in entries:
            relative = Path(row['path'])
            require(relative.parts and not relative.is_absolute() and '..' not in relative.parts,
                    'source catalog path escapes')
            if group == 'linked_sources' and relative.parts[0] == 'specs':
                continue
            path = source / relative
            require(path.resolve(strict=True).is_relative_to(source), f'{relative} escapes the candidate source')
            gate_binding(path.read_bytes(), row, f'{relative} source catalog')
            shipped += 1
        counts[group] = shipped
    require(counts['source_files'] == catalog['summary']['rust_source_files'] and
            counts['schemas'] == catalog['summary']['schemas'] and
            len(catalog['families']) == catalog['summary']['families'], 'source catalog counts differ')
    return {'shipped_paths': counts, 'families': len(catalog['families']),
            'linked_research_paths': len(catalog['linked_sources']) - counts['linked_sources'],
            'catalog': binding(packed)}


def check_consumer_artifacts(root, manifest, subject, release_dist):
    require(manifest['candidate'] == subject['commit'], 'model consumer used a different Core source')
    package_names = {'behavior-core', 'behavior-engine', 'behavior-store', 'behavior-verify'}
    for arm, commit in (('baseline', manifest['baseline']), ('candidate', subject['commit'])):
        pin = load(root / f'{arm}-pin.json')
        require(pin['commit'] == commit, f'{arm} model consumer pin differs')
        library_source = f"git+{pin['repository']}?rev={commit}#{commit}"
        build = manifest['arms'][arm]
        require(build['core_packages'] == dict.fromkeys(package_names, library_source),
                f'{arm} model consumer library sources differ')
        for role, key in (('cli', 'cli_sha256'), ('conformance', 'conformance_asset_sha256')):
            asset = pin['assets'][role]
            require(asset['sha256'] == build[key], f'{arm} model consumer {role} binding differs')
            if arm == 'candidate':
                require(asset['sha256'] == release_dist[asset['file']]['sha256'],
                        f'model consumer used a different candidate {role}')


def review_model_consumer(repo, root, subject, release_dist):
    folder = MODEL_CONSUMER
    raw_manifest = read(repo, folder + 'summary.json', MODEL_REVISION)
    manifest = json.loads(raw_manifest)
    packed = read(repo, folder + 'ecosystem-comparison.tar.xz', MODEL_REVISION)
    extract_evidence(packed, manifest, folder + 'ecosystem-comparison.tar.xz', root)
    require(manifest == {**load(root / 'summary.json'), 'archive': binding(packed)},
            'model comparison manifest and archived result differ')
    check_consumer_artifacts(root, manifest, subject, release_dist)
    patch = read(repo, folder + 'consumer-backend-contract.patch', MODEL_REVISION)
    require((root / 'consumer-backend-contract.patch').read_bytes() == patch,
            'reviewed model consumer patch differs')
    replay = json.loads(execute(root, 'compare_consumer.py', '.'))
    require(all(manifest[key] == value for key, value in replay.items()), 'model consumer replay differs')
    require(manifest['release_qualification'] is False, 'model consumer claims release qualification')
    adoption = review_model_adoption(repo, root, root.parent / 'model-adoption', manifest)
    return {**replay, 'evidence_revision': MODEL_REVISION, 'manifest': binding(raw_manifest),
            'backend_contract_patch': binding(patch), 'isolated_adoption': adoption}


def review_model_adoption(repo, comparison, root, comparison_manifest):
    raw_manifest = read(repo, MODEL_ADOPTION + 'manifest.json', ADOPTION_REVISION)
    manifest = json.loads(raw_manifest)
    packed = read(repo, MODEL_ADOPTION + 'consumer-adoption.tar.xz', ADOPTION_REVISION)
    extract_evidence(packed, manifest, MODEL_ADOPTION + 'consumer-adoption.tar.xz', root)
    require(load(root / 'adoption-inputs.json') == manifest['inputs'], 'consumer adoption inputs differ')
    replayed = json.loads(execute(root, 'verify-adoption.py', comparison, root))
    require(replayed == load(root / 'result.json') == manifest['result'], 'consumer adoption replay differs')
    require(replayed['consumer'] == comparison_manifest['consumer'] and
            replayed['candidate'] == comparison_manifest['candidate'], 'consumer adoption used a different checkout')
    require(replayed['release_qualification'] is False, 'consumer adoption claims release qualification')
    return {**replayed, 'evidence_revision': ADOPTION_REVISION, 'manifest': binding(raw_manifest)}


def audit(repo, root, checked_dist, lean=None):
    document = json.loads(read(repo, 'inputs/performance.json'))
    selected = document['selected_release_campaign']
    subject = selected['subject']
    require(selected['production_host_qualification'] == 'pending', 'unexpected deployment qualification state')
    require(document['statistics']['p95_limit_ns'] == LIMIT and document['statistics']['per_cell_acceptance'],
            'production latency gate differs')
    require(selected['profile']['completion'] == 'LegacySync', 'completion contract differs')
    package = root / 'package'
    name = json.loads(read(repo, PATCHED + 'manifest.json'))['archive']['file']
    release, release_pin = unpack(repo, PATCHED, name, 'manifest.json', package, subject)
    dist = (checked_dist or package / 'dist').resolve()
    compare_dist(dist, release['release_dist'])
    candidate_result = load(package / 'result.json')
    require(json.loads(execute(package, 'audit.py')) == candidate_result == {
        k: v for k, v in release.items() if k != 'archive'}, 'canonical quality and package results differ')
    restored_source = restore_source(package, root / 'restored', release, repo, subject)
    catalog = review_source_catalog(repo, root / 'restored/source')

    rebuild, rebuild_pin = unpack(repo, REBUILT, 'published-rebuild.tar.xz', 'manifest.json', root / 'rebuild', subject)
    rerun = json.loads(execute(root / 'rebuild', 'verify.py', '--dist', dist))
    require(rerun == load(root / 'rebuild/results.json') and all(rebuild[key] == value for key, value in rerun.items()),
            'fresh rebuild and official release comparison differs')

    staged = root / 'selection'
    verifier = stage_selection(repo, staged, document)
    frozen = verifier(staged, document)
    require(frozen == json.loads(read(repo, DEPLOY + 'staged-selection.json')), 'selected deployment scope differs')
    require((staged / selected['release_manifest']['path']).read_bytes() == (dist / 'release-manifest.json').read_bytes(),
            'qualification kit and selected release manifest differ')
    guest, guest_pin = unpack(repo, DEPLOY, 'guest-rehearsal.tar.xz', 'guest-rehearsal.json', root / 'guest', subject)
    require(guest['diagnostic_guest_only'] is True and guest['endpoint'] == frozen['endpoint'],
            'guest report uses a different endpoint or authority')
    recomputed = json.loads(execute(root / 'guest', 'recompute.py'))
    require(recomputed == load(root / 'guest/results.json') == guest['checks'], 'guest timing recomputation differs')
    compile_receipt = load(root / 'guest/binding.json')
    fits_source(compile_receipt['source'], subject)
    require(compile_receipt['endpoint'] == frozen['endpoint'] and compile_receipt['source_archive'] == restored_source,
            'resident endpoint was built from a different source archive')

    storage, storage_pin = unpack(repo, ENOSPC, 'journal-enospc.tar.xz', 'manifest.json', root / 'storage', subject)
    migration, migration_pin = unpack(repo, HANDOFF, 'migration-continuation-head.tar.xz', 'manifest.json',
                                      root / 'handoff', subject)
    for label, recorded, summary in (('storage', 'audit-result.json', storage), ('handoff', 'result.json', migration)):
        reproduced = json.loads(execute(root / label, 'audit.py'))
        require(reproduced == load(root / label / recorded) and all(summary[key] == value for key, value in reproduced.items()),
                f'{label} evidence does not reproduce')
    pressure = load(root / 'storage/source-binding.json')
    require(pressure['candidate_source_archive'] == restored_source and pressure['native_kit_endpoint'] == frozen['endpoint'],
            'storage-full rehearsal uses a different candidate endpoint')

    acceptance = read(repo, 'readiness.md').decode()
    tasks = read(repo, 'tasks.md').decode()
    require('Production release remains on hold.' in acceptance, 'pinned release decision is not on hold')
    task_rows = re.findall(r'^- \[([ xX])\] (T04[0-9]|T039|T050|T051)\b', tasks, re.M)
    require(len(task_rows) == 13 and {task: tick for tick, task in task_rows} == {
        f'T{number:03}': ' ' for number in range(39, 52)},
            'a pinned release requirement is missing or its completion changed')
    controls = check_controls(repo, staged, verifier, document, release)
    recent = review_recent(repo, root / 'recent', subject, frozen['endpoint'], lean)
    model_consumer = review_model_consumer(repo, root / 'model-consumer', subject, release['release_dist'])
    gates = release['canonical_quality_gates']
    latency = recomputed['guest']
    return {
        'evidence_revision': REVISION, 'source': subject, 'production_release': 'hold',
        'package': {'quality_gates': len(gates), 'workspace_tests': gates['cargo test']['passed'],
                    'consumer_tests': gates['external consumer']['passed'], 'release_steps': len(release['release_steps']),
                    'restored_tracked_files': 1687, 'locked_rebuild_artifacts': len(rerun['release_artifacts']),
                    'exact_cli_cases': rerun['cli_cases'], 'historical_replays': release['historical_replay']['records']},
        'deployment': {'status': 'pending', 'completion': 'LegacySync', 'p95_limit_ns': LIMIT,
                       'guest_only': True, 'p95_ns': latency['p95_ns'], 'guest_trials_passing': latency['passing'],
                       'exact_products': recomputed['products'], 'prefix_and_resident_restarts':
                           recomputed['prefix_restarts'] + recomputed['resident_restarts'],
                       'physical_interruption': 'pending'},
        'scoped_correctness': {'storage_full_cases_per_run': storage['attempts_per_run'],
                               'storage_full_runs': storage['native_runs'], 'migration_cases': migration['route_comparisons'],
                               'migration_kernel_roots': migration['proof_roots']},
        'source_catalog': catalog,
        'recent_evidence': recent,
        'model_consumer': model_consumer,
        'whole_source_roots': {f'P{i}': 'open' for i in range(1, 9)},
        'independent_final_acceptance': 'pending', 'evidence_controls_refused': controls,
        'manifest_bindings': {'package': release_pin, 'rebuild': rebuild_pin, 'guest': guest_pin,
                              'storage_full': storage_pin, 'migration_handoff': migration_pin},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path.cwd(), help='checkout containing the pinned evidence commit')
    parser.add_argument('--dist', type=Path, help='optional extracted four-file distribution to verify')
    parser.add_argument('--lean', type=Path, help='run the two recent scoped kernel checks using this Lean 4.30.0 executable')
    args = parser.parse_args()
    try:
        if not __debug__:
            raise ValueError('run Python with assertions enabled')
        with tempfile.TemporaryDirectory(prefix='core038-current-release-decision-') as name:
            lean = args.lean.resolve(strict=True) if args.lean else None
            report = audit(args.repo.resolve(strict=True), Path(name), args.dist, lean)
    except (OSError, ValueError, KeyError, TypeError, tarfile.TarError, subprocess.SubprocessError) as error:
        parser.exit(1, f'Core readiness evidence failed verification. {error}\n')
    print(json.dumps(report, indent=2, sort_keys=True))
    return 2


if __name__ == '__main__':
    raise SystemExit(main())
