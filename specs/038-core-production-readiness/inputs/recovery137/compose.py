"""Rebuild the measured 135 endpoint with the exact published Journal fix."""
import gzip
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import tarfile
import time

R = Path("/data/repos/behavior-ir-core-033")
F = R / "specs/038-core-production-readiness"
E = F / "evidence"
P = Path("/var/tmp/behavior-ir-core036-v2/w039")
sys.path[:0] = [str(R / "experiments/kernel037"), str(F / "inputs")]
from runner import read, guarded, allocation_check, GateRunner37
from run import select_profile, select_allocation
from guarded_storage079 import observe, admit, footprints
from admission_native081 import checked_file, checked_tool
from retention_io068 import sync_retained
from source_manifest import verify

MIB = 1024**2
assert not guarded(P / "active-tree.json").exists()
mode = sys.argv[1] if len(sys.argv) > 1 else 'journal'
assert mode in ('journal', 'transition-handoff') and len(sys.argv) <= 3
phase = sys.argv[2] if len(sys.argv) == 3 else 'phase111'
allocation = select_allocation(F, phase)
profile, profile_sha = select_profile(F, "core-work10g75-root6g-data3792-active")
gate = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
for kind, bound in [(resource.RLIMIT_AS, 8 * 1024**3), (resource.RLIMIT_CPU, 450),
                    (resource.RLIMIT_FSIZE, 32 * MIB), (resource.RLIMIT_CORE, 0)]:
    resource.setrlimit(kind, (bound, bound))

usage, free = observe(gate)
known_ram = ('129-typed', '129-typed-checked', '129-typed-resumed', '129-endpoint-checked',
             '130-replay', '131-commit', '132-content', '132-content-retry', '133-recovery',
             '134-journal-fault', '136-codec-red', '136-codec-green')
ram = {tag: Path('/dev/shm') / f'behavior-core{tag}-{os.getuid()}' for tag in known_ram}
candidate_source = Path('/dev/shm/core038-transition138-source')
source_index = E / 'transition138-source.json'
source_overrides = {}
if mode == 'transition-handoff':
    rows = json.loads(read(source_index))['paths']
    assert {row['path'] for row in rows} == {
        'crates/behavior-store/src/' + name for name in ('lib.rs', 'store.rs', 'journal.rs', 'memory.rs')
    }
    source_overrides = {row['path']: row for row in rows}
source_scopes = tuple(Path('/dev/shm') / name for name in (
    'core038-transition138-source', 'core038-transition138-first', 'core038-transition138-check',
    f'behavior-core137-recovery-{os.getuid()}', f'behavior-core138-recovery-{os.getuid()}',
))
extra_ram = {path.name: path for path in source_scopes if guarded(path).exists()}
existing_ram = sum(footprints({tag: path for tag, path in (ram | extra_ram).items() if guarded(path).exists()}).values())
charged = {**usage, "temporary": usage["temporary"] + existing_ram}
receipt_budget = 40 * 1024
projection = dict(temporary_growth=76 * MIB, evidence_growth=receipt_budget, data_growth=receipt_budget)
admit(gate.limits, charged, free, **projection)

old_path = E / 'recovery133/result.json'
old = json.loads(read(old_path))
manifest = old['native_source_manifest']
baseline = verify(R, E, manifest)
assert len(baseline) == 1631
assert old['source_unchanged'] and old['exact_unchanged_products'] == 22
assert all(x['group_empty'] and x['exit_code'] == 0 and x['stop_reason'] is None for x in old['commands'].values())
guard_path = E / 'codec136-green/result.json'
guard = json.loads(read(guard_path))
assert guard['source_manifest'] == manifest
assert not guard['observations']['acknowledged_but_unreadable']
assert all(x['group_empty'] and x['exit_code'] == 0 and x['stop_reason'] is None for x in guard['commands'].values())
publication_path = E / 'research-status136-publication001.json'
publication = json.loads(read(publication_path))
assert publication['branch_head_verified'] and publication['commit'] == '6f0c5a2c8b173e52b189d89f88bd48a338f7ca67'

upstream = ram['133-recovery']
section = '137' if mode == 'journal' else '138'
w = guarded(Path('/dev/shm') / f'behavior-core{section}-recovery-{os.getuid()}')
work = guarded(P / f'tmp/compose{section}')
w.mkdir(mode=0o700)
work.mkdir(mode=0o700)
stage = w / 'sources'
logs = work / 'logs'
logs.mkdir()
tools = json.loads(read(F / 'inputs/tools.json'))['native']
compiler = checked_tool(tools['rustc'])
linker = checked_tool(tools['cc'])
replacement = 'crates/behavior-store/src/journal.rs'
assert replacement in old['staged'] and replacement in guard['staged']
scope = {}
commands = {}
artifacts = {}
peak = 0
output = {}
dependencies = {}
status = 'incomplete'

def watch():
    global peak
    allocation_check(allocation)
    size = sum(footprints({'ram': w, 'disk': work}).values())
    peak = max(size, peak)
    if size > projection['temporary_growth'] - 4 * MIB:
        raise ValueError(f'TemporaryStopMargin {size}')
    if charged['temporary'] + size > gate.limits['temporary_bytes']:
        raise ValueError('AggregateTemporaryLimit')
    if sum(charged.values()) + size > gate.limits['combined_bytes']:
        raise ValueError('AggregateCombinedLimit')
    for path, key in [(P, 'root_stop_bytes'), (R, 'data_stop_bytes')]:
        fs = os.statvfs(path)
        if fs.f_bavail * fs.f_frsize < gate.limits[key]:
            raise ValueError('PhysicalFreeFloor')
    line = next(row for row in Path('/proc/meminfo').read_text().splitlines() if row.startswith('MemAvailable:'))
    if int(line.split()[1]) * 1024 < gate.limits['host_available_stop_bytes']:
        raise ValueError('HostMemoryFloor')

def execute(label, argv, extra=None):
    out, err = (logs / f'{label}.{stream}' for stream in ('stdout', 'stderr'))
    started = time.monotonic()
    stop = None
    with out.open('xb') as stdout, err.open('xb') as stderr:
        proc = subprocess.Popen(argv, cwd=w, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                                start_new_session=True, env={**os.environ, 'TMPDIR': str(w), 'TZ': 'UTC',
                                                              **(extra or {})})
        while proc.poll() is None:
            try:
                watch()
                if time.monotonic() - started > 240:
                    raise ValueError('ChildDeadline')
            except BaseException as error:
                stop = f'{type(error).__name__}:{error}'
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                break
            time.sleep(.2)
        code = proc.wait(timeout=5)
    try:
        os.killpg(proc.pid, 0)
    except ProcessLookupError:
        closed = True
    else:
        os.killpg(proc.pid, signal.SIGKILL)
        closed = False
    commands[label] = dict(argv=argv, exit_code=code, stop_reason=stop, group_empty=closed,
                           stdout=checked_file(out, MIB), stderr=checked_file(err, MIB),
                           elapsed_seconds=time.monotonic() - started)
    print(label, code, stop, peak, flush=True)
    if code or stop:
        print(read(err)[-3500:].decode(errors='replace'), flush=True)
    assert code == 0 and closed and stop is None
    watch()

def source_path(rel):
    sub = Path(rel)
    assert not sub.is_absolute() and not set(sub.parts) & {'..', 'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json'}
    return guarded(stage / sub)

def compile_from_prior(tag):
    args = old['commands'][f'build-{tag}']['argv'].copy()
    assert args[0] == compiler['path'] and args[1:3] == ['--crate-name', tag]
    out = guarded(w / Path(old['built_artifacts'][tag]['path']).name)
    args[args.index('-o') + 1] = str(out)
    src_index, = (i for i, a in enumerate(args) if a.endswith(('/src/lib.rs', '/src/main.rs')))
    original_src = Path(args[src_index])
    if original_src.is_relative_to(upstream / 'sources'):
        args[src_index] = str(source_path(original_src.relative_to(upstream / 'sources')))
    env = {'CARGO_MANIFEST_DIR': str(Path(args[src_index]).parent.parent)}
    if tag == 'behavior_models':
        env.update(old['exact_model_build_stamp'])
    args = [f'-Ldependency={w}' if a == f'-Ldependency={upstream}' else
            a.replace('metadata=recovery133_', 'metadata=recovery137_', 1)
            if a.startswith('-Cmetadata=recovery133_') else a
            for a in args]
    for i, flag in enumerate(args):
        if flag != '--extern':
            continue
        name, raw = args[i + 1].split('=', 1)
        path = Path(raw)
        if path.is_relative_to(upstream):
            ref = artifacts[name]
            path = Path(ref['path'])
        else:
            ref = old['dependency_inputs'][raw]
        assert checked_file(path, 32 * MIB) == ref
        dependencies[str(path)] = ref
        args[i + 1] = f'{name}={path}'
    assert f'-Clinker={linker["path"]}' in args
    execute('build-' + tag, args, env)
    artifacts[tag] = checked_file(out, 32 * MIB)

custody_path = P / 'tmp/custody-journal134-release-fault/result.json'
custody = json.loads(read(custody_path))
archive = Path(custody['archive']['path'])
assert archive.parent == custody_path.parent and custody['exact_payloads_verified']
assert custody['receipts']['133'] == checked_file(old_path, MIB)
assert checked_file(archive, 26 * MIB) == custody['archive']
model_rows = old['model_inputs']
assert len(model_rows) == 120
def check_models():
    for row in model_rows:
        ref = checked_file(R / row['path'], 4 * MIB)
        assert all(ref[key] == row[key] for key in ('sha256', 'bytes'))

try:
    check_models()
    for rel, prior in sorted(old['staged'].items()):
        path = source_path(rel)
        selected = guard['staged'][rel] if rel == replacement else prior
        src = Path(selected['path'])
        assert checked_file(src, 4 * MIB) == selected
        if rel == replacement:
            recorded, = (x for x in publication['files'] if x['path'] == rel)
            assert selected['sha256'] == recorded['sha256']
        path.parent.mkdir(parents=True, exist_ok=True)
        if rel in source_overrides:
            row = source_overrides[rel]
            assert selected['sha256'] == row['baseline_sha256']
            src = guarded(candidate_source / Path(rel).name)
            item = checked_file(src, 4 * MIB)
            assert all(item[key] == row[key] for key in ('sha256', 'bytes'))
        path.write_bytes(read(src))
        scope[rel] = checked_file(path, 4 * MIB)
    assert {rel for rel, x in scope.items() if x['sha256'] != old['staged'][rel]['sha256']} == {replacement} | set(source_overrides)
    with tarfile.open(archive, 'r:xz') as pack:
        for lib in ('behavior_core', 'behavior_verify'):
            ref = old['built_artifacts'][lib]
            key = '133/' + lib
            assert custody['members'][key]['ref'] == ref
            member = pack.getmember(key)
            assert member.isfile() and member.size == ref['bytes'] < 32 * MIB
            stream = pack.extractfile(member)
            assert stream is not None
            path = guarded(w / Path(ref['path']).name)
            with path.open('xb') as file:
                file.write(stream.read(member.size + 1))
            checked = checked_file(path, 32 * MIB)
            assert all(ref[k] == checked[k] for k in ('sha256', 'bytes'))
            artifacts[lib] = checked
            watch()
    for tag in ('behavior_store', 'behavior_engine', 'behavior_models', 'candidate_endpoint079'):
        compile_from_prior(tag)
    subject = artifacts['candidate_endpoint079']
    prior = old['built_artifacts']['candidate_endpoint079']
    assert checked_file(Path(prior['path']), 32 * MIB) == prior and prior['sha256'] != subject['sha256']
    original_products = P / 'tmp/endpoint128-profile-filtered/products'
    list_path = original_products.parent / 'result.json'
    old_files = json.loads(read(list_path))['non_timing_products']
    assert len(old_files) == 22 and len({row['name'] for row in old_files}) == 22
    for label, executable in [('baseline', prior['path']), ('candidate', subject['path'])]:
        destination = work / label
        execute(label + '-endpoint', [executable, 'run', str(destination), '256', '8', '0', '2'])
        execute(label + '-restart', [executable, 'restart', str(destination)])
        result = json.loads(read(destination / 'result.json'))
        restart = json.loads(read(destination / 'restart-result.json'))
        assert result['sample_count'] == 2 and result['full_original_eight_observations']
        assert restart['no_append'] and restart['exact_original_response'] and restart['history'] == result['final_history']
        verified = []
        for row in old_files:
            sub = Path(row['name'])
            assert not sub.is_absolute() and not set(sub.parts) & {'..', 'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json'}
            ref = checked_file(original_products / sub, 4 * MIB)
            assert ref['sha256'] == row['sha256']
            new = checked_file(destination / sub, 4 * MIB)
            assert read(destination / sub) == read(original_products / sub)
            verified.append(new)
        output[label] = dict(timing=result, restart=restart, exact_files=verified)
    assert output['baseline']['restart']['history'] == output['candidate']['restart']['history']
    assert output['baseline']['restart']['response_sha256'] == output['candidate']['restart']['response_sha256']
    status = 'passed'
finally:
    assert verify(R, E, manifest) == baseline
    assert checked_file(archive, 26 * MIB) == custody['archive']
    for group in (artifacts, dependencies, scope):
        assert all(checked_file(Path(ref['path']), 32 * MIB) == ref for ref in group.values())
    check_models()
    receipt = dict(format='core038.composed-endpoint.v1', mode=mode, status=status, whole_product_complete=False,
                   controller=checked_file(Path(__file__), MIB), profile_sha256=profile_sha,
                   allocation=checked_file(allocation, MIB), source_manifest=manifest,
                   inputs=[checked_file(p, MIB) for p in (old_path, guard_path, publication_path, custody_path)],
                   staged=scope, commands=commands, artifacts=artifacts, dependencies=dependencies,
                   product=output, prospective=dict(charged=charged, free=free, projection=projection),
                   temporary_peak_bytes=peak, source_unchanged=True)
    closed = work / 'result.json'
    closed.write_text(json.dumps(receipt, indent=2) + '\n')
    sync_retained([closed], [work])
    path = E / f'compose{section}.json.gz'
    blob = gzip.compress(read(closed), compresslevel=1, mtime=0)
    assert len(blob) + 4096 <= receipt_budget
    with path.open('xb') as stream:
        stream.write(blob)
    sync_retained([path], [E])
    print(status, len(output), peak, flush=True)
