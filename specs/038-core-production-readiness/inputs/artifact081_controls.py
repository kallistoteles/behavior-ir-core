"""Capture the real red/green sequence for the next registered output contract."""
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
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


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    assert sys.argv[1:] in [['red'], ['green']]
    mode = sys.argv[1]
    assert not guarded(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (120, 120))
    resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3, 8 * 1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (512 * 1024**2, 512 * 1024**2))
    stage = guarded(P / 'artifact081-controls001')
    source = read(Path(__file__))
    if mode == 'red':
        stage.mkdir(mode=0o700, exist_ok=False)
        guarded(stage / 'controller.py').write_bytes(source)
        guarded(stage / 'tests-before.py').write_bytes(read(F / 'inputs/test_admission_artifact081.py'))
    else:
        assert read(stage / 'controller.py') == source
        assert read(stage / 'tests-before.py') == read(F / 'inputs/test_admission_artifact081.py')
        guarded(stage / 'implementation.py').write_bytes(read(F / 'inputs/admission_artifact081.py'))
    allocation = select_allocation(F, 'phase57')
    allocation_check(allocation)
    profile, profile_sha = select_profile(F, 'data-reserve3824')
    gate = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
    gate.control_paths = (F,)
    usage, free = observe(gate)
    growth = dict(cache_growth=264 * 1024**2, temporary_growth=0,
                  evidence_growth=8 * 1024, data_growth=8 * 1024)
    admit(gate.limits, usage, free, **growth)
    guarded(stage / (mode + '-preflight.json')).write_text(json.dumps(dict(usage=usage,
        free=free, prospective_growth=growth, controller_sha256=sha(source))) + '\n')
    argv = [sys.executable, '-B', str(F / 'inputs/test_admission_artifact081.py')]
    child = subprocess.run(argv, capture_output=True, timeout=30,
        env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
    for label, raw in [('stdout', child.stdout), ('stderr', child.stderr)]:
        guarded(stage / (mode + '.' + label + '.txt')).write_bytes(raw)
    result = dict(argv=argv, exit_code=child.returncode, controller_sha256=sha(source))
    guarded(stage / (mode + '.json')).write_text(json.dumps(result) + '\n')
    if mode == 'red':
        assert child.returncode != 0 and b'No module named' in child.stderr
        assert b'admission_artifact081' in child.stderr
    else:
        assert child.returncode == 0 and b'Ran 6 tests' in child.stderr and b'OK' in child.stderr
        target = guarded(E / 'artifact081-controls001.json')
        with target.open('x') as out:
            out.write(json.dumps(dict(format='core038.artifact081-controls.v1', actual_missing_module_red=True,
                green_tests=6, implementation_sha256=sha(read(F / 'inputs/admission_artifact081.py')),
                full_sources_and_streams=str(stage), scope='One registered output256MiB only; complete-byte/old-bound/oversize/forgery/before-metadata controls. Generic read32MiB and all original physical/per-run limits unchanged. No IR/proof/product acceptance.',
                whole_product_complete=False), indent=2) + '\n')
        sync_retained([target], [E])
    sync_retained([stage / name for name in ['controller.py', 'tests-before.py', mode + '-preflight.json',
        mode + '.json', mode + '.stdout.txt', mode + '.stderr.txt']] +
        ([] if mode == 'red' else [stage / 'implementation.py']), [stage])
    print(json.dumps(dict(mode=mode, exit_code=child.returncode, tests=6 if mode == 'green' else None)))


if __name__ == '__main__':
    main()
