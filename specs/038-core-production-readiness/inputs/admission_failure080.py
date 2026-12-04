"""Close the three failed whole-admission attempts without proof acceptance."""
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
from source_manifest import verify


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    assert not guarded(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (90, 90))
    resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3, 8 * 1024**3))
    stage = guarded(P / 'admission080-failure-closure001')
    stage.mkdir(mode=0o700, exist_ok=False)
    controller = read(Path(__file__))
    guarded(stage / 'controller.py').write_bytes(controller)
    allocation = select_allocation(F, 'phase56')
    allocation_check(allocation)
    profile, profile_sha = select_profile(F, 'data-reserve3824')
    gate = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
    gate.control_paths = (F,)
    usage, free = observe(gate)
    growth = dict(cache_growth=16 * 1024, temporary_growth=0,
                  evidence_growth=16 * 1024, data_growth=16 * 1024)
    admit(gate.limits, usage, free, **growth)
    guarded(stage / 'preflight.json').write_text(json.dumps(dict(
        usage=usage, free=free, prospective_growth=growth,
        controller_sha256=sha(controller), profile_sha256=profile_sha)) + '\n')
    quality = json.loads(read(E / 'current-native-quality-022.json'))
    verify(R, E, quality['files_manifest'])
    rows = []
    for mode in ['optimized', 'cleanup', 'outline']:
        name = 'admission080-' + mode + '001'
        work = P / 'typing-extractions' / ('admission080' + mode + '001')
        receipt_raw = read(E / name / 'receipt.json')
        after_raw = read(E / (name + '-source-after.json'))
        receipt, after = json.loads(receipt_raw), json.loads(after_raw)
        require_closed(receipt, after, {1})
        assert receipt['address_space_limit_bytes'] == 8 * 1024**3
        result_raw = read(work / 'result.json')
        result = json.loads(result_raw)
        assert result['charon_succeeded'] is False
        assert result['inspection_succeeded'] is False and result['aeneas_succeeded'] is False
        assert result['artifact'] is None and result['proof_status'] == 'not_checked'
        assert result['projection_source_unchanged'] is True
        assert len(result['commands']) == 1
        command = result['commands'][0]
        assert command['label'] == 'charon' and type(command['exit_code']) is int
        assert command['exit_code'] == 101 and command['timeout'] is False
        stderr = read(work / 'charon.stderr.txt')
        stdout = read(work / 'charon.stdout.txt')
        for label, raw in [('stderr', stderr), ('stdout', stdout)]:
            assert (len(raw), sha(raw)) == (command[label + '_bytes'], command[label + '_sha256'])
        assert b'memory allocation of ' in stderr and b'SIGABRT' in stderr
        argv = command['argv']
        assert argv[argv.index('--preset') + 1] == 'aeneas'
        assert argv[argv.index('--start-from') + 1] == 'crate::admit::admit_wire'
        assert not any(v.startswith(('--opaque', '--exclude', '--no-code-duplication', '--monomorphize-mut')) for v in argv)
        assert result['source_mode'] == ('isolated_candidate_not_production' if mode == 'outline' else 'production')
        row = dict(run=name, source_mode=result['source_mode'], worker_exit=1,
            charon_exit=101, allocation_failure=True, resource_stop=None,
            group_empty=True, tree_empty=True, no_leftovers=True, source_unchanged=True,
            receipt_sha256=sha(receipt_raw), source_after_sha256=sha(after_raw),
            result_sha256=sha(result_raw), stderr_sha256=sha(stderr),
            wall_ns=receipt['wall_ns'], mir_stage=argv[argv.index('--mir') + 1],
            artifact_produced=False, inspector_run=False, aeneas_run=False,
            classification='Extraction allocation failure, not a semantic counterexample or proof.',
            whole_product_complete=False)
        rows.append(row)
        if mode != 'optimized':
            target = guarded(E / ('admission080-' + mode + '-result001.json'))
            with target.open('x') as out:
                out.write(json.dumps(dict(format='core038.admission080-failure-result.v1', **row), indent=2) + '\n')
    verify(R, E, quality['files_manifest'])
    report = dict(format='core038.admission080-failure-matrix.v1', attempts=rows,
        native_manifest=quality['files_manifest'], native_source_unchanged=True,
        controller_sha256=sha(controller), phase='phase56',
        scope='Three complete-root, genuine-preset attempts under unchanged caps; the outlined source remains a private, unproved candidate. No usable IR was produced. No runtime, P1-P8, latency, release or production-readiness acceptance follows.',
        decision='Do not repeat compiler-stage variants or promote the private source refactor. Diagnose the allocating translation stage before selecting another implementation change.',
        completed_tasks=15, open_tasks=37, whole_product_complete=False)
    target = guarded(E / 'admission080-failure-matrix001.json')
    with target.open('x') as out:
        out.write(json.dumps(report, indent=2) + '\n')
    outputs = [stage / 'controller.py', stage / 'preflight.json', target]
    outputs += [E / ('admission080-' + m + '-result001.json') for m in ['cleanup', 'outline']]
    sync_retained(outputs, [stage, E])
    print(json.dumps(report))


if __name__ == '__main__':
    main()
