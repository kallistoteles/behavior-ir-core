"""Bounded read-only-root type check for the composed transition handoff."""
import hashlib
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import tarfile
import time

R = Path('/data/repos/behavior-ir-core-033')
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded, GateRunner37, allocation_check
from run import select_profile, select_allocation
from guarded_storage079 import footprints, observe, admit
from admission_native081 import checked_file, checked_tool
from source_manifest import verify

MIB = 1024**2
BWRAP = '/nix/store/dk88liwfgr1c3zgv1ic54kd01x58if5q-bubblewrap-0.13.1/bin/bwrap'
PROFILE = 'core-work10g75-root6g-data3792-active'
ROOT_MIN = 4 * 1024**3
TMP_LIMIT = 40 * MIB
DATA_ALLOWANCE = 8 * 1024
mode = sys.argv[1]
phase = sys.argv[2] if len(sys.argv) > 2 else 'phase111'
assert mode in ('journal', 'handoff') and len(sys.argv) <= 3
assert not guarded(P / 'active-tree.json').exists()
allocation = select_allocation(F, phase)
profile, profile_hash = select_profile(F, PROFILE)
gate = GateRunner37(profile_path=profile, expected_sha=profile_hash, allocation_path=allocation)
os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
for kind, bound in [(resource.RLIMIT_AS, 8 * 1024**3), (resource.RLIMIT_CPU, 210),
                    (resource.RLIMIT_FSIZE, 32 * MIB), (resource.RLIMIT_CORE, 0)]:
    resource.setrlimit(kind, (bound, bound))

usage, free = observe(gate)
known = ['129-typed', '129-typed-checked', '129-typed-resumed', '129-endpoint-checked', '130-replay',
         '131-commit', '132-content', '132-content-retry', '133-recovery', '134-journal-fault',
         '136-codec-red', '136-codec-green', '137-recovery', '138-recovery']
ram_paths = [Path('/dev/shm') / f'behavior-core{tag}-{os.getuid()}' for tag in known]
ram_paths += [Path('/dev/shm') / n for n in [
    'core038-transition138-first', 'core038-transition138-source', 'core038-transition138-check',
    'core038-transition139-journal', 'core038-transition139-handoff',
    'core038-transition139-journal-retry', 'core038-transition139-handoff-retry']]
ram = sum(footprints({path.name: path for path in ram_paths if guarded(path).exists()}).values())
charged = {**usage, 'temporary': usage['temporary'] + ram}
# An explicit diagnostic ceiling. Native disk-backed measurements still use PROFILE as recorded.
limits = {**gate.limits, 'root_admission_bytes': ROOT_MIN, 'root_stop_bytes': ROOT_MIN}
admit(limits, charged, free, temporary_growth=TMP_LIMIT,
      evidence_growth=DATA_ALLOWANCE, data_growth=DATA_ALLOWANCE)
work = guarded(Path('/dev/shm') / f'core038-transition139-{mode}-retry')
work.mkdir(mode=0o700)
assert work.stat().st_dev != R.stat().st_dev and work.stat().st_dev != P.stat().st_dev
deps = guarded(P / 'target/release/deps')
scratch = work / 'tmp'
scratch.mkdir()
overlay = work / 'sources'
scoped_tools = json.loads(read(F / 'inputs/tools.json'))['native']
compiler = checked_tool(scoped_tools['rustc'])
bwrap = checked_file(Path(BWRAP), 2 * MIB)
sandbox = [BWRAP, '--unshare-all', '--die-with-parent', '--new-session', '--clearenv',
           '--dev', '/dev', '--proc', '/proc',
           '--ro-bind', '/nix/store', '/nix/store', '--ro-bind', str(deps), str(deps),
           '--bind', str(work), str(work),
           '--setenv', 'TMPDIR', str(scratch), '--setenv', 'TZ', 'UTC', '--chdir', str(work)]
scope = dict(format='core038.readonly-root-typecheck139.v1', mode=mode,
             controller=checked_file(Path(__file__), MIB), profile_sha256=profile_hash,
             allocation=checked_file(allocation, MIB), root_os_reserve=ROOT_MIN,
             unchanged_disk_backed_root_reserve=gate.limits['root_admission_bytes'],
             scratch_limit=TMP_LIMIT, evidence_limit=DATA_ALLOWANCE, free_before=free, charged=charged,
             sandbox=sandbox, compiler=compiler, bwrap=bwrap, commands={}, whole_product_complete=False)
plan = work / 'prospective.json'
with plan.open('x') as out:
    json.dump(scope, out, indent=2)
    out.flush()
    os.fsync(out.fileno())
print('admitted', mode, free, flush=True)
peak = 0

def watch():
    global peak
    allocation_check(allocation)
    size = footprints({'work': work})['work']
    peak = max(peak, size)
    if size > TMP_LIMIT - 2 * MIB:
        raise ValueError(f'TmpfsStopMargin:{size}')
    for path, minimum in ((P, ROOT_MIN), (R, limits['data_stop_bytes']), (work, 64 * MIB)):
        x = os.statvfs(path)
        if x.f_bavail * x.f_frsize < minimum:
            raise ValueError('PhysicalFreeFloor')
    line = next(row for row in Path('/proc/meminfo').read_text().splitlines() if row.startswith('MemAvailable:'))
    if int(line.split()[1]) * 1024 < limits['host_available_stop_bytes']:
        raise ValueError('HostMemoryFloor')

def execute(label, arguments, extra=()):
    stdout, stderr = (work / f'{label}.{kind}' for kind in ('stdout', 'stderr'))
    argv = [*sandbox, *extra, '--', *arguments]
    start = time.monotonic()
    stop = None
    with stdout.open('xb') as out, stderr.open('xb') as err:
        proc = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                start_new_session=True)
        while proc.poll() is None:
            try:
                watch()
                if time.monotonic() - start > 100:
                    raise ValueError('WorkDeadline')
            except BaseException as ex:
                stop = f'{type(ex).__name__}:{ex}'
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                break
            time.sleep(.1)
        code = proc.wait(timeout=5)
    try:
        os.killpg(proc.pid, 0)
    except ProcessLookupError:
        closed = True
    else:
        os.killpg(proc.pid, signal.SIGKILL)
        closed = False
    scope['commands'][label] = dict(argv=argv, exit_code=code, stop_reason=stop, group_empty=closed,
                                    stdout=checked_file(stdout, MIB), stderr=checked_file(stderr, MIB))
    print(label, code, stop, peak, flush=True)
    if code or stop:
        print(read(stderr)[-6500:].decode(errors='replace'), flush=True)
    assert not stop and closed and code == 0
    watch()

old_path = E / 'recovery133/result.json'
old = json.loads(read(old_path))
manifest = old['native_source_manifest']
native = verify(R, E, manifest)
assert len(native) == 1631 and old['source_unchanged'] and old['exact_unchanged_products'] == 22
guard = json.loads(read(E / 'codec136-green/result.json'))
overrides = {row['path']: row for row in json.loads(read(E / 'transition138-source.json'))['paths']}
assert guard['source_manifest'] == manifest and len(overrides) == 4
originals = {}
staged = {}
bindings = {}
closed_archive = P / 'tmp/custody-journal134-release-fault/result.json'
custody = json.loads(read(closed_archive))
arc = guarded(Path(custody['archive']['path']))
assert arc.parent == closed_archive.parent
assert custody['exact_payloads_verified'] and custody['receipts']['133'] == checked_file(old_path, MIB)
assert checked_file(arc, 26 * MIB) == custody['archive']
artifacts = {}
status = 'incomplete'
try:
    python = '/nix/store/15120b86w96z11g40jksih7vmr49pqzb-python3-3.13.15-env/bin/python3'
    execute('mounts', [python, '-B', '-c', '''import os
from pathlib import Path
for p in ("/nix/store", os.environ["DEP_PATH"]):
 assert os.statvfs(p).f_flag & os.ST_RDONLY
p=Path(os.environ["TMPDIR"])/"write-control"
p.write_text("tmpfs")
assert p.read_text()=="tmpfs"
assert not Path(os.environ["PRIVATE_PATH"]).exists()
print("Nix and dependencies read-only; tmpfs writable; historical root absent.")
'''], ['--setenv', 'DEP_PATH', str(deps), '--setenv', 'PRIVATE_PATH', str(P / 'tmp')])
    for rel, prior in sorted(old['staged'].items()):
        path = Path(rel)
        if not (rel.startswith('crates/behavior-store/src/') or rel.startswith('tests/fixtures/')
                or rel.startswith('crates/behavior-store/tests/')):
            continue
        assert not path.is_absolute() and not set(path.parts) & {'..', 'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json'}
        ref = guard['staged'][rel] if path.name == 'journal.rs' and rel.endswith('/src/journal.rs') else prior
        src = guarded(Path(ref['path']))
        assert checked_file(src, 4 * MIB) == ref
        if mode == 'handoff' and rel in overrides:
            row = overrides[rel]
            assert ref['sha256'] == row['baseline_sha256']
            src = guarded(Path('/dev/shm/core038-transition138-source') / path.name)
            ref = checked_file(src, 4 * MIB)
            assert all(ref[k] == row[k] for k in ('sha256', 'bytes'))
        target = guarded(overlay / rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(read(src))
        originals[str(src)] = ref
        staged[rel] = checked_file(target, 4 * MIB)
    assert (overrides.keys() <= staged.keys())
    with tarfile.open(arc, 'r:xz') as pack:
        for lib in ('behavior_core', 'behavior_verify'):
            ref = old['built_artifacts'][lib]
            name = '133/' + lib
            assert custody['members'][name]['ref'] == ref
            item = pack.getmember(name)
            assert item.isfile() and item.size == ref['bytes'] < 32 * MIB
            stream = pack.extractfile(item)
            assert stream is not None
            dest = guarded(work / Path(ref['path']).name)
            with dest.open('xb') as file:
                file.write(stream.read(item.size + 1))
            checked = checked_file(dest, 32 * MIB)
            assert all(checked[k] == ref[k] for k in ('sha256', 'bytes'))
            bindings[lib] = checked
            watch()
    prior = old['commands']['build-behavior_store']['argv']
    argv = prior.copy()
    assert argv[0] == compiler['path'] and argv[1:3] == ['--crate-name', 'behavior_store']
    src_index, = (i for i, x in enumerate(argv) if x.endswith('/src/lib.rs'))
    source = overlay / 'crates/behavior-store'
    argv[src_index] = str(source / 'src/lib.rs')
    release_meta = work / 'libbehavior_store.rmeta'
    argv[argv.index('-o') + 1] = str(release_meta)
    argv[argv.index('--emit=link')] = '--emit=metadata'
    for i, argument in enumerate(argv):
        if argument == '--extern':
            name, path = argv[i+1].split('=', 1)
            if name in bindings:
                argv[i+1] = f'{name}={bindings[name]["path"]}'
            else:
                assert Path(path).parent == deps
                bindings[name] = checked_file(guarded(Path(path)), 32 * MIB)
                assert bindings[name] == old['dependency_inputs'][path]
        if argument.startswith('-Ldependency=/dev/shm/behavior-core133-recovery-'):
            argv[i] = f'-Ldependency={work}'
    execute('store-metadata', argv, ['--setenv', 'CARGO_MANIFEST_DIR', str(source)])
    artifacts['store_metadata'] = checked_file(release_meta, 16 * MIB)
    status = 'passed'
finally:
    assert verify(R, E, manifest) == native
    for refs in (originals, staged, bindings, artifacts):
        assert all(checked_file(Path(ref['path']), 32 * MIB) == ref for ref in refs.values())
    assert checked_file(arc, 26 * MIB) == custody['archive']
    scope.update(status=status, native_source_manifest=manifest, sources=staged, inputs=originals,
                 artifacts=artifacts, bindings=bindings, peak_tmpfs_bytes=peak,
                 ordinary_durable_endpoint_measured=False)
    output = work / 'result.json'
    with output.open('x') as out:
        json.dump(scope, out, indent=2)
        out.flush()
        os.fsync(out.fileno())
    print(status, output, flush=True)
