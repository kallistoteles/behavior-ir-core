"""Resolve only the captured owned Charon frames after clean failure closure."""
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded, guard_owned_path, allocation_check, GateRunner37
from run import select_profile, select_allocation
from guarded_storage079 import observe, admit
from phase_profile_logic import require_closed
from retention_io068 import sync_retained


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def bounded_tool(path):
    path = guarded(guard_owned_path(path).resolve())
    assert path.stat().st_size <= 512 * 1024**2
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(65536), b''):
            digest.update(block)
    return dict(path=str(path), sha256=digest.hexdigest())


def main():
    assert not guarded(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (120, 120))
    resource.setrlimit(resource.RLIMIT_AS, (1024**3, 1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (32 * 1024**2, 32 * 1024**2))
    stage = guarded(P / 'admission080-symbolize001')
    stage.mkdir(mode=0o700, exist_ok=False)
    source = read(Path(__file__))
    guarded(stage / 'controller.py').write_bytes(source)
    allocation = select_allocation(F, 'phase56')
    allocation_check(allocation)
    profile, profile_sha = select_profile(F, 'data-reserve3824')
    gate = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
    gate.control_paths = (F,)
    usage, free = observe(gate)
    growth = dict(cache_growth=1024**2, temporary_growth=0,
                  evidence_growth=16 * 1024, data_growth=16 * 1024)
    admit(gate.limits, usage, free, **growth)
    guarded(stage / 'preflight.json').write_text(json.dumps(dict(usage=usage,
        free=free, prospective_growth=growth, controller_sha256=sha(source))) + '\n')
    receipt_raw = read(E / 'admission080-stack002/receipt.json')
    after_raw = read(E / 'admission080-stack002-source-after.json')
    receipt, after = json.loads(receipt_raw), json.loads(after_raw)
    require_closed(receipt, after, {1})
    work = P / 'typing-extractions/admission080stack002'
    result_raw = read(work / 'result.json')
    result = json.loads(result_raw)
    assert result['charon_succeeded'] is False and len(result['commands']) == 1
    command = result['commands'][0]
    stderr = read(work / 'charon.stderr.txt')
    assert (len(stderr), sha(stderr)) == (command['stderr_bytes'], command['stderr_sha256'])
    begin, end = b'[CORE038-STACK080-BEGIN]', b'[CORE038-STACK080-END]'
    assert stderr.count(begin) == 1 and stderr.count(end) == 1
    trace = stderr.split(begin, 1)[1].split(end, 1)[0].decode()
    tools = json.loads(read(F / 'inputs/tools.json'))
    driver = tools['analysis']['charon-driver']
    driver_identity = bounded_tool(Path(driver['path']))
    assert driver_identity['sha256'] == driver['sha256']
    symbolizer = bounded_tool(Path('/nix/store/0fdc105g1896ganr8916rsjxhvr9qv5b-binutils-wrapper-2.46/bin/addr2line'))
    pattern = re.compile(re.escape(driver['path']) + r'\(\+(0x[0-9a-f]+)\) \[0x[0-9a-f]+\]')
    offsets = []
    for line in trace.splitlines():
        match = pattern.fullmatch(line)
        if match and match[1] not in offsets:
            offsets.append(match[1])
    assert 1 <= len(offsets) <= 64
    # PCs are captured return addresses: subtract one to locate the call site.
    argv = [symbolizer['path'], '-a', '-f', '-C', '-e', driver['path']]
    argv += [hex(int(value, 16) - 1) for value in offsets]
    child = subprocess.run(argv, capture_output=True, timeout=45)
    guarded(stage / 'stdout.txt').write_bytes(child.stdout)
    guarded(stage / 'stderr.txt').write_bytes(child.stderr)
    assert child.returncode == 0
    lines = child.stdout.decode().splitlines()
    assert len(lines) == 3 * len(offsets)
    names = [lines[index + 1] for index in range(0, len(lines), 3)]
    resolved = sum(name != '??' for name in names)
    report = dict(format='core038.admission080-abort-symbolization.v1', run='admission080-stack002',
        receipt_sha256=sha(receipt_raw), source_after_sha256=sha(after_raw),
        result_sha256=sha(result_raw), charon_stderr_sha256=sha(stderr),
        controller_sha256=sha(source), symbolizer=symbolizer, driver=driver_identity,
        command=argv, exit_code=child.returncode, captured_driver_offsets=offsets,
        complete_unique_frame_symbols=child.stdout.decode(),
        resolved_unique_frames=resolved,
        symbolization_status='resolved_names' if resolved else 'no_function_names_resolved',
        worker_exit=1, charon_exit=command['exit_code'], allocation_failure=True,
        resource_stop=receipt['stop_reason'], tree_empty=receipt['tree_empty'],
        group_empty=receipt['group_empty'], source_unchanged=after['source_unchanged'],
        scope='Actual abort stack, at most64 total frames. Unique Charon return PCs submitted to pinned local GNU addr2line; call-site PC correction explicit. Successful process exit does not establish symbol resolution. If names are unresolved, no translation-pass attribution follows. Neither byte attribution, the current user Rust body, a general lower bound nor semantic/proof correctness is established.',
        whole_product_complete=False)
    guarded(stage / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    target = guarded(E / 'admission080-abort-symbolization001.json')
    with target.open('x') as out:
        out.write(json.dumps(report, indent=2) + '\n')
    sync_retained([stage / name for name in ['controller.py', 'preflight.json', 'stdout.txt', 'stderr.txt', 'result.json']] + [target], [stage, E])
    print(json.dumps(report))


if __name__ == '__main__':
    main()
