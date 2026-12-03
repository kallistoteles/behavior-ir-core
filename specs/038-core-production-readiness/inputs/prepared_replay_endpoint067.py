"""Frozen full endpoint cohorts, exact archive comparison and bounded raw preservation."""
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import tarfile

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from source_manifest import verify
from phase_profile_logic import require_closed
from endpoint_baseline import checked, command, executable_digest, validate_result
from endpoint_retain import digest, walk

sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(guarded(path)))
plan = load(F / 'inputs/prepared-replay-endpoint-plan-067.json')
out = guarded(P / 'prepared-replay-endpoint067001')
out.mkdir(mode=0o700, exist_ok=True)
verify(R, E, plan['candidate_native_source_manifest'])

def closed(run):
    raw = read(E / run / 'receipt.json')
    after = read(E / (run + '-source-after.json'))
    require_closed(json.loads(raw), json.loads(after), {0})
    subject = read(E / (run + '-subject.json'))
    reference = json.loads(raw)['source_subject_ref']
    assert (len(subject), sha(subject)) == (reference['bytes'], reference['sha256'])
    return {'run': run, 'receipt_sha256': sha(raw), 'source_after_sha256': sha(after), 'subject_sha256': sha(subject)}

def root(label):
    assert label in ['baseline', 'candidate']
    return guarded(P / 'tmp' / ('prepared-replay067-' + label + '-n256-h8'))

mode = sys.argv[1]
if mode in ['run', 'restart']:
    label = sys.argv[2]
    assert label in ['baseline', 'candidate']
    closed(plan['candidate_quality_run'])
    project, subject = checked(plan[label + '_project'])
    build = load(project / 'build-result.json')
    binary = guarded(project / 'endpoint.exe')
    assert executable_digest(binary) == build['binary_sha256']
    assert sha(read(project / 'subject.json')) == build['subject_sha256']
    closure = closed(plan[label + '_build_run'])
    built = load(E / (plan[label + '_build_run'] + '-subject.json'))
    if label == 'baseline':
        assert build['binary_sha256'] == plan['baseline_binary_sha256']
        assert built['files_manifest'] == plan['baseline_native_source_manifest']
    else:
        assert built['files_manifest'] == plan['candidate_native_source_manifest']
        assert build['binary_sha256'] != plan['baseline_binary_sha256']
        build_log = read(project / (plan['candidate_build_label'] + '.stderr.txt')).decode()
        assert 'Compiling behavior-core v' in build_log and '--crate-name behavior_core' in build_log
        assert str(R / 'crates/behavior-core/src/lib.rs') in build_log
    prefix = label + '-' + mode
    target = guarded(out / (prefix + '.result.json'))
    assert not target.exists() and not guarded(out / (prefix + '.command.json')).exists()
    path = root(label)
    if mode == 'run':
        assert not path.exists()
        argv = [str(binary), 'run', str(path)] + [str(plan['case'][k]) for k in ['population', 'history', 'warmup', 'samples']]
    else:
        assert path.is_dir()
        argv = [str(binary), 'restart', str(path)]
    command(out, prefix, argv, 1600)
    raw = read(path / ('result.json' if mode == 'run' else 'restart-result.json'))
    value = json.loads(raw)
    if mode == 'run':
        validate_result(value, plan['case'])
    else:
        assert value['exact_original_response'] and value['no_append']
        assert value['history'] == load(out / (label + '-run.result.json'))['native_result']['final_history']
    result = {'format': 'core038.prepared-replay-endpoint.v1', 'label': label, 'mode': mode,
              'root': str(path), 'binary_sha256': build['binary_sha256'], 'build_closure': closure,
              'compiled_source_manifest': built['files_manifest'], 'runtime_source_manifest': plan['candidate_native_source_manifest'],
              'plan_sha256': sha(read(F / 'inputs/prepared-replay-endpoint-plan-067.json')),
              'native_result': value, 'native_result_sha256': sha(raw), 'whole_product_complete': False}
    target.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'mode': mode, 'label': label, 'p50_ns': value.get('p50_ns'), 'p95_ns': value.get('p95_ns')}))
elif mode == 'preserve-baseline':
    closures = [closed('prepared-replay-baseline-run001'), closed('prepared-replay-baseline-restart001')]
    stage = guarded(out / 'baseline-preserved')
    stage.mkdir(mode=0o700, exist_ok=False)
    path = root('baseline')
    rows = []
    for file in walk(path):
        size, checksum = digest(file)
        st = guarded(file).lstat()
        assert stat.S_ISREG(st.st_mode) and st.st_uid == os.getuid() and st.st_nlink == 1
        rows.append({'path': str(file.relative_to(path)), 'bytes': size, 'sha256': checksum,
                     'mode': stat.S_IMODE(st.st_mode), 'inode': st.st_ino, 'device': st.st_dev})
    assert 400 < len(rows) < 1000
    directories = []
    for current, dirs, files in os.walk(path):
        assert not any(n in {'parameters.bin', 'compression_prover_key.bin'} for n in dirs + files)
        directory = guarded(Path(current))
        st = directory.lstat()
        assert stat.S_ISDIR(st.st_mode) and st.st_uid == os.getuid()
        directories.append({'path': str(directory.relative_to(path)), 'mode': stat.S_IMODE(st.st_mode)})
    archive = guarded(stage / 'inputs.tar.xz')
    with tarfile.open(archive, 'w:xz', preset=8) as tar:
        for row in rows:
            info = tarfile.TarInfo(row['path'])
            info.size, info.mode, info.mtime = row['bytes'], row['mode'], 0
            with guarded(path / row['path']).open('rb') as stream:
                tar.addfile(info, stream)
    with tarfile.open(archive, 'r:xz') as tar:
        assert tar.getnames() == [row['path'] for row in rows]
        for row in rows:
            with tar.extractfile(row['path']) as stream:
                raw = stream.read(32 * 1024**2 + 1)
            assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
            assert digest(path / row['path']) == (row['bytes'], row['sha256'])
    size, checksum = digest(archive)
    manifest = {'format': 'core038.closed-baseline-preservation.v1', 'root': str(path), 'files': rows,
                'directories': directories, 'archive_bytes': size, 'archive_sha256': checksum, 'closures': closures,
                'restoration': 'Recreate original directories/modes, extract each standard tar member to its recorded relative path, then verify every complete byte count/SHA/mode before old raw-only consumers. All originals/timings are retained.'}
    guarded(stage / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    guarded(E / 'shared-record-baseline-preservation-001.json').write_bytes(read(stage / 'manifest.json'))
    for row in rows:
        file = guarded(path / row['path'])
        st = file.lstat()
        assert (st.st_ino, st.st_dev, st.st_nlink) == (row['inode'], row['device'], 1)
        assert digest(file) == (row['bytes'], row['sha256'])
        file.unlink()
    for row in sorted(directories, key=lambda row: len(Path(row['path']).parts), reverse=True):
        guarded(path / row['path']).rmdir()
    print(json.dumps({'mode': mode, 'files': len(rows), 'raw_bytes_reclaimed': sum(row['bytes'] for row in rows), 'archive_bytes': size}))
elif mode == 'compare':
    closures = [closed(name) for name in ['prepared-replay-baseline-run001', 'prepared-replay-baseline-restart001',
                'prepared-replay-baseline-preserve001', 'prepared-replay-candidate-run001', 'prepared-replay-candidate-restart001']]
    stage = guarded(out / 'baseline-preserved')
    manifest = load(stage / 'manifest.json')
    assert digest(stage / 'inputs.tar.xz') == (manifest['archive_bytes'], manifest['archive_sha256'])
    assert len(manifest['files']) == plan['expected_total_files']
    files = {str(p.relative_to(root('candidate'))): p for p in walk(root('candidate'))}
    assert files.keys() == {row['path'] for row in manifest['files']}
    rows = []
    with tarfile.open(stage / 'inputs.tar.xz', 'r:xz') as tar:
        assert tar.getnames() == [row['path'] for row in manifest['files']]
        for row in manifest['files']:
            with tar.extractfile(row['path']) as stream:
                raw = stream.read(32 * 1024**2 + 1)
            assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
            if row['path'] in ['result.json', 'restart-result.json']:
                continue
            assert read(files[row['path']]) == raw, row['path']
            assert stat.S_IMODE(guarded(files[row['path']]).stat().st_mode) == row['mode']
            rows.append({k: row[k] for k in ['path', 'bytes', 'sha256', 'mode']})
    assert len(rows) == plan['expected_original_files']
    values = {label: load(out / (label + '-run.result.json')) for label in ['baseline', 'candidate']}
    assert values['baseline']['native_result']['final_history'] == values['candidate']['native_result']['final_history']
    result = {'format': 'core038.prepared-replay-comparison.v1', 'closures': closures, 'identical_original_files': rows,
              'all_originals_identical': True, 'both_actual_restarts_exact_without_append': True,
              'cohorts': values, 'scope': plan['method'], 'whole_product_complete': False}
    target = guarded(E / 'prepared-replay-endpoint-cost-067.json')
    assert not target.exists()
    target.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'identical_original_files': len(rows), 'both_restarts_exact': True,
                     'quantiles': {label: {k: v['native_result'][k] for k in ['p50_ns', 'p95_ns']} for label, v in values.items()}}))
else:
    raise ValueError('ValueNormalizationEndpointMode')

