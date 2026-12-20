"""Audit the archived uniqueness replay correction and its comparison packet."""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tarfile
import tempfile

BASE = '42003d56d72d38ef83177634b52a956372626cd4'
FIX = {'commit': '5d4e3c5a577e9419ea7337163afbbe7a9889e3ef',
       'tree': '3071b6b162bee496eb075737a2b9c31be7c64d3d', 'parent': BASE}
ORIGINAL = '98c4982c45909e67a53729183a385c644bc72a8403168a778dafde8e3878bb25'
ARCHIVE_CLI = '02d1a3113ef00ba97be96782223ccb0ec768a0fb9c7ff4652ea71cba8ccfe925'
GATES = ('cargo fmt', 'clippy', 'cargo test', 'prepared state work', 'incremental validation work',
         'cargo build', 'determinism check', 'boundary', 'public surface', 'external consumer',
         'workflows', 'terms', 'script tests')
COMPILED = 'fix/compiled-replay/evidence/'
COMPILED_FILES = {COMPILED + name for name in (
    'before.ir.txt', 'after.ir.txt', 'record-version.rs', 'compiler-binding.json', 'native-projection.json',
    'verify_memory_creation.py', 'verify_writer_ir.py', 'check_native.py', 'reproduce.py',
    'Compiled.lean', 'Replay.lean', 'Kernel.lean', 'kernel-results.json', 'toolchain.txt',
)}
INPUTS = {f'tests/inputs/{wire}-{formula}.json'
          for wire in ('0.6', '0.7', '0.8') for formula in ('plain', 'conjunct', 'negated', 'disjunct')}
RUNTIME = 'fix/runtime-evidence/'
HOST_TRIALS = ('smoke', 'n2-h8', 'n256-h8', 'n2-h128', 'n256-h128', 'n256-h8')
RECOVERY_CASES = ('action', 'migration', 'approved-migration')
RUNTIME_FILES = {RUNTIME + name for name in (
    'guest-review.json', 'resident-results.json', 'resident-admission.json', 'lifecycle-results.json',
    'archived-recovery-result.json', 'kit-manifest.json', 'frozen-cells.json',
)}
RUNTIME_FILES.update(RUNTIME + f'trials/{number:02}-{cell}-candidate{suffix}.json'
                     for number, cell in enumerate(HOST_TRIALS, 1) for suffix in ('', '.products'))
RUNTIME_FILES.update(RUNTIME + f'expected/{cell}.json' for cell in HOST_TRIALS)
RUNTIME_FILES.update(RUNTIME + f'archived-recovery/{case}.{suffix}.json'
                     for case in RECOVERY_CASES for suffix in ('previous', 'corrected', 'build'))
FILES = {
    'fix/regression-before.log', 'fix/regression-after.log', 'fix/replay.patch',
    'fix/release-status.json', 'fix/release.log', 'fix/run_release.py',
    'fix/release-first-status.json', 'fix/release-first.log', 'fix/release-resume.log',
    'fix/resume-gates.sh', 'fix/resume_release.py',
    'tests/corpus.py', 'tests/check_cli.py', 'tests/library-observations.jsonl',
    'tests/inputs/cases.jsonl', 'tests/audit-test.json', 'tests/audit-test.log',
    'tests/audit-test-only.patch', 'tests/release_unique_audit.rs',
    'tests/cli-before.json', 'tests/cli-before.jsonl', 'tests/cli-after.json', 'tests/cli-after.jsonl',
    'tests/check_invocations.py', 'tests/invocations-release.json', 'tests/invocations-release.jsonl',
    'previous/release.json', 'previous/allowed-request.json',
    'previous/denied-request.json', 'previous/invalid-request.json',
    *INPUTS, *COMPILED_FILES, *RUNTIME_FILES, 'fix/compiled-replay/compiler.log', 'fix/collect_runtime.py',
    'fix/crash-rebinding/prepare.py', 'fix/crash-rebinding/run_archives.py',
    'tests/check_frozen_corpus.py', 'tests/frozen-reference/freeze.json', 'tests/frozen-reference/result.json',
    'tests/frozen-corpus-release.json', 'tests/frozen-corpus-release.jsonl',
    'fix/inventory/coverage-original.json.gz', 'fix/inventory/publication/coverage-release-candidate.json.gz',
    'fix/inventory/rebound-inventory.json', 'fix/inventory/inventory-receipt.json',
    'fix/proof-rebinding/compare.py', 'fix/proof-rebinding/receipt.json',
    'fix/proof-rebinding/compare_store.py', 'fix/proof-rebinding/store-default-receipt.json',
    'fix/proof-rebinding/store-endpoint-receipt.json',
    'fix/compiled-replay/store-endpoint-compiler.json', 'fix/compiled-replay/store-endpoint-compiler.log',
}


def binding(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def load(path):
    return json.loads(path.read_bytes())


def extract(archive, manifest, directory):
    members = manifest['files']
    assert set(members) == FILES
    seen = set()
    with tarfile.open(archive, 'r:xz') as packed:
        for member in packed:
            name = member.name
            assert member.isfile() and name in FILES and name not in seen
            assert member.size == members[name]['bytes'] <= 2 * 1024**2
            raw = packed.extractfile(member).read()
            assert binding(raw) == members[name]
            path = directory / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            seen.add(name)
    assert seen == FILES


def check_release(root):
    fix = root / 'fix'
    status = load(fix / 'release-status.json')
    assert status['source'] == FIX and status['status'] == 'passed' and status['exit'] == 0
    assert status['empty_target'] is True and tuple(status['gates']) == GATES
    assert status['gates']['cargo test'] == {'passed': 1798, 'ignored': 29}
    assert status['gates']['external consumer'] == {'passed': 143, 'ignored': 0}
    assert set(status['artifacts']) == {'behavior-0.16.0-x86_64-linux-musl', 'SHA256SUMS',
                                        'behavior-conformance-0.16.0.tar.gz', 'release-manifest.json'}
    log = (fix / 'release.log').read_bytes()
    assert status['log'] == binding(log) and FIX['tree'].encode() in log
    assert b'release-check: OK (' in log and b'slow_release_build: OK' in log
    first_path, resume = fix / 'release-first-status.json', (fix / 'release-resume.log').read_bytes()
    first_log = (fix / 'release-first.log').read_bytes()
    first = load(first_path)
    assert first['source'] == status['source'] and first['status'] == 'failed' and first['exit'] == 1
    assert status['first_receipt'] == binding(first_path.read_bytes())
    assert first['log'] == status['first_log'] == binding(first_log)
    assert status['resume_log'] == binding(resume)
    assert status['resume_script'] == binding((fix / 'resume-gates.sh').read_bytes())
    assert status['resumed_at'] == 'determinism check'
    assert first['inputs'] == status['inputs']
    assert first['env'] | {'CARGO_TARGET_DIR': status['target_binding']} == status['env']
    prefix, failure = first_log.split(b'gates: determinism check\n', 1)
    assert b'target/debug/behavior not found' in failure and b'gates: FAILED determinism check' in failure
    assert log == prefix + resume
    assert status['public_replay_audit'] == load(root / 'tests/cli-after.json')
    assert b'archived_uniqueness_query_replays_from_the_complete_universe ... FAILED' in (
        fix / 'regression-before.log').read_bytes()
    assert b'archived_uniqueness_query_replays_from_the_complete_universe ... ok' in (
        fix / 'regression-after.log').read_bytes()
    patch = (fix / 'replay.patch').read_bytes()
    assert patch.startswith(f"From {FIX['commit']} ".encode())
    return status


def check_observations(root):
    tests = root / 'tests'
    provenance = load(tests / 'audit-test.json')
    assert provenance['source']['commit'] == BASE and provenance['test']['exit'] == 0
    assert provenance['test']['log'] == binding((tests / 'audit-test.log').read_bytes())
    assert provenance['test_only_patch'] == binding((tests / 'audit-test-only.patch').read_bytes())
    assert provenance['test_source'] == binding((tests / 'release_unique_audit.rs').read_bytes())
    assert provenance['inputs'] == {p.name: binding(p.read_bytes()) for p in (tests / 'inputs').iterdir()}
    historical = load(root / 'previous/release.json')
    asset, = (p for p in historical['assets'] if p['name'] == 'behavior-0.12.0-x86_64-linux-musl')
    assert historical['tag_name'] == 'v0.12.0' and asset['digest'] == 'sha256:' + ARCHIVE_CLI
    corpus = runpy.run_path(str(tests / 'corpus.py'))
    cases = corpus['plan']()
    assert (tests / 'inputs/cases.jsonl').read_bytes() == corpus['jsonl'](cases)
    for name in INPUTS:
        version, formula = (root / name).stem.split('-')
        assert (root / name).read_bytes() == corpus['canonical'](corpus['program'](version, formula))
    library = (tests / 'library-observations.jsonl').read_bytes()
    assert provenance['output'] == binding(library)
    inputs = []
    for phase in ('before', 'after'):
        data = (tests / f'cli-{phase}.jsonl').read_bytes()
        summary = load(tests / f'cli-{phase}.json')
        assert summary['records'] == len(cases) == 150
        assert summary['comparisons'] == binding(data)
        inputs.append(data)
    before, after = ([json.loads(line) for line in raw.splitlines()] for raw in inputs)
    missed = 0
    for case, captured, prior, fixed in zip(
            cases, map(json.loads, library.splitlines()), before, after, strict=True):
        assert case['index'] == prior['index'] == fixed['index'] == captured['index']
        assert fixed == prior | {'fixed_replay': True, 'fixed_current_record': prior['current_record']}
        assert prior['historical_record'] == binding(captured['archived'].encode())
        assert prior['current_record'] == binding(captured['current'].encode())
        assert prior['baseline_replay']['matches'] == captured['archived_replay']
        assert captured['current_replay']
        missed += not captured['archived_replay']
        if not captured['archived_replay']:
            assert case['version'] == '0.8' and case['formula'] in ('plain', 'conjunct')
    assert missed == 20
    return {'historical_records': len(cases), 'baseline_failed_replay': missed,
            'fixed_exact_replay': len(cases), 'unchanged_current_records': len(cases)}


def check_invocations(target, executables, name='invocations-release'):
    directory = target / 'tests'
    sys.path.insert(0, str(directory))
    invocation_audit = runpy.run_path(str(directory / 'check_invocations.py'))
    historical, current = invocation_audit['source_records']()
    data = (directory / f'{name}.jsonl').read_bytes()
    outcomes = invocation_audit['review'](data, historical, current)
    assert {**outcomes, 'records': binding(data)} == load(directory / f'{name}.json')
    if executables:
        path = target / 'replay-invocations.jsonl'
        command = [sys.executable, '-B', directory / 'check_invocations.py', *executables, path]
        result = subprocess.check_output(command, timeout=160)
        assert path.read_bytes() == data and json.loads(result) == load(directory / f'{name}.json')
    return outcomes



def check_compiled(target, lean):
    directory = target / COMPILED
    receipts = load(directory / 'compiler-binding.json')
    assert receipts['original']['subject']['commit'] == BASE
    corrected = receipts['corrected']
    assert corrected['subject'] == {key: FIX[key] for key in ('commit', 'tree')}
    assert receipts['original']['compiler']['exit'] == corrected['exit'] == 0
    assert receipts['original']['selected'] == binding((directory / 'before.ir.txt').read_bytes())
    assert corrected['selected'] == binding((directory / 'after.ir.txt').read_bytes())
    assert corrected['record_version_source'] == binding((directory / 'record-version.rs').read_bytes())
    assert corrected['log'] == binding((target / 'fix/compiled-replay/compiler.log').read_bytes())
    assert corrected['toolchain'] == binding((directory / 'toolchain.txt').read_bytes())
    release_inputs = load(target / 'fix/release-status.json')['inputs']
    assert corrected['inputs'] == {key: release_inputs[key] for key in ('flake.lock', 'Cargo.lock')}
    assert corrected['argv'][:11] == ['nix', 'develop', '--offline', '--no-write-lock-file',
                                      '--command', 'cargo', 'rustc', '--release', '--offline', '--locked', '--jobs']
    assert 'archived_record_version' in load(directory / 'native-projection.json')
    expected = load(directory / 'kernel-results.json')
    audited = subprocess.check_output(
        [sys.executable, '-B', directory / 'reproduce.py', '--lean', lean], timeout=160)
    assert json.loads(audited) == expected
    return expected


def check_frozen_corpus(target, release, executables, source, solver):
    tests = target / 'tests'
    freeze_file = tests / 'frozen-reference/freeze.json'
    original_file = tests / 'frozen-reference/result.json'
    freeze, original = load(freeze_file), load(original_file)
    assert freeze['source'] == original['source'] and freeze['source']['commit'] == BASE
    assert binding(freeze_file.read_bytes())['sha256'] == '36f31dfac754e98bdceb36c0ed2141a2f0ff5ee22dbff506a58a1e5c3f83a4b1'
    assert binding(original_file.read_bytes())['sha256'] == '7c3387cb7c02f159fcdea171ef6e75d0a064f2e070e3c852aecf42424d03704d'
    raw = (tests / 'frozen-corpus-release.jsonl').read_bytes()
    receipt = load(tests / 'frozen-corpus-release.json')
    assert receipt['source'] == {key: FIX[key] for key in ('commit', 'tree')}
    assert receipt['baseline_source'] == freeze['source']
    assert receipt['fixture_freeze'] == binding(freeze_file.read_bytes())
    assert receipt['original_comparison'] == binding(original_file.read_bytes())
    assert receipt['executable'] == release['artifacts']['behavior-0.16.0-x86_64-linux-musl']
    assert receipt['solver'] == freeze['solver'] and receipt['observations'] == binding(raw)
    passed = replayed = 0
    families = {}
    for case, before, row in zip(freeze['cases'], original['rows'], map(json.loads, raw.splitlines()), strict=True):
        assert (case['id'], case['family']) == (before['id'], before['family']) == (row['id'], row['family'])
        assert before['problems'] == []
        assert before['run']['candidate'] == before['run']['baseline'] == row['original'] == row['rebuilt']
        passed += 1
        replayed += 'replay' in row['rebuilt']
        families[row['family']] = families.get(row['family'], 0) + 1
    assert passed == 433 == receipt['cases'] == original['equal_cases'] == original['number_of_cases']
    assert replayed == 122 == receipt['with_exact_replay'] and families == receipt['families']
    if source and solver:
        assert executables
        cases = tests / 'replayed-frozen-corpus.jsonl'
        argv = [sys.executable, '-B', tests / 'check_frozen_corpus.py', source, executables[2], cases,
                '--solver', solver]
        result = subprocess.check_output(argv, timeout=360)
        assert cases.read_bytes() == raw and json.loads(result) == receipt
    return {'exact_cases': passed, 'with_exact_replay': replayed}


def check_rebinding(target):
    packet = load(target / 'fix/proof-rebinding/receipt.json')
    compiler = load(target / COMPILED / 'compiler-binding.json')
    assert packet['source'] == compiler['corrected']['subject']
    assert packet['compiler_output'] == compiler['corrected']['intermediate']
    checks = packet['scoped_checks']
    assert len(checks) == 10
    remainder = dict(checks)
    affected = remainder.pop('release-action-replay')
    assert affected['byte_equal'] is False
    assert affected['missing_or_changed_headers'] == []
    assert affected['changed_generated_items'] == ['fn reproduce_decoded_record_for']
    assert all(row['byte_equal'] and row['previous_selection'] == row['corrected_selection']
               and not row['changed_generated_items'] and not row['missing_or_changed_headers']
               for row in remainder.values())
    default = load(target / 'fix/proof-rebinding/store-default-receipt.json')
    store = load(target / 'fix/proof-rebinding/store-endpoint-receipt.json')
    store_compiler = load(target / 'fix/compiled-replay/store-endpoint-compiler.json')
    assert default['source'] == store['source'] == store_compiler['subject'] == packet['source']
    assert store['profile'] == store_compiler['profile']
    assert store['profile']['CARGO_PROFILE_RELEASE_OVERFLOW_CHECKS'] == 'true'
    assert store['corrected_compiler_output'] == store_compiler['intermediate']
    assert store['corrected_compiler_log'] == store_compiler['compiler']['log']
    assert store['corrected_compiler_log'] == binding((target / 'fix/compiled-replay/store-endpoint-compiler.log').read_bytes())
    baseline, current = default['checks'], store['checks']
    assert baseline.keys() == current.keys() and len(current) == 14
    assert all(row['byte_equal'] and row['original'] == row['corrected'] for row in current.values())
    different_default = sorted(name for name, row in baseline.items() if not row['byte_equal'])
    assert different_default == ['archived_action', 'captured_history', 'command_occurrence', 'publication_inspection']
    return {'identical_core_groups': len(remainder), 'identical_store_endpoint_groups': len(current),
            'affected_replay_function': 'reproduce_decoded_record_for',
            'default_store_profile_differences': different_default}


def check_inventory(target):
    folder = target / 'fix/inventory'
    report = load(folder / 'rebound-inventory.json')
    assert report['source'] == {key: FIX[key] for key in ('commit', 'tree')}
    baseline = (folder / 'coverage-original.json.gz').read_bytes()
    corrected = (folder / 'publication/coverage-release-candidate.json.gz').read_bytes()
    assert report['baseline_inventory'] == binding(baseline)
    assert report['exact_inventory'] == binding(corrected) == load(folder / 'inventory-receipt.json')['catalog']
    old, new = (json.loads(gzip.decompress(raw)) for raw in (baseline, corrected))
    previous, actual = ({row['path']: row for row in doc['source_files']} for doc in (old, new))
    assert previous.keys() == actual.keys()
    changed = [key for key, row in actual.items() if row != previous[key]]
    assert changed == report['changed_rust_sources'] == ['crates/behavior-core/src/record.rs']
    assert len(actual) - 1 == report['unchanged_rust_sources'] == 70
    assert len(new['schemas']) == report['unchanged_schema_documents'] == 19
    assert len(new['families']) == report['language_families'] == 15
    for field in ('families', 'schemas', 'accepted_module_formats', 'observations', 'planned_roots'):
        assert old[field] == new[field], field
    return {'unchanged_source_files': len(actual) - len(changed), 'affected_source_files': changed,
            'unchanged_schemas': len(new['schemas'])}


def check_runtime(target):
    local = target / RUNTIME
    kit = load(local / 'kit-manifest.json')
    observed = load(local / 'guest-review.json')
    resident = load(local / 'resident-results.json')
    admitted = load(local / 'resident-admission.json')
    lifecycle = load(local / 'lifecycle-results.json')
    frozen = load(local / 'frozen-cells.json')['cells']
    corrected = {key: FIX[key] for key in ('commit', 'tree')}
    assert kit['source'] == observed['source'] == lifecycle['source'] == corrected
    assert kit['endpoint'] == observed['endpoint'] == lifecycle['endpoint']
    candidate, = admitted['endpoints'].values()
    assert {key: candidate[key] for key in corrected} == corrected
    assert {key: candidate['endpoint'][key] for key in kit['endpoint']} == kit['endpoint']
    assert observed['host_label'] == lifecycle['host_label']
    assert observed['mount'] == admitted['mount'] == lifecycle['mount']
    assert observed['kernel'] == admitted['kernel'] == lifecycle['kernel']
    assert observed['cpu_model'] == admitted['cpu_model']
    assert [observed['worker_cpu']] == admitted['affinity'] == [lifecycle['worker_cpu']]
    assert observed['controller_cpus'] == admitted['controller_affinity'] == lifecycle['controller_cpus']
    assert observed['host_label'].startswith('guest-') and observed['mount'][1] == 'ext4'
    assert observed['resident_summary'] == binding((local / 'resident-results.json').read_bytes())
    assert observed['resident_admission'] == binding((local / 'resident-admission.json').read_bytes())
    assert observed['lifecycle_summary'] == binding((local / 'lifecycle-results.json').read_bytes())
    assert lifecycle['resident_summary'] == observed['resident_summary']
    assert lifecycle['resident_admission'] == observed['resident_admission']
    assert resident['status'] == 'passed_scoped_exactness' and lifecycle['status'] == 'passed_exact_process_recovery'
    names = [f'{index:02}-{cell}-candidate' for index, cell in enumerate(HOST_TRIALS, 1)]
    assert list(resident['trials']) == names
    percentiles = []
    outcomes = 0
    products = 0
    for name, cell in zip(names, HOST_TRIALS, strict=True):
        trial = load(local / 'trials' / (name + '.json'))
        product_bytes = (local / 'trials' / (name + '.products.json')).read_bytes()
        expected_products = (local / 'expected' / (cell + '.json')).read_bytes()
        assert binding(expected_products) == kit['original_workload'][f'qualify191/expected/{cell}.json']
        assert admitted['inputs'][cell]['original_products'] == frozen[cell]['manifest'] == binding(expected_products)
        products_manifest = json.loads(product_bytes)
        assert products_manifest == json.loads(expected_products)
        product_count = len(products_manifest)
        assert product_count == resident['trials'][name]['products']
        products += product_count
        shape = [trial[key] for key in ('population', 'initial_history', 'warmup', 'sample_count')]
        assert shape == frozen[cell]['config'] == admitted['inputs'][cell]['configuration']
        _, _, warmup, sample_count = shape
        samples = trial['all_samples']
        assert len(samples) == warmup + sample_count and trial['samples'] == samples[warmup:]
        assert trial['full_original_eight_observations'] is True and trial['debug_assertions'] is False
        assert all(row['exact_reply_history_record_support'] is True
                   and row['file_syncs'] == row['directory_syncs'] == 1 for row in samples)
        assert all(type(sample['complete_ns']) is int and sample['complete_ns'] > 0 for sample in samples)
        outcomes += len(samples)
        if cell != 'smoke':
            assert warmup == 8 and sample_count == 128
            times = sorted(row['complete_ns'] for row in samples[warmup:])
            p95 = times[(95*len(times)+99)//100 - 1]
            assert p95 == trial['p95_ns'] == resident['trials'][name]['phase_quantiles_ns']['complete_ns']['95']
            percentiles.append(p95)
    limit = 65_000_000
    passing = sum(ns <= limit for ns in percentiles)
    latency = {'limit_ns': limit, 'passing': passing, 'measured': 5, 'passed': passing == 5}
    assert observed['p95_ns'] == percentiles and observed['latency'] == resident['latency'] == latency
    assert lifecycle['resident_latency'] == latency
    assert products == observed['products'] == 3721
    assert outcomes == observed['all_eight_compared_operations'] == 682
    assert observed['resident_restarts'] == len(resident['trials']) == 6
    assert observed['prefix_restarts'] == sum(len(cell['prefixes']) for cell in lifecycle['cells'].values()) == 16

    crash = load(local / 'archived-recovery-result.json')
    assert crash['source'] == corrected and crash['guest_finished']['receipt'] == binding((local / 'guest-review.json').read_bytes())
    assert set(crash['cases']) == set(RECOVERY_CASES)
    for case, (images, controls) in zip(RECOVERY_CASES, ((34, 2), (164, 6), (82, 2)), strict=True):
        history = local / 'archived-recovery'
        previous = history / f'{case}.previous.json'
        replayed = history / f'{case}.corrected.json'
        build = load(history / f'{case}.build.json')
        result = crash['cases'][case]
        assert result['images'] == images and result['controls'] == controls
        assert result['historical_report'] == build['previous_runtime_report'] == binding(previous.read_bytes())
        assert result['corrected_report'] == binding(replayed.read_bytes())
        old, new = load(previous), load(replayed)
        assert old.pop('candidate')['commit'] == BASE and new.pop('candidate') == build['source'] == corrected
        assert old.pop('endpoint') and new.pop('endpoint') == build['endpoint']
        assert old == new and result['exact_original_products'] is True, case
    assert crash['images'] == 280 and crash['controls'] == 10
    return {'controlled_guest_p95_ns': percentiles, 'controlled_guest_latency': latency,
            'exact_products': products, 'exact_observation_frames': outcomes, 'exact_restarts': 22,
            'archived_images': 280, 'archived_controls': 10}


def verify(archive, manifest, executables, lean, source=None, solver=None):
    assert manifest['source'] == FIX and manifest['archive'] == binding(archive.read_bytes())
    with tempfile.TemporaryDirectory(prefix='core-archived-unique-audit-') as name:
        target = Path(name)
        extract(archive, manifest, target)
        release = check_release(target)
        results = check_observations(target)
        if executables:
            fixed_hash = release['artifacts']['behavior-0.16.0-x86_64-linux-musl']['sha256']
            for cli, expected in zip(executables, (ARCHIVE_CLI, ORIGINAL, fixed_hash), strict=True):
                assert binding(cli.read_bytes())['sha256'] == expected
            result = target / 'reproduced.jsonl'
            output = subprocess.check_output([sys.executable, '-B', target / 'tests/check_cli.py',
                                              *executables[:2], result, '--fixed', executables[2]], timeout=120)
            assert result.read_bytes() == (target / 'tests/cli-after.jsonl').read_bytes()
            assert json.loads(output) == release['public_replay_audit']
        invocation = check_invocations(target, executables)
        compiler_proof = check_compiled(target, lean)
        frozen = check_frozen_corpus(target, release, executables, source, solver)
        inventory = check_inventory(target)
        rebound_proofs = check_rebinding(target)
        recovered = check_runtime(target)
    return {'source': FIX, **results, 'invocation_replay': invocation,
            'gates_passed': len(GATES), 'compiled_replay': compiler_proof,
            'public_corpus': frozen, 'rebound_inventory': inventory,
            'rebound_compiled_checks': rebound_proofs, 'runtime': recovered,
            'linked_cli_reproduction': bool(executables)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--clis', nargs=3, type=Path, metavar=('V012', 'FROZEN', 'FIXED'))
    parser.add_argument('--lean', type=Path, required=True)
    parser.add_argument('--source', type=Path, help='restored corrected source for optional corpus re-run')
    parser.add_argument('--solver', type=Path, help='pinned solver for corpus re-run')
    args = parser.parse_args()
    assert bool(args.source) == bool(args.solver)
    assert __debug__
    executables = [p.resolve() for p in args.clis] if args.clis else None
    print(json.dumps(verify(args.archive, load(args.manifest), executables, args.lean.resolve(),
                           args.source.resolve() if args.source else None,
                           args.solver.resolve() if args.solver else None), indent=2))
