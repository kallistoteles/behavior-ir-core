"""Recompute native publication timings and verify the frozen comparison receipts."""

import argparse
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import runpy
from copy import deepcopy
import tarfile
import tempfile

EXCLUDED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json', 'protected-source'}
SOURCE = {'commit': '42003d56d72d38ef83177634b52a956372626cd4',
          'tree': '919aa091db78e3a2331f121c0ccd27f77c0e8010'}
PARTS = {'historical_head_ns', 'safety_snapshot_ns', 'state_export_ns', 'post_state_projection_ns',
         'transition_projection_ns', 'history_json_ns', 'assemble_ns'}
AUDIT = {'reply_read_ns', 'journal_read_decode_ns', 'support_read_decode_ns', 'commit_arguments_json_ns',
         'invocation_decode_ns', 'bundle_projection_ns', 'value_comparison_ns',
         'observation_encode_ns', 'byte_comparison_ns', 'gzip_retention_ns'}
IDENTITIES = {'bundle_identity_ns', 'record_identity_ns', 'read_snapshot_versions_ns', 'snapshot_verification_ns'}
EIGHT = {'invocation', 'bundle', 'commit_arguments', 'transition_record', 'before_history',
         'after_history', 'post_state', 'original_property_outcomes'}


def binding(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def load(path):
    return json.loads(path.read_bytes())


def extract(archive, manifest, directory):
    seen = set()
    with tarfile.open(archive, 'r:xz') as packed:
        for member in packed:
            relative = Path(member.name)
            assert member.isfile() and not relative.is_absolute() and '..' not in relative.parts
            assert not EXCLUDED.intersection(relative.parts)
            assert member.name not in seen and member.name in manifest['files']
            assert member.size == manifest['files'][member.name]['bytes'] <= 2 * 1024**2
            raw = packed.extractfile(member).read()
            assert binding(raw) == manifest['files'][member.name]
            seen.add(member.name)
            path = directory / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
    assert seen == manifest['files'].keys()


def quantiles(values):
    sorted_values = sorted(values)
    assert len(sorted_values) == 128
    return {'p50_ns': sorted_values[63], 'p95_ns': sorted_values[121]}


def inspect_payloads(payload, row, exact_files):
    index = row['index']
    data = {}
    for kind in ('actual', 'reference'):
        relative = f'observations/{kind}-{index:04}.json.gz'
        path = payload / relative
        assert path.is_file() and not path.is_symlink()
        assert binding(path.read_bytes()) == exact_files[relative]
        with gzip.open(path, 'rb') as packed:
            raw = packed.read(32 * 1024**2 + 1)
        assert len(raw) == row['all_eight_bytes'] <= 32 * 1024**2
        assert sha256(raw).hexdigest() == row['all_eight_sha256']
        data[kind] = raw
    assert data['actual'] == data['reference']
    original = json.loads(data['actual'])
    assert original.keys() == EIGHT
    assert original['after_history'] == row['history']
    assert original['transition_record'] == original['commit_arguments']['record']
    assert original['transition_record']['bundle_hash'] == row['identity_checks']['bundle_identity']


def inspect_cell(root, trial, baseline, payloads):
    name = trial['name']
    assert re.fullmatch(r'[0-9]{2}-[a-z0-9-]+', name)
    folder = root / 'diagnostic' / name
    config = trial['config']
    n, h, warmup, sample_count = config
    native = load(folder / 'result.json')
    assert [native[key] for key in ('population', 'initial_history', 'warmup', 'sample_count')] == config
    assert (warmup, sample_count) == ((0, 2) if trial['cell'] == 'smoke' else (8, 128))
    summarize = runpy.run_path(str(root / 'analyze.py'))['summarize']
    assert summarize(native) == trial['publication_quantiles_ns']
    assert native['full_original_eight_observations'] is True and native['debug_assertions'] is False
    assert native['samples'] == native['all_samples'][warmup:] and len(native['all_samples']) == warmup + sample_count
    actual = load(folder / 'products.json')
    restart_metadata = load(folder / 'restart-result.json')
    if trial['cell'] == 'smoke':
        smoke = load(root / 'frozen/smoke-restart-binding.json')
        assert 'restart-contract.json' not in baseline
        original_contract = smoke['published_member']
    else:
        original_contract = baseline['restart-contract.json']
    assert original_contract == binding((folder / 'restart-contract.json').read_bytes())
    assert baseline == actual
    assert len(actual) == trial['exact']['products']
    assert len(native['all_samples']) == trial['exact']['observations']
    assert restart_metadata['exact_original_response'] and restart_metadata['no_append']
    assert restart_metadata['history'] == native['final_history']
    assert restart_metadata['response_sha256'] == actual['responses/restarted.json']['sha256']
    for verb in ('run', 'restart'):
        receipt = load(folder / (verb + '-receipt.json'))
        assert receipt['exit'] == 0 and receipt['stop'] is None
        assert receipt['stdout'] == binding((folder / (verb + '.stdout')).read_bytes())
        assert receipt['stderr'] == binding((folder / (verb + '.stderr')).read_bytes())
    if payloads is not None:
        payload = payloads / name / 'work/case'

    named_values = {}
    for index, row in enumerate(native['all_samples']):
        assert row['index'] == index and row['position'] == h + index + 1 == row['history']['position']
        assert row['exact_reply_history_record_support'] is True
        assert row['file_syncs'] == row['directory_syncs'] == row['affected_entities'] == 1
        assert row['action'] == ('finish' if index % 2 == 0 else 'activate')
        assert actual[f'responses/response-{index:04}.json'] == {
            'bytes': row['response_bytes'], 'sha256': row['response_sha256'],
        }
        assert 0 < row['all_eight_bytes'] <= 32 * 1024**2
        assert re.fullmatch(r'[0-9a-f]{64}', row['all_eight_sha256'])
        assert row['decode_ns'] + row['prepare_ns'] + row['commit_with_recovery_ns'] + row['delivery_ns'] <= row['complete_ns']
        assert 0 <= row['commit_argument_copy_ns'] <= row['commit_with_recovery_ns']
        assert row['audit_ns'] + row['complete_ns'] == row['product_plus_audit_ns']
        assert row['product_plus_audit_ns'] + row['reference_ns'] == row['total_with_reference_ns']
        assert row['observation_phases_ns'].keys() == AUDIT
        assert row['actual_assembly_ns'].keys() == row['reference_assembly_ns'].keys() == PARTS
        audit_values = {**row['observation_phases_ns'], **row['actual_assembly_ns']}
        assert all(type(time) is int and time >= 0 for time in audit_values.values())
        assert sum(audit_values.values()) <= row['audit_ns']
        assert sum(row['reference_assembly_ns'].values()) <= row['reference_ns']
        identity = row['identity_checks']
        assert identity['record_identity'] == row['history']['record']
        assert identity['state'] == row['history']['state'] and identity['versions'] == n
        assert re.fullmatch(r'sha256:[0-9a-f]{64}', identity['bundle_identity'])
        if payloads is not None:
            inspect_payloads(payload, row, actual)
        if index < warmup:
            continue
        values = {**audit_values, **{key: identity[key] for key in IDENTITIES}}
        values.update({key: row[key] for key in ('audit_ns', 'complete_ns', 'commit_argument_copy_ns')})
        values['remainder_audit_ns'] = row['audit_ns'] - sum(audit_values.values())
        values['all_eight_bytes'] = row['all_eight_bytes']
        for key, value in values.items():
            assert type(value) is int and value >= 0
            named_values.setdefault(key, []).append(value)
    # Route-count and elapsed accounting controls use an observed record.
    if trial['cell'] == 'smoke':
        sample = runpy.run_path(str(root / 'analyze.py'))['sample']
        for field, mutator in (
            ('overlapping times', lambda row: row['publication_profile']['event_file_sync'].__setitem__(
                'ns', row['commit_with_recovery_ns'] + 1)),
            ('missing durable support', lambda row: row['publication_profile']['support_directory_sync'].__setitem__(
                'calls', 0)),
            ('wrong Journal encoding route', lambda row: row['publication_profile']['journal_full_transition_encoding'].__setitem__(
                'calls', 1)),
        ):
            changed = deepcopy(native['all_samples'][0])
            mutator(changed)
            try:
                sample(changed)
            except AssertionError:
                continue
            raise ValueError(f'publication verifier accepted {field}')
    if sample_count == 128:
        times = {key: quantiles(values) for key, values in named_values.items()}
        bytes_ = times.pop('all_eight_bytes')
        assert times['complete_ns'] == {'p50_ns': native['p50_ns'], 'p95_ns': native['p95_ns']}
        return {'products': len(actual), 'samples': sample_count, 'observations': len(native['all_samples']),
                'quantiles_ns': times, 'publication_quantiles_ns': trial['publication_quantiles_ns'],
                'original_observation_bytes': {'p50': bytes_['p50_ns'], 'p95': bytes_['p95_ns']}}
    return {'products': len(actual), 'samples': sample_count, 'observations': len(native['all_samples'])}


def inspect(root, manifest, payloads=None):
    assert manifest['source'] == SOURCE
    launch = load(root / 'frozen/launch.json')
    build = load(root / 'build.json')
    report = load(root / 'diagnostic/result.json')
    old = load(root / 'frozen/qualify191/freeze.json')
    assert launch['subject'] == build['subject'] == report['subject'] == SOURCE
    assert launch['harness_build'] == binding((root / 'build.json').read_bytes())
    assert launch['profile'] == binding((root / 'guest-profile.json').read_bytes())
    assert launch['case_freeze'] == binding((root / 'frozen/qualify191/freeze.json').read_bytes())
    assert launch['smoke_restart_binding'] == binding((root / 'frozen/smoke-restart-binding.json').read_bytes())
    assert report['launch'] == binding((root / 'frozen/launch.json').read_bytes())
    assert launch['official_endpoint'] == build['base_endpoint']
    assert launch['diagnostic_endpoint'] == build['diagnostic_endpoint'] != build['base_endpoint']
    assert launch['original_manifests'] == {key: value['manifest'] for key, value in old['cells'].items()}
    assert build['build_log'] == binding((root / 'build.log').read_bytes())
    assert build['cargo']['exit'] == 0 and build['cargo']['log'] == binding((root / 'cargo-probed.log').read_bytes())
    assert build['profile_source'] == binding((root / 'profile.rs').read_bytes())
    assert build['diagnostic_patch'] == binding((root / 'diagnostic-source.patch').read_bytes())
    assert re.fullmatch(r'[0-9a-f]{40}', build['diagnostic_tree']) and build['diagnostic_tree'] != SOURCE['tree']
    expected_files = {'documents.rs', 'journal.rs', 'lib.rs', 'memory.rs', 'muhash.rs', 'release_profile.rs', 'store.rs'}
    actual_files = re.findall(r'^diff --git a/crates/behavior-store/src/([^ ]+) ',
                              (root / 'diagnostic-source.patch').read_text(), re.M)
    assert len(actual_files) == len(expected_files) and set(actual_files) == expected_files
    assert build['base_endpoint']['sha256'] == 'f769e72c28b2850ddd88ef2626ebfcb14387d7f8099d960571f1b5b9cd33d2af'
    for name, metadata in launch['source_files'].items():
        assert binding((root / name).read_bytes()) == metadata
    for folder, sources in build['harness'].items():
        for name, metadata in sources.items():
            assert binding((root / folder / name).read_bytes()) == metadata
    assert build['harness']['harness']['ld8.rs'] == build['harness']['base-harness']['ld8.rs']
    assert report['status'] == 'passed_exact_publication_diagnostics'
    assert [row['cell'] for row in report['trials']] == [cell for cell, role in launch['schedule'] if role == 'candidate']
    assert [row['cell'] for row in report['trials']] == ['smoke', 'n2-h8', 'n256-h8', 'n2-h128', 'n256-h128', 'n256-h8']
    checked = {}
    for trial in report['trials']:
        key = trial['cell']
        baseline_path = root / 'frozen/qualify191/expected' / (key + '.json')
        assert binding(baseline_path.read_bytes()) == launch['original_manifests'][key]
        assert trial['config'] == old['cells'][key]['config']
        checked[trial['name']] = inspect_cell(root, trial, load(baseline_path), payloads)
    return {
        'subject': SOURCE,
        'host': report['host'],
        'trials': checked,
        'archived_product_bindings': sum(p['products'] for p in checked.values()),
        'compared_observations': sum(p['observations'] for p in checked.values()),
        'restarts_without_append': len(checked),
    }


def source_check(directory, source):
    def git(*args, environment=None):
        safe = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', LC_ALL='C')
        if environment:
            safe.update(environment)
        return subprocess.check_output(['git', '-C', source, *args], env=safe, timeout=30)

    assert git('rev-parse', 'HEAD', 'HEAD^{tree}').decode().splitlines() == [SOURCE['commit'], SOURCE['tree']]
    assert not git('status', '--porcelain')
    patch = directory / 'diagnostic-source.patch'
    with tempfile.TemporaryDirectory(prefix='core-publication-source-audit-') as name:
        work = Path(name)
        objects = work / 'objects'
        objects.mkdir()
        original_objects = git('rev-parse', '--path-format=absolute', '--git-path', 'objects').decode().strip()
        env = {'GIT_INDEX_FILE': str(work / 'index'), 'GIT_OBJECT_DIRECTORY': str(objects),
               'GIT_ALTERNATE_OBJECT_DIRECTORIES': original_objects}
        git('read-tree', SOURCE['commit'], environment=env)
        git('apply', '--cached', '--check', '--whitespace=error', patch, environment=env)
        git('apply', '--cached', '--whitespace=error', patch, environment=env)
        assert git('write-tree', environment=env).decode().strip() == load(directory / 'build.json')['diagnostic_tree']
        assert git('show', ':crates/behavior-store/src/release_profile.rs',
                   environment=env) == (directory / 'profile.rs').read_bytes()
    assert not git('status', '--porcelain')


def verify(archive, manifest, payloads=None, source=None):
    assert binding(archive.read_bytes()) == manifest['archive']
    with tempfile.TemporaryDirectory(prefix='core-publication-costs-') as name:
        target = Path(name)
        extract(archive, manifest, target)
        if source is not None:
            source_check(target, source)
        return inspect(target, manifest, payloads)


if __name__ == '__main__':
    assert __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--payloads', type=Path)
    parser.add_argument('--source', type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.archive, load(args.manifest), args.payloads, args.source), indent=2))
