"""Capture the complete admission preflight before source/profile/inventory use."""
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
from retention_io068 import sync_retained


def main():
    mode = sys.argv[1]
    assert mode in ['optimized', 'cleanup', 'outline', 'stack', 'stack002', 'expr', 'expr002', 'combined']
    assert not guarded(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (90, 90))
    resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3, 8 * 1024**3))
    stage = guarded(P / ('admission080-preflight-' + mode + '001'))
    stage.mkdir(mode=0o700, exist_ok=False)
    source = read(Path(__file__))
    guarded(stage / 'controller.py').write_bytes(source)
    guarded(stage / 'source-before.json').write_text(json.dumps(dict(
        controller_sha256=hashlib.sha256(source).hexdigest(), mode=mode,
        scope='Complete preflight captured before allocation, profile, experiment or inventory setup.')) + '\n')
    names = ['admission_extract080.py', 'admission_artifact080.py', 'admission-extraction080-' + mode + '.json']
    if mode.startswith('stack'):
        names.insert(0, 'admission_stack080.py')
    if mode.startswith('expr'):
        names = ['admission_minimize080.py', 'admission_min_artifact080.py', 'admission_artifact080.py', names[-1]]
    if mode == 'combined':
        names.insert(0, 'admission_outline_expr080.py')
    for name in names:
        guarded(stage / name).write_bytes(read(F / 'inputs' / name))
    sync_retained([stage / name for name in ['controller.py', 'source-before.json', *names]], [stage, P])
    phase = 'phase57' if mode.startswith('expr') or mode == 'combined' else 'phase56'
    allocation = select_allocation(F, phase)
    allocation_check(allocation)
    profile, profile_sha = select_profile(F, 'data-reserve3824')
    gate = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
    gate.control_paths = (F, R / 'docs/production.md', R / 'scripts/check-boundary.sh',
        R / 'scripts/tests/test_check_boundary.sh', R / 'crates/behavior-cli/src/lib.rs',
        R / 'crates/behavior-cli/tests/cli_delivery.rs')
    usage, free = observe(gate)
    config = json.loads(read(F / 'inputs' / names[-1]))
    growth = config['resource_projection']
    admit(gate.limits, usage, free, **growth)
    run_name = 'admission080-' + mode + ('' if mode in ['stack002', 'expr002'] else '001')
    report = dict(format='core038.admission080-preflight.v2', run=run_name,
        usage=usage, free=free, prospective_growth=growth, profile_sha256=profile_sha,
        allocation=phase, source_capture_bytes_included=True,
        scope='Prospective admission only. Full same-source experiment requires guarded079 supervisor; no product proof/acceptance follows.',
        whole_product_complete=False)
    target = guarded(E / (run_name + '-preflight.json'))
    with target.open('x') as stream:
        stream.write(json.dumps(report, indent=2) + '\n')
    sync_retained([target], [E])
    print(json.dumps(report))


if __name__ == '__main__':
    main()
