"""Discriminate full-stream hashing from a same-size old-prefix-only mutant."""
import hashlib
import json
import os
from pathlib import Path
import resource
import runpy
import subprocess
import sys
import types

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


def child(mode):
    stage = guarded(P / 'artifact081-tail-controls002')
    if mode == 'mutant':
        value = types.ModuleType('admission_artifact081')
        value.__file__ = str(F / 'inputs/admission_artifact081.py')
        source = read(stage / 'prefix-only-mutant.py')
        exec(compile(source, str(stage / 'prefix-only-mutant.py'), 'exec'), value.__dict__)
        sys.modules['admission_artifact081'] = value
    else:
        assert mode == 'actual'
    sys.argv = [str(F / 'inputs/test_admission_artifact081.py')]
    runpy.run_path(sys.argv[0], run_name='__main__')


def main():
    if len(sys.argv) == 3 and sys.argv[1] == 'child':
        child(sys.argv[2])
        return
    assert sys.argv[1:] in [['prepare'], ['run']]
    mode = sys.argv[1]
    assert not guarded(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (120, 120))
    resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3, 8 * 1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (512 * 1024**2, 512 * 1024**2))
    stage = guarded(P / 'artifact081-tail-controls002')
    source = read(Path(__file__))
    if mode == 'prepare':
        stage.mkdir(mode=0o700, exist_ok=False)
        guarded(stage / 'controller.py').write_bytes(source)
        guarded(stage / 'tests-before.py').write_bytes(read(F / 'inputs/test_admission_artifact081.py'))
        guarded(stage / 'implementation.py').write_bytes(read(F / 'inputs/admission_artifact081.py'))
    else:
        assert read(stage / 'controller.py') == source
        assert read(stage / 'implementation.py') == read(F / 'inputs/admission_artifact081.py')
    allocation = select_allocation(F, 'phase57')
    allocation_check(allocation)
    profile, profile_sha = select_profile(F, 'data-reserve3824')
    gate = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
    gate.control_paths = (F,)
    usage, free = observe(gate)
    # One sparse fixture at most256MiB+1, deleted before the next test. Captured
    # sources/streams are under2MiB. No producer or translation is run here.
    growth = dict(cache_growth=258 * 1024**2, temporary_growth=0,
                  evidence_growth=8 * 1024, data_growth=8 * 1024)
    admit(gate.limits, usage, free, **growth)
    guarded(stage / (mode + '-preflight.json')).write_text(json.dumps(dict(usage=usage,
        free=free, prospective_growth=growth, controller_sha256=sha(source))) + '\n')
    if mode == 'prepare':
        print('Complete pre-control sources and prospective fixture budget retained.')
        return
    tests = read(F / 'inputs/test_admission_artifact081.py')
    assert tests != read(stage / 'tests-before.py')
    guarded(stage / 'tests-after.py').write_bytes(tests)
    original = read(stage / 'implementation.py').decode()
    before = '            digest.update(block)'
    after = '            if total <= 192 * 1024**2:\n                digest.update(block)'
    assert original.count(before) == 1
    mutant = original.replace(before, after, 1).encode()
    guarded(stage / 'prefix-only-mutant.py').write_bytes(mutant)
    # This mutation retains complete byte counting and old-prefix hashing.
    # The new tail-byte integrity assertion must reject it at the real API.
    results = []
    for label in ['mutant', 'actual']:
        argv = [sys.executable, '-B', str(Path(__file__)), 'child', label]
        result = subprocess.run(argv, capture_output=True, timeout=30,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
        for suffix, raw in [('stdout', result.stdout), ('stderr', result.stderr)]:
            guarded(stage / (label + '.' + suffix + '.txt')).write_bytes(raw)
        results.append(dict(label=label, argv=argv, exit_code=result.returncode))
        guarded(stage / (label + '.json')).write_text(json.dumps(results[-1]) + '\n')
        if label == 'mutant':
            assert result.returncode != 0 and b'AdmissionArtifactIdentity' in result.stderr
            assert b'not raised' in result.stderr and b'test_real_file_above_old_bound' in result.stderr
        else:
            assert result.returncode == 0 and b'Ran 6 tests' in result.stderr and b'OK' in result.stderr
    assert read(F / 'inputs/admission_artifact081.py') == read(stage / 'implementation.py')
    report = dict(format='core038.artifact081-tail-controls.v1', prefix_only_mutant_rejected=True,
        complete_byte_count_preserved_by_mutant=True, unchanged_full_stream_implementation_passes=True,
        tests=6, implementation_sha256=sha(read(stage / 'implementation.py')),
        mutant_sha256=sha(mutant), tests_sha256=sha(tests), results=results,
        full_before_after_sources_and_streams=str(stage),
        scope='Same-size last-byte mutation beyond192MiB is rejected; actual source-framed old-prefix-only hashing fails the strengthened test. No production/source-proof acceptance follows.',
        whole_product_complete=False)
    target = guarded(E / 'artifact081-tail-controls002.json')
    with target.open('x') as out:
        out.write(json.dumps(report, indent=2) + '\n')
    sync_retained([stage / name for name in ['controller.py', 'implementation.py', 'tests-before.py',
        'tests-after.py', 'prefix-only-mutant.py', 'mutant.json', 'mutant.stdout.txt', 'mutant.stderr.txt',
        'actual.json', 'actual.stdout.txt', 'actual.stderr.txt']] + [target], [stage, E])
    print(json.dumps(dict(prefix_only_mutant_rejected=True, unchanged_implementation_tests=6)))


if __name__ == '__main__':
    main()
