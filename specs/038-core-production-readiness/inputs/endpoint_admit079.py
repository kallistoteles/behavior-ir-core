"""Prospective admission for the unchanged complete endpoint workload."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import resource
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded, GateRunner37, allocation_check
from run import select_profile, select_allocation
from guarded_storage079 import observe, admit
from phase_profile_logic import require_closed
from endpoint_baseline import executable_digest
from retention_io068 import sync_retained

sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(path))


def closed(name):
    require_closed(load(E / name / 'receipt.json'), load(E / (name + '-source-after.json')), {0})


def main():
    mode, case = sys.argv[1:3]
    attempt = sys.argv[3] if len(sys.argv) > 3 else '001'
    assert mode in ['cell', 'restart', 'compare'] and attempt.isalnum()
    assert case in ['smoke', 'n2-h8', 'n256-h8', 'n2-h128', 'n256-h128']
    assert not guarded(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (90, 90))
    resource.setrlimit(resource.RLIMIT_AS, (1024**3, 1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (32 * 1024**2, 32 * 1024**2))
    stage = guarded(P / ('endpoint-admission079-' + mode + '-' + case + '-' + attempt))
    stage.mkdir(mode=0o700)
    source = read(Path(__file__))
    guarded(stage / 'controller.py').write_bytes(source)
    before = dict(format='core038.endpoint-admission-source-before079.v1',
        controller_sha256=sha(source), mode=mode, case=case, attempt=attempt,
        cpu_seconds=90, address_space_bytes=1024**3,
        scope='Complete controller captured before allocation, workload and observer setup. Admission is not yet established.',
        whole_product_complete=False)
    guarded(stage / 'source-before.json').write_text(json.dumps(before, indent=2) + '\n')
    sync_retained([stage / 'controller.py', stage / 'source-before.json'], [stage, P])
    allocation = select_allocation(F, 'phase55')
    allocation_check(allocation)
    closed('candidate079-endpoint-build001')
    if mode in ['restart', 'compare']:
        closed('candidate079-cell-' + case)
    if mode == 'compare':
        closed('candidate079-restart-' + case)
    work = P / 'endpoint-projects/candidate079'
    subject = load(work / 'subject.json')
    built = load(work / 'build-result.json')
    config = load(F / 'inputs/performance079.json')
    quality = load(E / 'current-native-quality-022.json')
    assert subject['native_source_manifest'] == config['native_source_manifest'] == quality['files_manifest']
    assert sha(read(F / 'inputs/performance079.json')) == subject['workload_sha256']
    assert built['subject_sha256'] == sha(read(work / 'subject.json'))
    assert executable_digest(work / 'endpoint.exe') == built['binary_sha256']
    assert len(subject['unchanged_external_model_sources']) == 120
    index = load(E / 'complete-original-endpoint-076/index.json')
    encoded = read(E / 'complete-original-endpoint-076/manifest.json.gz')
    assert sha(encoded) == index['manifest_gzip_sha256']
    with gzip.GzipFile(fileobj=io.BytesIO(encoded)) as stream:
        raw = stream.read(32 * 1024**2 + 1)
    assert len(raw) <= 32 * 1024**2
    baseline = json.loads(raw)
    assert (baseline['archive_bytes'], baseline['archive_sha256']) == (index['archive_bytes'], index['archive_sha256'])
    selected = [row for row in baseline['files'] if row['name'].startswith('roots/' + case + '/')]
    assert selected and all(type(row['original_bytes']) is int and row['original_bytes'] >= 0 for row in selected)
    baseline_bytes = sum(row['original_bytes'] for row in selected)
    target = guarded(P / 'tmp' / ('candidate079-' + case))
    if mode == 'cell':
        assert not target.exists()
        temporary_growth = baseline_bytes + 2 * 1024**2
        cache_growth, evidence_growth = 8 * 1024**2, 384 * 1024
    elif mode == 'restart':
        assert target.is_dir()
        temporary_growth = 1024**2
        cache_growth, evidence_growth = 4 * 1024**2, 384 * 1024
    else:
        assert target.is_dir()
        temporary_growth = 0
        cache_growth, evidence_growth = 1024**2, 384 * 1024
    profile, profile_sha = select_profile(F, 'data-reserve3824')
    gate = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
    gate.control_paths = (F, R / 'docs/production.md', R / 'scripts/check-boundary.sh',
        R / 'scripts/tests/test_check_boundary.sh', R / 'crates/behavior-cli/src/lib.rs',
        R / 'crates/behavior-cli/tests/cli_delivery.rs')
    usage, free = observe(gate)
    growth = dict(cache_growth=cache_growth, temporary_growth=temporary_growth,
        evidence_growth=evidence_growth, data_growth=evidence_growth)
    admit(gate.limits, usage, free, **growth)
    name = 'candidate079-' + mode + '-' + case
    value = dict(format='core038.endpoint-admission079.v1', run=name, allocation='phase55',
        case=case, mode=mode, usage=usage, free=free, prospective_growth=growth,
        profile_sha256=profile_sha, native_manifest=quality['files_manifest'],
        binary_sha256=built['binary_sha256'], workload_sha256=subject['workload_sha256'],
        baseline_original_file_count=len(selected), baseline_original_regular_bytes=baseline_bytes,
        source_before=dict(path=str(stage / 'controller.py'), bytes=len(source), sha256=sha(source)),
        source_capture_bytes_included=True,
        temporary_projection='Cell: complete retained076 file sizes plus2MiB for bounded timing/report differences; restart:1MiB; comparison: read-only except its report. Actual hard limits remain enforced.',
        scope='Prospective role/free-space admission only. Cell/restart/comparison all require the guarded supervisor and complete source/stream retention. No product or latency acceptance.',
        whole_product_complete=False)
    output = guarded(E / (name + '-preflight-' + attempt + '.json'))
    with output.open('x') as stream:
        stream.write(json.dumps(value, indent=2) + '\n')
    sync_retained([output], [E])
    print(json.dumps(value))


if __name__ == '__main__':
    main()
