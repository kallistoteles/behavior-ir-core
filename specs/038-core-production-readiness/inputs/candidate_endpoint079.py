"""Frozen complete original-observation endpoint; no product acceptance shortcuts."""
import hashlib
import json
import os
import re
from pathlib import Path
import sys
import subprocess
import time
import tomllib

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from source_manifest import verify
from endpoint_baseline import command, executable_digest
from guarded_inventory076 import walk_regular_files
from retention_io068 import sync_retained

sha = lambda raw: hashlib.sha256(raw).hexdigest()
work = guarded(P / 'endpoint-projects/candidate079')
models_root = R / 'experiments/reuse-study035/private/cargo/git/checkouts/behavior-ir-b14b1014413630d7/8c0849f'
models = models_root / 'crates/behavior-models'


def freeze_model_sources():
    paths = [models_root / 'Cargo.toml', models_root / 'core-release.json']
    for path in walk_regular_files(models, skip_protected=True, ignored_names={'.git', 'target'}):
        if path.suffix in ['.rs', '.json', '.toml']:
            paths.append(path)
    git = '/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git'
    raw_tree = subprocess.check_output([git, '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
        'ls-tree', '-r', '-z', '8c0849fb82343ddf5a4dd99b5070ee985f8ebff0', '--',
        'Cargo.toml', 'core-release.json', 'crates/behavior-models'], cwd=models_root, timeout=30)
    expected = {}
    for row in raw_tree.split(b'\0'):
        if row:
            header, name = row.split(b'\t', 1)
            expected[name.decode()] = header.split()[2].decode()
    values = []
    for path in sorted(paths):
        raw = read(path)
        blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        assert expected[str(path.relative_to(models_root))] == blob
        values.append(dict(path=str(path.relative_to(R)), bytes=len(raw), sha256=sha(raw)))
    selected = {str(path.relative_to(models_root)) for path in paths}
    required = {name for name in expected if Path(name).suffix in ['.rs', '.json', '.toml']}
    assert selected == required
    # Include every additional literal embedded input before Cargo can compile it.
    included = {}
    known = {row['path'] for row in values}
    for row in values:
        if not row['path'].endswith('.rs'):
            continue
        source = R / row['path']
        for name in re.findall(r'include_(?:str|bytes)!\(\s*"([^"]+)"', read(source).decode()):
            path = Path(os.path.normpath(source.parent / name))
            assert models_root in path.parents
            assert not {'parameters.bin', 'compression_prover_key.bin', 'core.mir'} & set(path.parts)
            if str(path.relative_to(R)) not in known:
                included[str(path.relative_to(models_root))] = path
    assert len(values) == 105 and len(included) == 15
    raw_tree = subprocess.check_output([git, '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
        'ls-tree', '-r', '-z', '8c0849fb82343ddf5a4dd99b5070ee985f8ebff0', '--', *included],
        cwd=models_root, timeout=30)
    expected_embedded = {}
    for entry in raw_tree.split(b'\0'):
        if entry:
            header, name = entry.split(b'\t', 1)
            expected_embedded[name.decode()] = header.split()[2].decode()
    assert set(expected_embedded) == set(included)
    for relative, path in sorted(included.items()):
        raw = read(path)
        blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        assert blob == expected_embedded[relative]
        values.append(dict(path=str(path.relative_to(R)), bytes=len(raw), sha256=sha(raw)))
    assert len(values) == 120
    return sorted(values, key=lambda row: row['path'])


def checked():
    value = json.loads(read(work / 'subject.json'))
    assert value['controller_sha256'] == sha(read(Path(__file__)))
    assert read(work / 'prepare-controller.py') == read(Path(__file__))
    assert value['setup_source_before_sha256'] == sha(read(work / 'setup-source-before.json'))
    assert sha(read(F / 'inputs/performance079.json')) == value['workload_sha256']
    for row in value['sources']:
        raw = read(work / row['path'])
        assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
    assert freeze_model_sources() == value['unchanged_external_model_sources']
    verify(R, F / 'evidence', value['native_source_manifest'])
    return value


def main():
    mode = sys.argv[1]
    assert mode in ['prepare', 'build', 'cell', 'restart']
    config = json.loads(read(F / 'inputs/performance079.json'))
    tools = json.loads(read(F / 'inputs/tools.json'))['native']
    source = json.loads(read(F / 'evidence/current-native-quality-022.json'))
    verify(R, F / 'evidence', source['files_manifest'])
    assert config['native_source_manifest'] == source['files_manifest']
    for row in config['source_pins']:
        raw = read(R / row['path'])
        assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
    if mode == 'prepare':
        work.mkdir(mode=0o700, exist_ok=False)
        guarded(work / 'src').mkdir(mode=0o700)
        guarded(work / 'prepare-controller.py').write_bytes(read(Path(__file__)))
        for filename, target in [('complete_endpoint074.rs', 'main.rs'), ('endpoint_ld8.rs', 'ld8.rs'),
                               ('complete_capture074.rs', 'capture.rs'), ('complete_observation074.rs', 'observation.rs')]:
            guarded(work / 'src' / target).write_bytes(read(F / 'inputs' / filename))
        manifest = ('[package]\nname="candidate-endpoint079"\nversion="0.0.0"\nedition="2024"\n'
                    '[workspace]\nresolver="3"\n[dependencies]\n'
                    'behavior-engine={path=' + json.dumps(str(R / 'crates/behavior-engine')) + '}\n'
                    'behavior-models={path=' + json.dumps(str(models)) + '}\n'
                    'serde={version="1",features=["derive"]}\nserde_json="1"\nsha2="0.10"\n'
                    '[patch."https://github.com/kallistoteles/behavior-ir-core"]\n'
                    'behavior-engine={path=' + json.dumps(str(R / 'crates/behavior-engine')) + '}\n')
        guarded(work / 'Cargo.toml').write_text(manifest)
        guarded(work / 'Cargo.lock').write_bytes(read(R / 'Cargo.lock'))
        model_sources = freeze_model_sources()
        guarded(work / 'Cargo.lock.before-metadata').write_bytes(read(work / 'Cargo.lock'))
        setup_sources = []
        for relative in ['Cargo.toml', 'Cargo.lock.before-metadata', 'src/main.rs', 'src/ld8.rs',
                         'src/capture.rs', 'src/observation.rs', 'prepare-controller.py']:
            raw = read(work / relative)
            setup_sources.append(dict(path=relative, bytes=len(raw), sha256=sha(raw)))
        setup = dict(format='core038.endpoint-setup-source-before079.v1',
            native_source_manifest=source['files_manifest'], sources=setup_sources,
            model_sources=model_sources, model_source_commit='8c0849fb82343ddf5a4dd99b5070ee985f8ebff0',
            workload_sha256=sha(read(F / 'inputs/performance079.json')),
            scope='Complete private setup sources already materialized; all120 external model inputs '
                  'match the named immutable Git tree. Cargo metadata may still fail; no success assumed.',
            whole_product_complete=False)
        guarded(work / 'setup-source-before.json').write_text(json.dumps(setup, indent=2) + '\n')
        sync_retained([work / row['path'] for row in setup_sources] +
            [work / 'setup-source-before.json'], [work / 'src', work])
        command(work, 'metadata', [tools['cargo']['path'], 'metadata', '--offline', '--format-version', '1'], 60)
        assert freeze_model_sources() == model_sources
        identity = lambda p: tuple(p.get(k) for k in ['name', 'version', 'source', 'checksum'])
        allowed = {identity(p) for lock in [R / 'Cargo.lock', R / 'experiments/reuse-study035/Cargo.lock']
                   for p in tomllib.loads(read(lock).decode())['package']}
        actual = {identity(p) for p in tomllib.loads(read(work / 'Cargo.lock').decode())['package']
                  if p['name'] not in ['candidate-endpoint079', 'behavior-models']}
        assert actual <= allowed, actual - allowed
        sources = []
        for rel in ['Cargo.toml', 'Cargo.lock', 'src/main.rs', 'src/ld8.rs', 'src/capture.rs', 'src/observation.rs']:
            raw = read(work / rel)
            sources.append(dict(path=rel, bytes=len(raw), sha256=sha(raw)))
        value = dict(format='core038.complete-endpoint-subject.v1', sources=sources,
                     controller_sha256=sha(read(Path(__file__))),
                     setup_source_before_sha256=sha(read(work / 'setup-source-before.json')),
                     workload_sha256=sha(read(F / 'inputs/performance079.json')),
                     native_source_manifest=source['files_manifest'],
                     unchanged_external_model_sources=model_sources,
                     model_source_commit='8c0849fb82343ddf5a4dd99b5070ee985f8ebff0',
                     model_dependency_transport='Exact read-only original source; only dependency transport patches behavior-engine to current production. Embedded historical release metadata is not a new certification.',
                     hardware_contract=config['hardware'], actual_affinity=sorted(os.sched_getaffinity(0)),
                     instrumentation='Complete commit-argument clones inside product time. Independent actual Journal observer, original Safety validator, full comparison and standard gzip subprocesses outside product time, fully timed. Supervisor process sampling remains active.',
                     prospective_growth=dict(build_cache_bytes=80*1024**2, smoke_temporary_bytes=10*1024**2),
                     whole_product_complete=False)
        guarded(work / 'subject.json').write_text(json.dumps(value, indent=2) + '\n')
    elif mode == 'build':
        subject = checked()
        assert not guarded(work / 'build-result.json').exists()
        label = sys.argv[2]
        assert label.isalnum() and not guarded(work / (label + '.command.json')).exists()
        guarded(work / (label + '-controller.py')).write_bytes(read(Path(__file__)))
        command(work, label, [tools['cargo']['path'], 'build', '--offline', '--locked', '--release', '-vv'], 1600)
        binary = guarded(work / 'endpoint.exe')
        checksum = executable_digest(P / 'target/release/candidate-endpoint079', binary)
        binary.chmod(0o700)
        log = read(work / (label + '.stderr.txt')).decode()
        assert 'overflow-checks=on' in log and 'opt-level=3' in log
        checked()
        guarded(work / 'build-result.json').write_text(json.dumps(dict(binary_sha256=checksum,
            binary_bytes=binary.stat().st_size, subject_sha256=sha(read(work / 'subject.json')),
            actual_release_flags_observed=True, whole_product_complete=False), indent=2) + '\n')
    else:
        subject = checked()
        case = sys.argv[2]
        cell = dict(id='probe256',population=256,history=8,warmup=0,samples=2) if case == 'probe256' else config['preflight'] if case == 'smoke' else next(v for v in config['cells'] if v['id'] == case)
        binary = guarded(work / 'endpoint.exe')
        built = json.loads(read(work / 'build-result.json'))
        assert executable_digest(binary) == built['binary_sha256']
        assert built['subject_sha256'] == sha(read(work / 'subject.json'))
        root = guarded(P / 'tmp' / ('candidate079-' + case))
        label = mode + '-' + case
        assert not guarded(work / (label + '.command.json')).exists()
        guarded(work / (label + '-controller.py')).write_bytes(read(Path(__file__)))
        argv = [str(binary), 'run' if mode == 'cell' else 'restart', str(root)]
        if mode == 'cell':
            argv += [str(cell[k]) for k in ['population', 'history', 'warmup', 'samples']]
        started = time.monotonic_ns()
        command(work, label, argv, 1600)
        result = json.loads(read(root / ('result.json' if mode == 'cell' else 'restart-result.json')))
        if mode == 'cell':
            assert result['format'] == 'core038.complete-endpoint.v1'
            assert result['full_original_eight_observations']
        else:
            assert result['exact_original_response'] and result['no_append']
        checked()
        guarded(work / (label + '.result.json')).write_text(json.dumps(dict(
            mode=mode, case=cell, root=str(root), binary_sha256=built['binary_sha256'],
            process_wall_ns=time.monotonic_ns()-started, native_result=result,
            whole_product_complete=False), indent=2) + '\n')
    print(json.dumps(dict(mode=mode, completed=True, whole_product_complete=False)))


if __name__ == '__main__':
    main()

