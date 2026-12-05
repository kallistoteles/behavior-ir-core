"""Preserve the original allocation identity while admitting the next two hours."""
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
from runner import read, guarded, GateRunner37, allocation_check
from run import select_profile, select_allocation
from guarded_storage079 import observe, admit
from retention_io068 import sync_retained

sha = lambda raw: hashlib.sha256(raw).hexdigest()
stage = guarded(P / 'allocation-phase62-source001')


def test(label):
    child = subprocess.run([sys.executable, '-B', str(F / 'inputs/test_allocation_phase62.py')],
        cwd=R, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'), capture_output=True, timeout=90)
    for suffix, raw in [('stdout', child.stdout), ('stderr', child.stderr)]:
        guarded(stage / (label + '.' + suffix + '.txt')).write_bytes(raw)
    guarded(stage / (label + '.json')).write_text(json.dumps(dict(exit_code=child.returncode)) + '\n')
    return child


def main():
    assert sys.argv[1:] in [['prepare'], ['green']]
    assert not guarded(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (120, 120))
    resource.setrlimit(resource.RLIMIT_AS, (1024**3, 1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (32 * 1024**2, 32 * 1024**2))
    source = read(Path(__file__))
    if sys.argv[1] == 'prepare':
        stage.mkdir(mode=0o700, exist_ok=False)
        guarded(stage / 'controller.py').write_bytes(source)
        before = read(F / 'inputs/run.py')
        guarded(stage / 'run-before.py').write_bytes(before)
        guarded(stage / 'source-before.json').write_text(json.dumps(dict(
            controller_sha256=sha(source), run_before_sha256=sha(before),
            scope='Before allocation/profile setup or selector/phase changes.')) + '\n')
        allocation = select_allocation(F, 'phase61')
        allocation_check(allocation)
        profile, profile_sha = select_profile(F, 'data-reserve3824')
        gate = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
        gate.control_paths = (F, R / 'docs/production.md', R / 'scripts/check-boundary.sh',
            R / 'scripts/tests/test_check_boundary.sh', R / 'crates/behavior-cli/src/lib.rs',
            R / 'crates/behavior-cli/tests/cli_delivery.rs')
        usage, free = observe(gate)
        growth = dict(cache_growth=1024**2, temporary_growth=128 * 1024,
                      evidence_growth=32 * 1024, data_growth=32 * 1024)
        admit(gate.limits, usage, free, **growth)
        guarded(stage / 'preflight.json').write_text(json.dumps(dict(usage=usage, free=free, prospective_growth=growth, profile_sha256=profile_sha)) + '\n')
        prior = json.loads(read(allocation))
        next_phase = dict(prior, format='core038.allocation.phase62.v1',
            engineering_cap_seconds=prior['engineering_cap_seconds'] + 7200,
            predecessor=dict(path='inputs/allocation-phase61.json', sha256=sha(read(allocation))))
        target = guarded(F / 'inputs/allocation-phase62.json')
        with target.open('x') as stream:
            stream.write(json.dumps(next_phase, indent=2) + '\n')
        tests = read(F / 'inputs/test_allocation_phase61.py').decode()
        for before_text, after_text in [('SixtyFirst', 'SixtySecond'), ('phase61', 'phase62'),
                ('range(1,62)', 'range(1,63)'), ('460800', '468000'), ('460801', '468001'),
                ('[60]', '[61]'), ('range(1,60)', 'range(1,61)')]:
            assert before_text in tests
            tests = tests.replace(before_text, after_text)
        with guarded(F / 'inputs/test_allocation_phase62.py').open('x') as stream:
            stream.write(tests)
        child = test('red')
        assert child.returncode != 0 and b'UnknownAllocationPhase' in child.stderr
        assert read(F / 'inputs/run.py') == before
        print('Actual phase62 selector red retained; selector remains unchanged.')
    else:
        assert read(stage / 'controller.py') == source
        before = read(stage / 'run-before.py').decode()
        after = read(F / 'inputs/run.py')
        expected = before
        for old, new in [("'phase59','phase61')", "'phase59','phase61','phase62')"),
                ("'phase61':'phase59'}", "'phase61':'phase59','phase62':'phase61'}"),
                ("'--phase59','--phase61')", "'--phase59','--phase61','--phase62')")]:
            assert expected.count(old) == 1
            expected = expected.replace(old, new)
        assert after == before.encode()
        guarded(F / 'inputs/run.py').write_bytes(expected.encode())
        after = read(F / 'inputs/run.py')
        assert after == expected.encode()
        child = test('green')
        assert child.returncode == 0 and b'Ran 6 tests' in child.stderr and b'OK' in child.stderr
        selected = select_allocation(F, 'phase62')
        allocation_check(selected)
        guarded(stage / 'run-after.py').write_bytes(after)
        report = dict(format='core038.allocation-phase62-admission.v1',
            predecessor='inputs/allocation-phase61.json', allocation='inputs/allocation-phase62.json',
            engineering_cap_seconds=468000, only_extension_seconds=7200,
            original_goal_clock_boot_repair_preserved=True, all_physical_and_per_run_limits_unchanged=True,
            actual_missing_selector_red=True, control_tests=6, selector_frame_exact=True,
            controller_sha256=sha(source), before_sha256=sha(before.encode()), after_sha256=sha(after),
            full_source_stream_retention=str(stage), whole_product_complete=False)
        target = guarded(E / 'allocation-phase62-admission001.json')
        with target.open('x') as stream:
            stream.write(json.dumps(report, indent=2) + '\n')
        sync_retained([target] + [stage / name for name in ['controller.py', 'run-before.py',
            'run-after.py', 'source-before.json', 'preflight.json', 'red.json', 'red.stdout.txt',
            'red.stderr.txt', 'green.json', 'green.stdout.txt', 'green.stderr.txt']], [stage, E])
        print(json.dumps(report))


if __name__ == '__main__':
    main()
