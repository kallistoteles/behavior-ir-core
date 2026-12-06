"""Fresh build, root type/axiom checks and separate default-kernel controls."""
from pathlib import Path
import gzip
import hashlib
import json
import os
import resource
import signal
import subprocess
import sys

original=Path(__file__).absolute().parent
p=original.parents[4]
r=Path('/data/repos/behavior-ir-core-033')
f=r/'specs/038-core-production-readiness'
sys.path[:0]=[str(r/'experiments/transition-study036'),str(r/'experiments/kernel037'),str(f/'inputs')]
from kernel_export_v2 import validate_export
from kernel_literal_replay_v2 import wrong_root_proof
from admission_native081 import checked_file
from guarded_storage079 import observe,admit
from runner import GateRunner37,allocation_check
from retention_io068 import sync_retained

os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
resource.setrlimit(resource.RLIMIT_AS,(8*1024**3,8*1024**3))
resource.setrlimit(resource.RLIMIT_CPU,(180,180))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
from run import select_profile,select_allocation

assert p.name=='w039' and not (p/'active-tree.json').exists()
allocation=select_allocation(f,'phase82')
allocation_check(allocation)
profile,profile_sha=select_profile(f,'core-work10g75-root6g-data3792-active')
gate=GateRunner37(profile_path=profile,expected_sha=profile_sha,allocation_path=allocation)
gate.control_paths=(f,)
usage,free=observe(gate)
forecast=dict(cache_growth=0,temporary_growth=16*1024**2,evidence_growth=128*1024,data_growth=128*1024)
admit(gate.limits,usage,free,**forecast)

plan=json.loads((p/'native-stdlib105-admission003/plan.json').read_bytes())
sdk=Path(plan['sdk'])
expected_exporter=next(t for t in plan['checker_configuration']['tools'] if t['path']==str(sdk/'bin/leanexport'))
observed_exporter=checked_file(sdk/'bin/leanexport')
assert {k:observed_exporter[k] for k in ('path','sha256')}==expected_exporter
qualified=json.loads((p/'stdmap091-proof-reused001/replay-tool.json').read_bytes())
binary=Path(qualified['binary']['path'])
assert str(binary)==str(p/'stdmap091-proof-checked001/compiled/kernel-literal-replay')
assert checked_file(binary)==qualified['binary']
sha=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
prior=p/'tmp/decimal-decoder122-proof'
w=p/('tmp/decimal-exact-modes123-'+sys.argv[1])
assert sys.argv[1].isalnum()
w.mkdir(mode=0o700)
project=w/'project'
project.mkdir(mode=0o700)
compiled=w/'compiled'
compiled.mkdir(mode=0o700)
modules=['DecimalExactModes123','DecimalComposition123','Audit123']
inputs={}
for m in modules:
    name=m+'.lean'
    src=(original if m=='Audit123' else original/'project')/name
    data=src.read_bytes()
    (project/name).write_bytes(data)
    inputs[name]=hashlib.sha256(data).hexdigest()
    (project/name).chmod(0o400)
previous=json.loads((prior/'result.json').read_bytes())
assert previous['commands']['export']['exit_code']==0
assert previous['commands']['kernel']['exit_code']==0
assert previous['commands']['kernel-wrong']['exit_code']==1
assert previous['source_and_outputs_unchanged'] is True
assert len(previous['sources'])==2
for name,digest in previous['sources'].items():
    assert sha(prior/'project'/name)==digest
imports=dict(previous['imported_modules'])
for build in previous['builds']:
    for name,ref in build['outputs'].items():
        path=prior/'compiled'/name
        assert str(path)==ref['path']
        imports[str(path)]=ref
constructor=p/'tmp/decimal-constructor121-proof-second'
constructor_receipt=json.loads((constructor/'result.json').read_bytes())
assert constructor_receipt['commands']['kernel']['exit_code']==0
assert constructor_receipt['commands']['kernel-wrong']['exit_code']==1
assert constructor_receipt['source_and_outputs_unchanged'] is True
for name,digest in constructor_receipt['sources'].items():
    assert sha(constructor/'project'/name)==digest
for build in constructor_receipt['builds']:
    for name,ref in build['outputs'].items():
        path=constructor/'compiled'/name
        assert str(path)==ref['path']
        imports[str(path)]=ref
assert len(imports)==130
env=dict(os.environ,**plan['environment'])
env['LEAN_PATH']=os.pathsep.join([str(compiled),str(prior/'compiled'),str(constructor/'compiled'),str(p/'tmp/decimal-payload119-replay/compiled'),str(p/'tmp/decimal-gate118-replay/compiled'),str(original.parent/'legacy115-bound/compiled'),
                                  str(original.parent/'proof-bound/compiled'),plan['environment']['LEAN_PATH']])
env['PATH']=str(sdk/'bin')
env['TMPDIR']=str(w)
def limits():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    for lim,num in [(resource.RLIMIT_AS,8*1024**3),(resource.RLIMIT_CPU,90),
                    (resource.RLIMIT_FSIZE,40*1024**2),(resource.RLIMIT_CORE,0)]:
        resource.setrlimit(lim,(num,num))
def inventory():
    rows={}
    for path in compiled.iterdir():
        if path.name in {'parameters.bin','compression_prover_key.bin'}:
            raise ValueError('Protected name in fresh local outputs')
        assert not path.is_symlink() and path.is_file()
        rows[str(path.relative_to(compiled))]=checked_file(path,8*1024**2)
    return rows

def sources():
    assert {name:sha(project/name) for name in inputs}==inputs
    assert {name:sha(prior/'project'/name) for name in previous['sources']}==previous['sources']
    assert {name:sha(constructor/'project'/name) for name in constructor_receipt['sources']}==constructor_receipt['sources']
    for target,ref in imports.items():
        assert checked_file(Path(target),8*1024**2)==ref

commands={}
def process(argv, stdout, stderr, pass_fds=(), timeout=100):
    proc = subprocess.Popen(
        argv, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, cwd=project,
        env=env, preexec_fn=limits, start_new_session=True, pass_fds=pass_fds,
    )
    try:
        try:
            code = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            code = proc.wait()
    finally:
        try:
            os.killpg(proc.pid, 0)
        except ProcessLookupError:
            pass
        else:
            os.killpg(proc.pid, signal.SIGKILL)
            raise RuntimeError(f'Unclosed process group {proc.pid}')
    return code

def run(label, argv, pass_fds=()):
    out = w / (label + '.stdout')
    err = w / (label + '.stderr')
    with out.open('xb') as stdout, err.open('xb') as stderr:
        code = process(argv, stdout, stderr, pass_fds=pass_fds)
    print(label, code, out.stat().st_size, flush=True)
    if code:
        print(out.read_text()[-2500:], err.read_text()[-2000:], flush=True)
    commands[label] = dict(argv=argv, exit_code=code, stdout=checked_file(out),
                           stderr=checked_file(err), group_empty=True)
    return code, out

def retain(label, raw):
    compressed = gzip.compress(raw, mtime=0)
    assert len(compressed) <= 6 * 1024**2
    path = w / (label + '.jsonl.gz')
    with path.open('xb') as on_disk:
        on_disk.write(compressed)
        on_disk.flush()
        os.fsync(on_disk.fileno())
    assert gzip.decompress(path.read_bytes()) == raw
    return dict(raw_bytes=len(raw), raw_sha256=hashlib.sha256(raw).hexdigest(),
                gzip=checked_file(path), decoded_exact=True)

roots=json.loads((original/'roots.json').read_bytes())
builds=[]
vendor_record=json.loads((p/'tmp/decimal-decoder120-primary/result.json').read_bytes())
found=next(row for row in vendor_record['vendor_sources'] if row['path'].endswith('/constants.rs'))
vendor_path=Path(found['path'])
assert checked_file(vendor_path,1024**2)==found
vendor=vendor_path.read_text()
expected_constants=[
    'pub const OVERFLOW_U96: u128 = 1u128 << 96;',
    'pub const WILL_OVERFLOW_U64: u64 = u64::MAX / 10 - u8::MAX as u64;',
    'pub const BYTES_TO_OVERFLOW_U64: usize = 18;',
    'pub const MAX_SCALE: u8 = 28;',
]
assert all(constant in vendor for constant in expected_constants)
vendor_str=next(row for row in vendor_record['vendor_sources'] if row['path'].endswith('/str.rs'))
str_path=Path(vendor_str['path'])
assert checked_file(str_path,1024**2)==vendor_str
str_source=str_path.read_text()
anchors=[
    'parse_str_radix_10_dispatch::<false, false>(bytes)',
    'parse_str_radix_10_dispatch::<true, false>(bytes)',
    'if POINT && BIG && scale >= 28',
    'else if BIG && overflow_64(data64)',
    'let scale = scale + POINT as u8;',
    'if POINT && scale >= 28',
]
assert all(anchor in str_source for anchor in anchors)
record=dict(format='decimal123.selected-root-replay.v1',profile_sha256=profile_sha,roots=roots,
            prospective=dict(usage=usage,free=free,forecast=forecast),sources=inputs,
            imported_122_sources=previous['sources'],imported_modules=imports,builds=builds,
            commands=commands,vendor_constants=found,constant_declarations=expected_constants,
            vendor_parser=vendor_str,parser_anchors=anchors,
            imported_121_sources=constructor_receipt['sources'],whole_product_complete=False)
current=inventory()
assert not current
try:
    lean=sdk/'bin/lean'
    assert sha(lean)==plan['lean']['sha256']
    for module in modules:
        sources()
        assert inventory()==current
        label='compile-'+module.replace('/','-')
        args=[str(lean),'-DwarningAsError=true','-j1','-s131072','-M4096','-R',str(project),'-o',
              str(compiled/(module+'.olean')),str(project/(module+'.lean'))]
        code,_=run(label,args)
        assert code==0
        updated=inventory()
        assert all(updated[n]==v for n,v in current.items())
        added={n for n in updated if n not in current}
        valid={module+suffix for suffix in ['.olean','.olean.private','.olean.server',
                                            '.olean.hash','.olean.private.hash','.olean.server.hash','.ir','.ir.sig']}
        assert module+'.olean' in added and added<=valid
        builds.append(dict(module=module,outputs={n:updated[n] for n in sorted(added)}))
        current=updated
    assert (w/'compile-Audit123.stdout').read_text().count('depends on axioms:')==3
    assert 'sorryAx' not in (w/'compile-Audit123.stdout').read_text()
    sources()
    cmd = [str(sdk/'bin/leanexport'), 'Audit123', '--', *[root['declaration'] for root in roots]]
    fd = os.memfd_create('DecimalExactModes123-export', os.MFD_CLOEXEC)
    with os.fdopen(fd, 'w+b') as export:
        err = w / 'export.stderr'
        with err.open('xb') as stderr:
            code = process(cmd, export, stderr)
        commands['export'] = dict(argv=cmd, exit_code=code, stderr=checked_file(err), group_empty=True)
        assert code == 0 and not err.stat().st_size and inventory() == current
        export.seek(0)
        raw = export.read(40*1024**2 + 1)
        assert 0 < len(raw) <= 40*1024**2
        policy = validate_export(raw, roots)
        record['export_policy'] = policy
        record['export_custody'] = retain('export', raw)
        export.seek(0)
        code, out = run('kernel', [str(binary), f'/proc/self/fd/{fd}'], (fd,))
        assert code == 0 and 'fresh default kernel accepts' in out.read_text()
    bad = wrong_root_proof(raw, policy, roots)
    validate_export(bad, roots)
    wrong = os.memfd_create('DecimalExactModes123-wrong', os.MFD_CLOEXEC)
    with os.fdopen(wrong, 'w+b') as negative:
        negative.write(bad)
        negative.flush()
        negative.seek(0)
        record['wrong_proof'] = retain('wrong-root', bad)
        code, out = run('kernel-wrong', [str(binary), f'/proc/self/fd/{wrong}'], (wrong,))
        assert code == 1 and 'fresh default kernel rejects' in out.read_text() and 'mismatch' in out.read_text()

finally:
    sources()
    assert checked_file(vendor_path,1024**2)==found
    assert checked_file(str_path,1024**2)==vendor_str
    assert inventory()==current
    record['source_and_outputs_unchanged']=True
    terminal=w/'result.json'
    terminal.write_text(json.dumps(record,indent=2)+'\n')
files=[terminal, *(project/name for name in inputs), *(compiled/name for name in current)]
for cmd in commands.values():
    for channel in ('stdout','stderr'):
        if channel in cmd:
            files.append(Path(cmd[channel]['path']))
for label in ('export_custody','wrong_proof'):
    files.append(Path(record[label]['gzip']['path']))
sync_retained(files, [w.parent,w,project,compiled])
