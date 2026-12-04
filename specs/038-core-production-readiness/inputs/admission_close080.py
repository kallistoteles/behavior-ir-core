"""Summarize closed080 failures and controls without promoting diagnostic evidence."""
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
from phase_profile_logic import require_closed
from source_manifest import verify
from retention_io068 import sync_retained


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def reference(path):
    raw = read(guarded(path))
    return dict(path=str(path), bytes=len(raw), sha256=sha(raw))


def main():
    assert not guarded(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (180, 180))
    resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3, 8 * 1024**3))
    stage = guarded(P / 'admission080-close001')
    stage.mkdir(mode=0o700, exist_ok=False)
    controller = read(Path(__file__))
    guarded(stage / 'controller.py').write_bytes(controller)
    allocation = select_allocation(F, 'phase57')
    allocation_check(allocation)
    profile, profile_sha = select_profile(F, 'data-reserve3824')
    gate = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
    gate.control_paths = (F,)
    usage, free = observe(gate)
    growth = dict(cache_growth=1024**2, temporary_growth=0,
                  evidence_growth=64 * 1024, data_growth=64 * 1024)
    admit(gate.limits, usage, free, **growth)
    guarded(stage / 'preflight.json').write_text(json.dumps(dict(usage=usage,
        free=free, prospective_growth=growth, controller_sha256=sha(controller))) + '\n')
    quality = json.loads(read(E / 'current-native-quality-022.json'))
    verify(R, E, quality['files_manifest'])
    rows = []
    cases = [('optimized001', 'allocation_failure'), ('cleanup001', 'allocation_failure'),
        ('outline001', 'private_candidate_allocation_failure'),
        ('stack001', 'guard_identity_setup_rejection'),
        ('stack002', 'unqualified_abort_capture_allocation_failure'),
        ('expr001', 'unsupported_inherent_root'), ('expr002', 'free_wrapper_allocation_failure')]
    for suffix, classification in cases:
        name = 'admission080-' + suffix
        receipt_raw = read(E / name / 'receipt.json')
        after_raw = read(E / (name + '-source-after.json'))
        receipt, after = json.loads(receipt_raw), json.loads(after_raw)
        require_closed(receipt, after, {1})
        assert receipt['address_space_limit_bytes'] == 8 * 1024**3
        work = guarded(P / 'typing-extractions' / ('admission080' + suffix))
        row = dict(run=name, classification=classification, worker_exit=1,
            receipt_sha256=sha(receipt_raw), source_after_sha256=sha(after_raw),
            source_unchanged=True, tree_empty=True, group_empty=True,
            resource_stop=None, leftovers_killed=False, wall_ns=receipt['wall_ns'],
            proof_status='not_checked', whole_product_complete=False)
        if suffix == 'stack001':
            stderr = read(E / name / 'stderr.txt')
            assert b'config["artifact_guard_sha256"]' in stderr
            assert not guarded(work / 'charon.stderr.txt').exists()
            row.update(charon_launched=False, stderr_sha256=sha(stderr))
        else:
            outcome_raw = read(work / 'result.json')
            outcome = json.loads(outcome_raw)
            assert len(outcome['commands']) == 1 and outcome['charon_succeeded'] is False
            assert outcome['artifact'] is None and outcome['inspection_succeeded'] is False
            assert outcome['aeneas_succeeded'] is False and outcome['proof_status'] == 'not_checked'
            command = outcome['commands'][0]
            assert command['label'] == 'charon' and command['exit_code'] == 101
            assert command['timeout'] is False
            stderr = read(work / 'charon.stderr.txt')
            assert (len(stderr), sha(stderr)) == (command['stderr_bytes'], command['stderr_sha256'])
            if suffix == 'expr001':
                assert b'`--start-from` does not support inherent impls' in stderr
                assert b'memory allocation of ' not in stderr
            else:
                assert b'memory allocation of ' in stderr and b'SIGABRT' in stderr
            row.update(charon_launched=True, charon_exit=101,
                result_sha256=sha(outcome_raw), stderr_sha256=sha(stderr),
                source_mode=outcome['source_mode'], roots=command['argv'][command['argv'].index('--start-from') + 1],
                artifact_produced=False)
        rows.append(row)
    controls = guarded(P / 'admission080-root-controls001')
    assert read(controls / 'tests-before.py') == read(F / 'inputs/test_admission_min_roots080.py')
    assert read(controls / 'helper-after.py') == read(F / 'inputs/admission_min_artifact080.py')
    assert json.loads(read(controls / 'red.json'))['exit_code'] != 0
    assert b'cannot import name' in read(controls / 'red.stderr.txt')
    assert json.loads(read(controls / 'green.json'))['exit_code'] == 0
    assert b'Ran 2 tests' in read(controls / 'green.stderr.txt')
    retirement = json.loads(read(E / 'admission080-stack-retirement001.json'))
    assert sha(read(Path(retirement['complete_original']))) == retirement['old_sha256']
    assert sha(read(F / 'inputs/admission_stack080.py')) == retirement['new_sha256']
    child = subprocess.run([sys.executable, '-B', str(F / 'inputs/admission_stack080.py')],
        capture_output=True, timeout=10, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
    guarded(stage / 'retired-controller.stdout.txt').write_bytes(child.stdout)
    guarded(stage / 'retired-controller.stderr.txt').write_bytes(child.stderr)
    assert child.returncode == 1 and child.stdout == b''
    assert b'Retired diagnostic:' in child.stderr
    archive_plan = json.loads(read(E / 'closed-current079-archive080-plan.json'))
    archive = archive_plan['row']
    assert not guarded(Path(archive['path'])).exists()
    assert (len(read(Path(archive['copy']))), sha(read(Path(archive['copy'])))) == (archive['bytes'], archive['sha256'])
    report = dict(format='core038.admission080-closure.v1', attempts=rows,
        native_manifest=quality['files_manifest'], native_source_unchanged=True,
        root_selection_controls=dict(actual_missing_function_red=True, green_tests=2,
            retained_complete_before_after_tests_streams=str(controls)),
        retired_controller=dict(exits=child.returncode, complete_original=retirement['complete_original'],
            historical_trace_authority='triage_only_unqualified_capture', future_hook_execution_disabled=True),
        storage=dict(current079_archive_local_checkout_absent=True,
            complete_private_archive_verified=True, immutable_git_commit=archive['public_git_commit'],
            restoration_plan='closed-current079-archive080-plan.json', gross_data_regular_bytes=archive['bytes']),
        related=[reference(E / name) for name in ['admission080-failure-matrix001.json',
            'admission080-elf-symbolization001.json', 'admission080-abort-symbolization001.json',
            'admission080-stack-retirement001.json', 'allocation-phase57-admission001.json']],
        controller_sha256=sha(controller), completed_tasks=15, open_tasks=37,
        decision='Existing unchanged check_expr free wrapper reproduces allocation failure under8GiB. Next evaluate a private expression-typechecker source refactor against this red and the full admit_wire graph; no production integration or mathematical equivalence follows from acquisition success.',
        scope='Closed research failures and root controls only. Native954/quality022 and079 measured latency misses remain current. Complete language/action/P1-P8/authority/durability/observations/lifecycle/latency/independent-release acceptance remains required.',
        whole_product_complete=False)
    verify(R, E, quality['files_manifest'])
    target = guarded(E / 'admission080-closure001.json')
    with target.open('x') as out:
        out.write(json.dumps(report, indent=2) + '\n')
    guarded(stage / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    sync_retained([stage / name for name in ['controller.py', 'preflight.json', 'result.json',
        'retired-controller.stdout.txt', 'retired-controller.stderr.txt']] + [target], [stage, E])
    print(json.dumps(dict(attempts=len(rows), all_failed_closed=True, native_source_unchanged=True,
        root_green_tests=2, retired_hook_refuses_execution=True, result=str(target), whole_product_complete=False)))


if __name__ == '__main__':
    main()
