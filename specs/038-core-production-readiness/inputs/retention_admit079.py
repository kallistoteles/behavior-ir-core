"""Prospective bounded admission for the two fixed079 retention operations."""
import gzip
import hashlib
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
from runner import read, guarded, allocation_check, GateRunner37
from run import select_profile, select_allocation
from guarded_storage079 import observe, admit
from phase_profile_logic import require_closed
from retention_io068 import sync_retained


def main():
    mode = sys.argv[1]
    assert mode in ['publish', 'check']
    phase = sys.argv[2] if len(sys.argv) > 2 else 'phase55'
    assert not guarded(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (90, 90))
    resource.setrlimit(resource.RLIMIT_AS, (1024**3, 1024**3))
    source = read(Path(__file__))
    stage = guarded(P / ('retention-admission079-' + mode + '001'))
    stage.mkdir(mode=0o700, exist_ok=False)
    guarded(stage / 'controller.py').write_bytes(source)
    guarded(stage / 'source-before.json').write_text(json.dumps(dict(
        mode=mode, phase=phase, controller_sha256=hashlib.sha256(source).hexdigest(),
        scope='Complete admission source captured before allocation, profile and inventory setup.')) + '\n')
    sync_retained([stage / 'controller.py', stage / 'source-before.json'], [stage, P])
    allocation = select_allocation(F, phase)
    allocation_check(allocation)
    load = lambda path: json.loads(read(path))
    name = 'candidate079-retain-publish001' if mode == 'publish' else 'candidate079-public-check001'
    prerequisite = 'candidate079-retain-pack001' if mode == 'publish' else 'candidate079-retain-publish001'
    require_closed(load(E / prerequisite / 'receipt.json'), load(E / (prerequisite + '-source-after.json')), {0})
    profile, profile_sha = select_profile(F, 'data-reserve3824')
    gate = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
    gate.control_paths = (F, R / 'docs/production.md', R / 'scripts/check-boundary.sh',
        R / 'scripts/tests/test_check_boundary.sh', R / 'crates/behavior-cli/src/lib.rs',
        R / 'crates/behavior-cli/tests/cli_delivery.rs')
    growth = 384 * 1024
    if mode == 'publish':
        retained = P / 'candidate-retention079001'
        growth += sum(len(read(retained / path)) for path in ['inputs.tar.xz', 'result.json'])
        growth += len(gzip.compress(read(retained / 'manifest.json'), compresslevel=1, mtime=0))
    usage, free = observe(gate)
    projection = dict(cache_growth=4 * 1024**2, temporary_growth=0,
                      evidence_growth=growth, data_growth=growth)
    admit(gate.limits, usage, free, **projection)
    report = dict(format='core038.retention-admission079.v1', run=name, allocation=phase,
                  usage=usage, free=free, prospective_growth=projection,
                  profile_sha256=profile_sha, source_capture_bytes_included=True,
                  scope='Actual guarded operation required; admission alone is not validation or production acceptance.',
                  whole_product_complete=False)
    target = guarded(E / (name + '-preflight.json'))
    with target.open('x') as stream:
        stream.write(json.dumps(report, indent=2) + '\n')
    sync_retained([target], [E])
    print(json.dumps(report))


if __name__ == '__main__':
    main()
