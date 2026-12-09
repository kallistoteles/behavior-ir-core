"""Build and run the actual Journal unit group in the read-only-root namespace."""
import json
import os
from pathlib import Path
import re
import resource
import signal
import subprocess
import sys
import time

subject = Path(__file__).absolute().parent
R = Path('/data/repos/behavior-ir-core-033')
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded, GateRunner37, allocation_check
from run import select_profile, select_allocation
from guarded_storage079 import footprints, observe, admit
from admission_native081 import checked_file
from source_manifest import verify

MIB = 1024**2
first = json.loads(read(subject / 'result.json'))
assert first['status'] == 'passed' and first['mode'] == 'handoff'
assert all(x['group_empty'] and x['exit_code'] == 0 for x in first['commands'].values())
assert not guarded(P / 'active-tree.json').exists()
allocation = select_allocation(F, sys.argv[1] if len(sys.argv) > 1 else 'phase111')
profile, profile_hash = select_profile(F, 'core-work10g75-root6g-data3792-active')
gate = GateRunner37(profile_path=profile, expected_sha=profile_hash, allocation_path=allocation)
os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
for kind, bound in [(resource.RLIMIT_AS, 8 * 1024**3), (resource.RLIMIT_CPU, 210),
                    (resource.RLIMIT_FSIZE, 32 * MIB), (resource.RLIMIT_CORE, 0)]:
    resource.setrlimit(kind, (bound, bound))
bind_index = first['sandbox'].index('--bind')
assert first['sandbox'][bind_index+1:bind_index+3] == [str(subject)]*2
root = 4 * 1024**3
planned = 47 * MIB
usage, free = observe(gate)
base_charged = first['charged']['temporary']
# Count the complete post-typecheck source/dependency tree, including this controller.
charged = {**usage, 'temporary': max(usage['temporary'], base_charged) + sum(footprints({'subject': subject, 'failed_unit': Path('/dev/shm/core038-transition139-tests'), 'failed_devdeps': Path('/dev/shm/core038-transition139-tests-retry')}).values())}
limits = {**gate.limits, 'root_admission_bytes': root, 'root_stop_bytes': root}
admit(limits, charged, free, temporary_growth=planned, evidence_growth=8192, data_growth=8192)
work = guarded(Path('/dev/shm/core038-transition139-tests-scoped'))
work.mkdir(mode=0o700)
scratch = work / 'tmp'
scratch.mkdir()
overlay = work / 'sources'
source = overlay / 'crates/behavior-store'
subject_receipt = checked_file(subject / 'result.json', MIB)
report = dict(format='core038.readonly-root-journal-unit139.v1', status='incomplete',
              controller=checked_file(Path(__file__), MIB), typecheck_receipt=subject_receipt,
              declared=dict(root=root, temporary=planned, charged=charged, free=free, profile=profile_hash),
              commands={}, whole_product_complete=False)
with (work / 'prospective.json').open('x') as out:
    json.dump(report, out, indent=2)
print('unit scope admitted', free, flush=True)

manifest = first['native_source_manifest']
native = verify(R, E, manifest)
assert len(native) == 1631
by_path = {row['path']: row for row in native}
files = {}
extra_fixtures = {}

def place(rel, raw):
    name = Path(rel)
    assert not name.is_absolute() and not set(name.parts) & {'..', 'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json'}
    target = guarded(overlay / rel)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('xb') as out:
        out.write(raw)
    files[rel] = checked_file(target, 4*MIB)

prefix = 'crates/behavior-store/src/store/'
test_only = {
    prefix + 'local_validation.rs': (b'mod tests {',),
    prefix + 'incremental/dependency.rs': (b'mod tests;',),
    prefix + 'incremental/mod.rs': (b'mod tests;', b'mod workload_tests;'),
}
for rel, ref in first['sources'].items():
    path = guarded(Path(ref['path']))
    assert path.is_relative_to(subject/'sources') and checked_file(path, 4*MIB) == ref
    original = read(path)
    body = original
    for declaration in test_only.get(rel, ()):
        anchor = b'#[cfg(test)]\n' + declaration
        assert body.count(anchor) == 1
        body = body.replace(anchor, b'#[cfg(any())]\n' + declaration)
    reverse = body
    for declaration in test_only.get(rel, ()):
        reverse = reverse.replace(b'#[cfg(any())]\n' + declaration, b'#[cfg(test)]\n' + declaration)
    assert reverse == original
    place(rel, body)
report['test_only_disabled_modules'] = {name:[item.decode() for item in declarations]
                                        for name,declarations in test_only.items()}
pending = list(files)
while pending:
    rel = pending.pop()
    if not rel.endswith('.rs'):
        continue
    text = read(overlay / rel).decode()
    names = re.findall(r'include_(?:str|bytes)!\(\s*"([^"]+)"', text)
    names += re.findall(r'#\[path\s*=\s*"([^"]+)"\]', text)
    for inc in names:
        target_rel = os.path.normpath(str(Path(rel).parent / inc))
        if target_rel in files:
            continue
        row = by_path[target_rel]
        before = checked_file(R / target_rel, 4*MIB)
        assert before['sha256'] == row['sha256']
        extra_fixtures[target_rel] = before
        place(target_rel, read(R / target_rel))
        pending.append(target_rel)
assert all(checked_file(Path(ref['path']), 32*MIB) == ref for ref in first['bindings'].values())
sandbox = first['sandbox'].copy()
i = sandbox.index('--bind')
assert sandbox[i+1:i+3] == [str(subject)]*2
sandbox[i] = '--ro-bind'
i = sandbox.index('--chdir')
del sandbox[i:i+2]
sandbox += ['--bind', str(work), str(work), '--setenv', 'TMPDIR', str(scratch),
            '--setenv', 'CARGO_MANIFEST_DIR', str(source), '--chdir', str(work)]
peak = 0

def watch():
    global peak
    allocation_check(allocation)
    peak = max(peak, footprints({'unit': work})['unit'])
    if peak > planned - 4*MIB:
        raise ValueError(f'TmpfsStopMargin:{peak}')
    for path, minimum in ((P, root), (R, limits['data_stop_bytes']), (work, 64*MIB)):
        x = os.statvfs(path)
        if x.f_bavail * x.f_frsize < minimum:
            raise ValueError('PhysicalFreeFloor')
    line = next(row for row in Path('/proc/meminfo').read_text().splitlines() if row.startswith('MemAvailable:'))
    if int(line.split()[1])*1024 < limits['host_available_stop_bytes']:
        raise ValueError('HostMemoryFloor')

def run(label, args, max_time):
    start = time.monotonic()
    stop = None
    stdout = work/f'{label}.stdout'
    stderr = work/f'{label}.stderr'
    cmd = [*sandbox, '--', *args]
    with stdout.open('xb') as out, stderr.open('xb') as err:
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=out, stderr=err, start_new_session=True)
        while proc.poll() is None:
            try:
                watch()
                if time.monotonic()-start > max_time:
                    raise ValueError('ChildDeadline')
            except BaseException as ex:
                stop = f'{type(ex).__name__}:{ex}'
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                break
            time.sleep(.15)
        code = proc.wait(timeout=5)
    try:
        os.killpg(proc.pid, 0)
    except ProcessLookupError:
        closed = True
    else:
        os.killpg(proc.pid, signal.SIGKILL)
        closed = False
    report['commands'][label] = dict(argv=cmd, exit_code=code, stop_reason=stop, group_empty=closed,
                                     stdout=checked_file(stdout, MIB), stderr=checked_file(stderr, MIB))
    print(label, code, stop, peak, flush=True)
    if stop or code:
        print(read(stderr)[-4500:].decode(errors='replace'), flush=True)
    assert code == 0 and not stop and closed
    watch()
    return stdout

try:
    type_argv = first['commands']['store-metadata']['argv']
    args = type_argv[type_argv.index('--')+1:]
    args[args.index('--emit=metadata')] = '--emit=link'
    src, = (i for i, a in enumerate(args) if a.endswith('/src/lib.rs'))
    args[src] = str(source/'src/lib.rs')
    program = work / 'journal-unit'
    args[args.index('-o')+1] = str(program)
    args += ['--test', '-Copt-level=1', '-Cstrip=symbols']
    run('build-journal-unit', args, 165)
    report['unit_binary'] = checked_file(program, 32*MIB)
    test = 'journal::tests::one_journal_publication_checks_its_complete_product_once'
    output = read(run('hashed-cas', [str(program), '--exact', test, '--test-threads=1'], 40))
    assert f'test {test} ... ok'.encode() in output and b'1 passed; 0 failed' in output
    output = read(run('journal-unit', [str(program), 'journal::tests::', '--test-threads=1'], 120))
    assert b'0 failed' in output and b'result: ok.' in output
    report['status'] = 'passed'
finally:
    assert verify(R, E, manifest) == native
    assert checked_file(subject/'result.json', MIB) == subject_receipt
    assert all(checked_file(Path(ref['path']), 32*MIB) == ref for ref in files.values())
    assert all(checked_file(Path(ref['path']), 32*MIB) == ref for ref in extra_fixtures.values())
    report.update(peak_tmpfs_bytes=peak, sources=files, new_fixtures=extra_fixtures)
    path = work/'result.json'
    with path.open('x') as out:
        json.dump(report, out, indent=2)
        out.flush()
        os.fsync(out.fileno())
    print(report['status'], path, flush=True)
