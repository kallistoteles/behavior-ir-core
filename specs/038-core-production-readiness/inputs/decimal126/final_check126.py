"""Check the strict exact-decoder Lean output with the existing text model."""
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import time
import re
import tarfile

HERE = Path(__file__).absolute().parent
P = HERE.parents[4]
R = Path('/data/repos/behavior-ir-core-033')
F = R / 'specs/038-core-production-readiness'
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from admission_native081 import checked_file, checked_tool
from guarded_storage079 import footprints, observe, admit
from retention_io068 import sync_retained
from runner import GateRunner37, allocation_check, guarded, read
from run import select_profile, select_allocation

if P.name != 'w039' or guarded(P / 'active-tree.json').exists():
    raise ValueError('LiveNativeTree')
os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3,) * 2)
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
resource.setrlimit(resource.RLIMIT_CPU, (150, 150))
allocation = select_allocation(F, 'phase82')
allocation_check(allocation)
profile, profile_sha = select_profile(F, 'core-work10g75-root6g-data3792-active')
g = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
usage, free = observe(g)
MIB = 1024**2
growth = dict(cache_growth=0, temporary_growth=2*MIB, evidence_growth=128*1024,
              data_growth=128*1024)
admit(g.limits, usage, free, **growth)

w = guarded(P / 'tmp/decimal-decoder126-lean-checked')
w.mkdir(mode=0o700)
root = guarded(P / 'cargo-home/registry/src/index.crates.io-1949cf8c6b5b557f/rust_decimal-1.43.0')
vendor = [root / n for n in ('Cargo.toml', 'build.rs', 'src/lib.rs', 'src/str.rs', 'src/decimal.rs',
                            'src/constants.rs', 'src/error.rs')]
vendor_refs = [checked_file(path, MIB) for path in vendor]
subject = checked_file(R / 'crates/behavior-core/src/decimal.rs', MIB)
assert subject['sha256'] == 'ad943c341bd1e4661a1ad9fa5b4a602e22c2b56477b8bb7ea03f5c465da8d32f'
tools = json.loads(read(F / 'inputs/tools.json'))
qualified = {k:checked_tool(tools['analysis'][k]) for k in ('cargo','rustc','charon','charon-driver')}
env = dict(os.environ, **tools['analysis_environment'])
env.update(CARGO_HOME=str(P/'cargo-home'), CARGO_TARGET_DIR=str(w/'target'),
           CHARON_CACHE_DIR=str(w/'charon-cache'), TMPDIR=str(w), PYTHONDONTWRITEBYTECODE='1')
env['RUSTFLAGS'] += ' -Clinker-features=-lld -Zalways-encode-mir'
for inherited in ('RUSTC_WRAPPER','RUSTC_WORKSPACE_WRAPPER','CARGO_ENCODED_RUSTFLAGS'):
    env.pop(inherited,None)

record = dict(format='core038.decimal-decoder126-lean-checked.v1',profile_sha256=profile_sha,
              prospective=dict(usage=usage,free=free,growth=growth), subject=subject,
              vendor_sources=vendor_refs, tools=qualified, commands={}, whole_product_complete=False)
packet = []
runtime_cap = 1536 * 1024
peak = 0

def check_live():
    global peak
    allocation_check(allocation)
    peak = max(peak,footprints({'local':w})['local'])
    if peak >= runtime_cap:
        raise ValueError('LocalTemporaryCap')
    for base,key in ((P,'root_stop_bytes'),(R,'data_stop_bytes')):
        fs=os.statvfs(base)
        if fs.f_bavail*fs.f_frsize < g.limits[key]:
            raise ValueError('PhysicalFreeFloor')

def limits():
    resource.setrlimit(resource.RLIMIT_FSIZE,(3*MIB,)*2)
    resource.setrlimit(resource.RLIMIT_CPU,(80,80))

def run(label,argv):
    print(label,'start',flush=True)
    out=w/(label+'.stdout'); err=w/(label+'.stderr')
    stop=None
    with out.open('xb') as stdout, err.open('xb') as stderr:
        proc=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,
                              cwd=w,env=env,preexec_fn=limits,start_new_session=True)
        started=time.monotonic()
        while proc.poll() is None:
            try:
                check_live()
                if time.monotonic()-started>100:
                    raise ValueError('Deadline')
            except BaseException as exc:
                stop=f'{type(exc).__name__}:{exc}'
                os.killpg(proc.pid,signal.SIGKILL)
                break
            time.sleep(0.10)
        code=proc.wait(timeout=5)
    try:
        os.killpg(proc.pid,0)
    except ProcessLookupError:
        closed=True
    else:
        os.killpg(proc.pid,signal.SIGKILL)
        closed=False
    record['commands'][label]=dict(argv=argv,exit_code=code,stop_reason=stop,group_empty=closed,
        elapsed_seconds=time.monotonic()-started,stdout=checked_file(out,8*MIB),stderr=checked_file(err,8*MIB))
    packet.extend([out,err])
    print(label,code,'peak',peak,'stop',stop,flush=True)
    if code or stop:
        print(err.read_bytes()[-4200:].decode(errors='replace'),flush=True)
    assert closed and stop is None
    check_live()
    return code

i=F/'inputs'
src=P/'tmp/decimal-decoder126-elaborated'
receipt=json.loads(read(src/'result.json'))
record['exact_receipt']=checked_file(src/'result.json',MIB)
assert receipt['source_unchanged'] and not receipt['whole_product_complete']
for key in ('extract-indexed','strict-indexed','compare'):
    cmd=receipt['commands'][key]
    assert cmd['exit_code']==0 and cmd['group_empty'] and cmd['stop_reason'] is None
bindings={Path(ref['path']).name: ref for ref in receipt['generated']}
assert checked_file(src/'indexed.llbc',3*MIB)==receipt['ir']
assert all(checked_file(Path(ref['path']),MIB)==ref for ref in bindings.values())
plan=json.loads(read(P/'native-stdlib105-admission003/plan.json'))
sdk=Path(plan['sdk'])
bin_path=sdk/'bin/lean'
pins=next(t for t in plan['checker_configuration']['tools'] if t['path']==str(bin_path))
record['lean']=checked_tool(pins)
env.clear()
env.update(os.environ,**plan['environment'])
project=w/'project'
compiled=w/'compiled'
for rootdir in (project,compiled):
    (rootdir/'Indexed').mkdir(parents=True,mode=0o700)
env.update(PATH=str(sdk/'bin'),TMPDIR=str(w),
           LEAN_PATH=os.pathsep.join([str(compiled),plan['environment']['LEAN_PATH']]))
modules=['Indexed/Types','Indexed/FunsExternal','Indexed/Funs','Indexed']
record['inputs']={}
for module in modules:
    name=module+'.lean'
    path=project/name
    if module=='Indexed/FunsExternal':
        external=i/'decimal121/FunsExternal.lean'
        body=read(external)
        assert body.count(b'public import Constructor.Types')==1
        data=body.replace(b'public import Constructor.Types',b'public import Indexed.Types')
        record['external_original']=checked_file(external,MIB)
    else:
        data=read(Path(bindings[path.name]['path']))
    path.write_bytes(data)
    path.chmod(0o400)
    packet.append(path)
    record['inputs'][name]=checked_file(path,MIB)
try:
    for module in modules:
        if run('check-'+module.replace('/','-'),[str(bin_path),'-DwarningAsError=true','-j1',
                    '-s131072','-M4096','-R',str(project),'-o',str(compiled/(module+'.olean')),
                    str(project/(module+'.lean'))]):
            break
finally:
    assert all(checked_file(project/name,MIB)==ref for name,ref in record['inputs'].items())
    assert all(checked_file(Path(ref['path']),MIB)==ref for ref in bindings.values())
    assert checked_file(src/'indexed.llbc',3*MIB)==receipt['ir']
    assert checked_file(Path(subject['path']),MIB)==subject
    assert checked_file(Path(record['external_original']['path']),MIB)==record['external_original']
    record['artifacts']=[]
    for base in (compiled,compiled/'Indexed'):
        for path in sorted(base.iterdir()):
            assert path.name not in {'parameters.bin','compression_prover_key.bin'}
            if path==compiled/'Indexed':
                continue
            record['artifacts'].append(checked_file(path,3*MIB))
            packet.append(path)
    record['source_unchanged']=True
    record['local_peak_bytes']=peak
    result=w/'result.json'
    result.write_text(json.dumps(record,indent=2)+'\n')
    sync_retained([*packet,result],{w,w.parent,*(path.parent for path in packet)})
