"""Prospectively admit the same private full root with one256MiB output only."""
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


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    assert not guarded(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (120, 120))
    resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3, 8 * 1024**3))
    stage = guarded(P / 'admission081-preflight001')
    stage.mkdir(mode=0o700, exist_ok=False)
    source = read(Path(__file__))
    guarded(stage / 'controller.py').write_bytes(source)
    names = ['admission_extract081.py', 'admission_artifact081.py',
        'admission-extraction081-combined.json', 'test_admission_artifact081.py']
    for name in names:
        guarded(stage / name).write_bytes(read(F / 'inputs' / name))
    sync_retained([stage / 'controller.py', *[stage / name for name in names]], [stage])
    allocation = select_allocation(F, 'phase57')
    allocation_check(allocation)
    profile, profile_sha = select_profile(F, 'data-reserve3824')
    gate = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
    gate.control_paths = (F,)
    usage, free = observe(gate)
    config = json.loads(read(F / 'inputs/admission-extraction081-combined.json'))
    assert config['artifact_max_bytes'] == 256 * 1024**2
    assert config['artifact_guard_sha256'] == sha(read(F / 'inputs/admission_artifact081.py'))
    controls = json.loads(read(E / 'artifact081-controls001.json'))
    assert controls['actual_missing_module_red'] is True and controls['green_tests'] == 6
    assert controls['implementation_sha256'] == config['artifact_guard_sha256']
    require_closed(json.loads(read(E / 'admission080-combined001/receipt.json')),
        json.loads(read(E / 'admission080-combined001-source-after.json')), {1})
    admit(gate.limits, usage, free, **config['resource_projection'])
    report = dict(format='core038.admission081-preflight.v1', run='admission081-combined001',
        usage=usage, free=free, prospective_growth=config['resource_projection'],
        allocation='phase57', profile_sha256=profile_sha,
        controller_sha256=sha(source), config_sha256=sha(read(F / 'inputs/admission-extraction081-combined.json')),
        only_internal_trial_change='IR file/registration bound192MiB→256MiB; original outer physical/per-run limits unchanged',
        scope='Prospective admission only. Same source candidate/root/options/checks; no extraction, proof or product acceptance.',
        whole_product_complete=False)
    target = guarded(E / 'admission081-combined001-preflight.json')
    with target.open('x') as out:
        out.write(json.dumps(report, indent=2) + '\n')
    sync_retained([target], [E])
    print(json.dumps(report))


if __name__ == '__main__':
    main()
