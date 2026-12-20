#!/usr/bin/env python3
"""Review frozen Core qualification output offline, without writing to it."""

import argparse
import gzip
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import stat

SOURCE = {
    'commit': '42003d56d72d38ef83177634b52a956372626cd4',
    'tree': '919aa091db78e3a2331f121c0ccd27f77c0e8010',
}
PINS = {
    'endpoint': 'f769e72c28b2850ddd88ef2626ebfcb14387d7f8099d960571f1b5b9cd33d2af',
    'endpoint.json': '64b6ac60e6333901cd62f21160f286671016499c9b6db1b3f5fbd4421670bbd1',
    'qualify.py': '307f4116a9c70ec46584013e9e16c282dea5bb4789d01c38aafc6af3bff47e59',
    'nix-runtime-paths.txt': 'dea0b1e5026ec6ea358c8136e2da970748f9c9a3816e234b9445374dfe59d445',
    'measure.py': '3adbad307b3e3bfe874e42bc1bd400b4c22b9787d6bbb3994692e4b2308353c8',
    'qualify_lifecycle.py': '1110b1a0ff3bdd4579ba8ce8123456a91f87ebf1c6084dcea52b06efac576c7c',
    'performance-contract.json': 'e00810760b49acd7ca2e8958d13bd22facb83642dd2c1a7660548b556f2f8dcc',
    'profile-template.json': '74bcf55f3393249f7847bb4d991eb4b60de54bc2ee6140dbb3f47e5e71b0a9b1',
    'qualify191/freeze.json': '953e703ada32f2c05bffefa1bd1366ca0f94d91df6f12d11e7d2fa1c33bf3b56',
    'smoke-restart-binding.json': 'd3694b0f174cfc13954be67f39bfd474061871f03b3cd5ad62e65a88d50b179b',
}
REVISED_RUNTIME_PINS = {
    'qualify.py': '068df1d4ebbb19976f2a32321db73145817d59be22e1897071ea2f2a243d250e',
    'nix-runtime-paths.txt': 'a9510dec85ff8e74e4712755813d4e55b5256250a4b78f772275ee1c0268a9dc',
    'nix-sandbox-closure.txt': '93e9565ab687b7927d17c6db8886a81a43a226154c24e5fa88031e3321c26817',
    'measure.py': '64a0d0c18f511d674b1d2db3d2647f9a19f9234379f0ed2ac7ccd7cb47b60d29',
    'qualify_lifecycle.py': 'eeeeae2c39ad048eeba5de1ccbc68c570e621ceacdb00aa3a8336485cad60811',
}
AUDIT_PYTHON_PATH = '/nix/store/15120b86w96z11g40jksih7vmr49pqzb-python3-3.13.15-env'
FORBIDDEN = {'parameters.bin', 'compression_prover_key.bin', 'core.mir',
             'feature-before038.json', 'protected-source'}
SCHEDULE = ('smoke', 'n2-h8', 'n256-h8', 'n2-h128', 'n256-h128', 'n256-h8')
PREFIXES = (1, 8, 32, 128)
MAX_BYTES = 32 * 1024**2
LIMIT_NS = 65_000_000
SETUP = ('program_ns', 'analysis_ns', 'journal_creation_ns', 'history_acquisition_ns', 'establishment_ns')
PREFIX_PHASES = ('complete_ns', 'product_plus_audit_ns', 'total_with_reference_ns')
PHASES = ('complete_ns', 'prepare_ns', 'commit_with_recovery_ns', 'delivery_ns',
          'audit_ns', 'reference_ns', 'product_plus_audit_ns')


def check(condition, message):
    if not condition:
        raise ValueError(message)


def ensure_name(path):
    check(not FORBIDDEN.intersection(path.parts) and '..' not in path.parts, 'unapproved evidence path')


def inside(root, name, directory=False):
    relative = Path(name)
    ensure_name(root)
    ensure_name(relative)
    check(not relative.is_absolute(), 'expected a relative evidence path')
    path = root
    parts = relative.parts
    for part in parts:
        check(stat.S_ISDIR(path.lstat().st_mode), f'expected directory {path.name}')
        path = path / part
    mode = path.lstat().st_mode
    check((stat.S_ISDIR if directory else stat.S_ISREG)(mode), f'wrong evidence file type at {path.name}')
    return path


def binding(path):
    size = path.lstat().st_size
    check(size <= MAX_BYTES, f'evidence member too large at {path.name}')
    with path.open('rb') as stream:
        return {'bytes': size, 'sha256': file_digest(stream, 'sha256').hexdigest()}


def load(root, name):
    with inside(root, name).open('rb') as stream:
        raw = stream.read(MAX_BYTES + 1)
    check(len(raw) <= MAX_BYTES, f'receipt too large at {name}')
    return json.loads(raw)


def members(root, basedir, directories):
    for path in root.iterdir():
        ensure_name(path)
        mode = path.lstat().st_mode
        if stat.S_ISDIR(mode):
            check(path.relative_to(basedir) in directories, f'unexpected directory in {basedir.name}')
            yield from members(path, basedir, directories)
        else:
            check(stat.S_ISREG(mode), f'wrong evidence file type at {path.name}')
            yield path


def compare_files(root, wanted, excluded=()):
    names = set(wanted) | set(excluded)
    directories = {parent for name in names for parent in Path(name).parents}
    actual = {f.relative_to(root).as_posix(): f for f in members(root, root, directories)}
    check(set(actual) == names, f'file inventory differs in {root.name}')
    for name, expected in wanted.items():
        check(binding(actual[name]) == expected, f'original bytes differ at {name}')


def receipt(trial, verb, endpoint_path, args, sandbox):
    evidence = load(trial, verb + '-receipt.json')
    argv = evidence['argv']
    # The recorded host paths are evidence strings. Review does not follow them.
    tail = [endpoint_path, verb, '/var/tmp/behavior-ir-core036-v2/w039/tmp/case', *map(str, args)]
    check(Path(endpoint_path).is_absolute() and evidence['exit'] == 0 and evidence['stop'] is None and
          argv[-len(tail)-1:] == ['--', *tail] and any(
              argv[index:index+3] == ['--ro-bind', endpoint_path, endpoint_path] for index in range(len(argv))
          ),
          f'worker receipt differs for {trial.name} {verb}')
    if sandbox is not None:
        before = ['--unshare-all', '--die-with-parent', '--new-session', '--clearenv',
                  '--dev', '/dev', '--proc', '/proc', '--dir', '/nix/store']
        for path in sandbox['store_paths']:
            before.extend(('--ro-bind', path, path))
        before.extend(('--symlink', sandbox['python'], AUDIT_PYTHON_PATH,
                       '--ro-bind', endpoint_path, endpoint_path))
        check(argv[1:1+len(before)] == before, f'sandbox runtime differs for {trial.name} {verb}')
    for stream in ('stdout', 'stderr'):
        check(evidence[stream] == binding(inside(trial, verb + '.' + stream)), f'worker log differs for {verb}')
    memory = evidence['sampled_memory']
    check(evidence['wall_seconds'] > 0 and set(memory) <= {'VmHWM_bytes', 'VmRSS_bytes'} and
          all(type(value) is int and value > 0 for value in memory.values()), 'worker resources differ')
    return evidence


def verify_observation(case, index, arm, row):
    file = inside(case, f'observations/{arm}-{index:04}.json.gz')
    with gzip.open(file, 'rb') as stream:
        data = stream.read(MAX_BYTES + 1)
    check(len(data) == row['all_eight_bytes'] <= MAX_BYTES and sha256(data).hexdigest() == row['all_eight_sha256'],
          f'eight-observation receipt differs at {arm} {index}')
    return data


def verify_restart(case, original, row, contract):
    restart = load(case, 'restart-result.json')
    check(restart['exact_original_response'] is True and restart['no_append'] is True and
          restart['history'] == contract['head'] == row['history'] and restart['native_ns'] > 0 and
          restart['response_sha256'] == contract['response_sha256'] == original['sha256'] and
          binding(inside(case, 'responses/restarted.json')) == original, 'recovered response or head differs')
    return restart


def resident_case(resident, number, cell, config, original, endpoint, smoke_restart, sandbox):
    name = f'{number:02}-{cell}-candidate'
    trial = inside(resident, f'trials/{name}', directory=True)
    case = inside(trial, 'work/case', directory=True)
    run = receipt(trial, 'run', endpoint['path'], config, sandbox)
    receipt(trial, 'restart', endpoint['path'], (), sandbox)
    population, history, warmup, sample_count = config
    raw = load(case, 'result.json')
    rows = raw['all_samples']
    check([raw[key] for key in ('population', 'initial_history', 'warmup', 'sample_count')] == config and
          len(rows) == warmup + sample_count and raw['samples'] == rows[warmup:] and
          raw['full_original_eight_observations'] is True and raw['debug_assertions'] is False,
          f'raw operation schedule differs for {name}')
    expected = dict(original)
    if cell == 'smoke':
        expected['restart-contract.json'] = smoke_restart
    compare_files(case, expected, ('result.json', 'restart-result.json'))
    check(load(trial, 'products.json') == original, f'product receipt differs for {name}')
    previous = None
    for index, row in enumerate(rows):
        position = history + index + 1
        check(row['index'] == index and row['position'] == row['history']['position'] == position and
              row['action'] == ('finish' if index % 2 == 0 else 'activate') and row['affected_entities'] == 1 and
              row['exact_reply_history_record_support'] is True and row['file_syncs'] == row['directory_syncs'] == 1,
              f'operation position or delivery receipt differs for {name} row {index}')
        reply_path = f'responses/response-{index:04}.json'
        check(original[reply_path] == {'bytes': row['response_bytes'], 'sha256': row['response_sha256']},
              f'invocation receipt differs for {name} row {index}')
        reference = verify_observation(case, index, 'reference', row)
        check(verify_observation(case, index, 'actual', row) == reference,
              f'actual and reference observations differ for {name} row {index}')
        observed = json.loads(reference)
        check(observed['after_history'] == row['history'] and observed['before_history']['position'] == position - 1 and
              (previous is None or observed['before_history'] == previous) and
              observed['invocation'] == load(case, reply_path), f'complete observation differs for {name} row {index}')
        previous = row['history']
        check(all(type(row[key]) is int and row[key] >= 0 for key in (*PHASES, 'total_with_reference_ns')) and
              row['complete_ns'] > 0 and row['product_plus_audit_ns'] == row['complete_ns'] + row['audit_ns'] and
              row['total_with_reference_ns'] == row['product_plus_audit_ns'] + row['reference_ns'],
              f'timing interval differs for {name} row {index}')
    contract = load(case, 'restart-contract.json')
    check(raw['final_history'] == contract['head'] == previous and
          contract['operation_id'] == f'operation-{len(rows)-1:04}' and
          contract['behavior_version'] == raw['behavior_version'], f'final resident contract differs for {name}')
    restart = verify_restart(case, original[f'responses/response-{len(rows)-1:04}.json'], rows[-1], contract)
    quantiles = {}
    for key in PHASES:
        values = sorted(row[key] for row in rows[warmup:])
        quantiles[key] = {str(percentile): values[(percentile * len(values) + 99) // 100 - 1]
                          for percentile in (50, 95)}
    check(quantiles['complete_ns'] == {'50': raw['p50_ns'], '95': raw['p95_ns']},
          f'nearest-rank quantiles differ for {name}')
    check(all(type(raw[key]) is int and raw[key] >= 0 for key in SETUP), f'invalid setup times for {name}')
    establishment = raw['establishment_ns']
    amortization = [
        {'operations': count,
         'establishment_plus_native_operations_ns': establishment + sum(row['complete_ns'] for row in rows[:count]),
         'including_audits_ns': establishment + sum(row['product_plus_audit_ns'] for row in rows[:count])}
        for count in PREFIXES if count <= len(rows)
    ]
    check(raw['amortization'] == amortization, f'amortization differs for {name}')
    completed = load(trial, 'completed.json')
    summary = {'products': len(original), 'observations': len(rows), 'recoveries_without_append': 1,
               'cold_recovery_ns': restart['native_ns'], 'phase_quantiles_ns': quantiles,
               'establishment_ns': raw['establishment_ns'], 'history_acquisition_ns': raw['history_acquisition_ns'],
               'amortization': amortization, 'peak_sampled_memory': run['sampled_memory']}
    check(completed['name'] == name and completed['tree'] == SOURCE['tree'] and
          completed['endpoint'] == endpoint and completed['result'] == summary, f'checkpoint differs for {name}')
    return summary, raw, contract


def prefix_case(lifecycle, cell, count, raw, final, original, endpoint_path, sandbox):
    trial = inside(lifecycle, f'{cell}-k{count:03}', directory=True)
    case = inside(trial, 'work/case', directory=True)
    journal = inside(case, 'journal', directory=True)
    worker = receipt(trial, 'restart', endpoint_path, (), sandbox)
    index = count - 1
    row = raw['all_samples'][index]
    names = ['writer.lock',
             *(f'journal-{position:020}.json' for position in range(raw['initial_history'] + count + 1)),
             *(f'operation-operation-{operation:04}.json' for operation in range(count))]
    wanted = {name: original['journal/' + name] for name in names}
    compare_files(journal, wanted)
    before, after = (load(trial, name + '.json') for name in ('before', 'after'))
    logical_bytes = sum(item['bytes'] for item in wanted.values())
    check(before['files'] == after['files'] == wanted and
          before['logical_bytes'] == after['logical_bytes'] == logical_bytes, f'Journal receipts differ for {trial.name}')
    expected_reply = original[f'responses/response-{index:04}.json']
    contract = load(case, 'restart-contract.json')
    check(contract == {'origin': final['origin'], 'behavior_version': final['behavior_version'],
                       'head': row['history'], 'operation_id': f'operation-{index:04}',
                       'response_sha256': expected_reply['sha256']}, f'prefix contract differs for {trial.name}')
    check(binding(inside(trial, 'original-observation.json.gz')) == original[f'observations/reference-{index:04}.json.gz'],
          f'original prefix observation differs for {trial.name}')
    restart = verify_restart(case, expected_reply, row, contract)
    return {
        'prefix_operations': count, 'head': row['history'],
        'sum_first_operations_ns': {key: sum(step[key] for step in raw['all_samples'][:count]) for key in PREFIX_PHASES},
        'recovery_ns': restart['native_ns'], 'process_wall_seconds': worker['wall_seconds'],
        'sampled_recovery_memory': worker['sampled_memory'], 'journal_files': len(wanted),
        'journal_logical_bytes': logical_bytes, 'journal_allocated_file_bytes': after['allocated_file_bytes'],
        'exact_reply_and_unchanged_journal': True,
    }


def review(kit, resident, lifecycle, host_label):
    kit, resident, lifecycle = (Path(os.path.abspath(path)) for path in (kit, resident, lifecycle))
    revision = binding(inside(kit, 'measure.py'))['sha256']
    revised = revision == REVISED_RUNTIME_PINS['measure.py']
    pins = {**PINS, **REVISED_RUNTIME_PINS} if revised else PINS
    bindings = {name: binding(inside(kit, name)) for name in pins}
    check(all(bindings[name]['sha256'] == pin for name, pin in pins.items()), 'qualification kit differs')
    for name in ('performance-contract.json', 'qualify191/freeze.json', 'smoke-restart-binding.json'):
        check(binding(inside(resident, name)) == bindings[name], f'resident copied input differs for {name}')
    original = load(kit, 'qualify191/freeze.json')['cells']
    config = {name: info['config'] for name, info in original.items()}
    for name, info in original.items():
        manifest = f'qualify191/expected/{name}.json'
        check(binding(inside(kit, manifest)) == binding(inside(resident, manifest)) == info['manifest'],
              f'original manifest differs for {name}')
    profile = load(resident, 'profile.json')
    admission = load(resident, 'admission.json')
    mount = admission['mount']
    worker, controllers = profile['worker_cpu'], profile['controller_cpus']
    expected_profile = load(kit, 'profile-template.json')
    expected_profile.update(mount=mount[:3], worker_cpu=worker, controller_cpus=controllers, host_label=host_label)
    sandbox = None
    if revised:
        python = load(kit, 'performance-contract.json')['native_tools']['python']
        paths = inside(kit, 'nix-sandbox-closure.txt').read_text().splitlines()
        sandbox = {'store_paths': paths, 'python': str(Path(python['path']).parents[1])}
        expected_profile['sandbox_runtime'] = sandbox
        check(admission['endpoints']['candidate']['sandbox_runtime'] == sandbox, 'resident sandbox scope differs')
    check(profile == expected_profile and worker not in controllers and controllers == sorted(set(controllers)) and
          len(controllers) > 0 and len(mount) == 4 and mount[1] == 'ext4' and 'rw' in mount[3].split(',') and
          admission['affinity'] == [worker] and admission['controller_affinity'] == controllers and
          admission['profile'] == binding(inside(resident, 'profile.json')) and
          admission['controller'] == bindings['measure.py'], 'resident host profile or controller differs')
    check(admission['inputs'] == {key: {'configuration': row['config'], 'original_products': row['manifest']}
                                  for key, row in original.items()}, 'resident frozen inputs differ')
    endpoints = load(resident, 'endpoints.json')['arms']
    check(endpoints == admission['endpoints'] and set(endpoints) == {'candidate'}, 'resident endpoint receipt differs')
    candidate = endpoints['candidate']
    endpoint = candidate['endpoint']
    declaration = load(kit, 'endpoint.json')
    check({key: candidate[key] for key in SOURCE} == SOURCE and
          candidate['runtime'] == declaration['runtime'] and
          {key: endpoint[key] for key in ('bytes', 'sha256')} == bindings['endpoint'] == declaration['endpoint'],
          'resident candidate or pinned runtime differs')
    core = load(resident, 'results.json')
    recoveries = load(lifecycle, 'results.json')
    check(core['status'] == 'passed_scoped_exactness' and recoveries['status'] == 'passed_exact_process_recovery',
          'qualification or recovery is incomplete')
    planned_trials = [f'{index:02}-{name}-candidate' for index, name in enumerate(SCHEDULE, 1)]
    check(list(core['trials']) == planned_trials and
          set(path.name for path in inside(resident, 'trials', directory=True).iterdir()) == set(planned_trials),
          'frozen resident schedule differs')
    recovered = {}
    metrics = {}
    smoke_restart = load(kit, 'smoke-restart-binding.json')['published_member']
    # Recovery can run from a separate extraction of the identical kit.
    lifecycle_endpoint = load(lifecycle, 'n2-h8-k001/restart-receipt.json')['argv'][-3]
    for index, cell in enumerate(SCHEDULE, 1):
        wanted = load(kit, f'qualify191/expected/{cell}.json')
        summary, raw, final = resident_case(resident, index, cell, config[cell], wanted, endpoint, smoke_restart, sandbox)
        check(summary == core['trials'][planned_trials[index-1]], f'resident summary differs for {cell}')
        metrics[planned_trials[index-1]] = summary
        if 2 <= index <= 5:
            recovered[cell] = {'original_products': len(wanted), 'setup_ns': {key: raw[key] for key in SETUP},
                               'sampled_resident_memory': summary['peak_sampled_memory'],
                               'prefixes': [prefix_case(lifecycle, cell, count, raw, final, wanted, lifecycle_endpoint, sandbox)
                                            for count in PREFIXES]}
    p95 = [metrics[name]['phase_quantiles_ns']['complete_ns']['95'] for name in planned_trials[1:]]
    passing = sum(value <= LIMIT_NS for value in p95)
    latency = {'limit_ns': LIMIT_NS, 'passing': passing, 'measured': 5, 'passed': passing == 5}
    check(core['latency'] == latency, 'resident latency verdict differs')
    check(recoveries['source'] == SOURCE and recoveries['endpoint'] == bindings['endpoint'] and
          (recoveries['host_label'], recoveries['mount'], recoveries['kernel'], recoveries['worker_cpu'],
           recoveries['controller_cpus']) == (host_label, mount, admission['kernel'], worker, controllers) and
          recoveries['resident_summary'] == binding(inside(resident, 'results.json')) and
          recoveries['resident_admission'] == binding(inside(resident, 'admission.json')) and
          recoveries['controller'] == bindings['qualify_lifecycle.py'] and
          recoveries['frozen_catalog'] == bindings['qualify191/freeze.json'] and
          recoveries['resident_latency'] == latency and recoveries['cells'] == recovered,
          'lifecycle summary or campaign bindings differ')
    return {
        'format': 'core038.offline-host-review.v1', 'source': SOURCE, 'endpoint': bindings['endpoint'],
        'host_label': host_label, 'mount': mount, 'kernel': admission['kernel'], 'cpu_model': admission['cpu_model'],
        'worker_cpu': worker, 'controller_cpus': controllers,
        'resident_admission': binding(inside(resident, 'admission.json')),
        'resident_summary': binding(inside(resident, 'results.json')),
        'lifecycle_summary': binding(inside(lifecycle, 'results.json')),
        'products': sum(row['products'] for row in metrics.values()),
        'all_eight_compared_operations': sum(row['observations'] for row in metrics.values()),
        'resident_restarts': len(metrics),
        'prefix_restarts': sum(len(cell['prefixes']) for cell in recovered.values()),
        'p95_ns': p95, 'latency': latency,
        'coverage': 'resident latency and process recovery',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kit', type=Path)
    parser.add_argument('resident', type=Path)
    parser.add_argument('lifecycle', type=Path)
    parser.add_argument('--host-label', required=True, help='independently expected operator label')
    args = parser.parse_args()
    try:
        report = review(args.kit, args.resident, args.lifecycle, args.host_label)
    except (OSError, ValueError, KeyError, TypeError, IndexError, EOFError) as error:
        parser.exit(1, f'host evidence rejected: {error}\n')
    print(json.dumps(report, indent=2))
    return 0 if report['latency']['passed'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
