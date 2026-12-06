"""Specialize the original exact decoder using the pinned compiler."""
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import time
import tomllib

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
growth = dict(cache_growth=0, temporary_growth=11*MIB, evidence_growth=128*1024,
              data_growth=128*1024)
admit(g.limits, usage, free, **growth)

w = guarded(P / 'tmp/decimal-decoder122-specialized')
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

record = dict(format='core038.decimal-decoder122-specialization.v1',profile_sha256=profile_sha,
              prospective=dict(usage=usage,free=free,growth=growth), subject=subject,
              vendor_sources=vendor_refs, tools=qualified, commands={}, whole_product_complete=False)
packet = []
runtime_cap = 10 * MIB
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
    resource.setrlimit(resource.RLIMIT_FSIZE,(8*MIB,)*2)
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

source_ir=P/'tmp/decimal-decoder120-primary'
prior_result=json.loads(read(source_ir/'result.json'))
assert prior_result['source_unchanged'] and prior_result['vendor_sources']==vendor_refs
prior_command=prior_result['commands']['promoted']
prior_ir=source_ir/'promoted.llbc'
assert prior_command['exit_code']==0 and prior_command['group_empty'] and prior_command['stop_reason'] is None
doc=prior_result['build_script_doc']
previous_ir=prior_result['variants']['promoted']['ir']
assert checked_file(prior_ir,8*MIB)==previous_ir
assert checked_file(Path(doc['path']),MIB)==doc
env['OUT_DIR']=str(Path(doc['path']).parent)
env.update(OCAMLRUNPARAM='o=20,v=0x420')
base=prior_command['argv']
record['primary_receipt']=checked_file(source_ir/'result.json',MIB)
record['primary_ir']=previous_ir
target=w/'generated'
target.mkdir(mode=0o700)
try:
    raw=w/'specialized.llbc'
    cmd=base.copy()
    at=cmd.index('--preset')
    assert cmd[at:at+2]==['--preset','aeneas']
    cmd[at:at+2]=['--monomorphize','--lift-associated-types','*',
        '--hide-marker-traits','--hide-allocator','--remove-unused-self-clauses',
        '--remove-adt-clauses','--ops-to-function-calls','--index-to-function-calls',
        '--treat-box-as-builtin','--reconstruct-fallible-operations','--reconstruct-panic-calls',
        '--reconstruct-asserts','--reconstruct-matches','--deallocate-all-locals','--unbind-item-vars']
    cmd[cmd.index('--dest-file')+1]=str(raw)
    code=run('extract-specialized',cmd)
    if raw.exists():
        ref=checked_file(raw,8*MIB)
        packet.append(raw)
        record['ir']=ref
    if code==0:
        model=json.loads(read(raw))
        assert not model['has_errors']
        t=model['translated']
        opts=t['options']
        before=json.loads(read(prior_ir))['translated']['options']
        diff={k:[before.get(k),opts.get(k)] for k in sorted(set(before)|set(opts)) if before.get(k)!=opts.get(k)}
        record['option_difference']=diff
        assert set(diff)=={'dest_file','monomorphize','no_gen_tuple_structs','preset'}
        assert opts['exclude']==opts['opaque']==[] and opts['monomorphize'] is True
        structured=[row for row in t['fun_decls'] if row and isinstance(row['body'],dict)
                    and 'Structured' in row['body']]
        record['structured']=[row['item_meta']['name'] for row in structured]
        frame=json.loads(read(HERE.parent/'precise117b/translation/result.json'))
        trans=frame['commands']['aeneas-105']['argv'][:-2]
        binary=Path(trans[trans.index('--command')+1])
        binary_ref=checked_file(binary,128*MIB)
        assert binary_ref['sha256']=='e856a643058bcf75116746220ba56bd4024fc640f4cd33e04ef031aa253f7632'
        record['binary']=binary_ref
        env['NIX_REMOTE']=trans[trans.index('--store')+1]
        run('strict-specialized',trans+[str(target),str(raw)])
        for path in sorted(target.iterdir()):
            if path.name in {'parameters.bin','compression_prover_key.bin'}:
                raise ValueError('Protected name in fresh local outputs')
            record.setdefault('generated',[]).append(checked_file(path,8*MIB))
            packet.append(path)
        assert checked_file(raw,8*MIB)==ref
        assert checked_file(binary,128*MIB)==binary_ref
    assert checked_file(prior_ir,8*MIB)==previous_ir
    assert checked_file(Path(doc['path']),MIB)==doc
    assert all(checked_file(Path(path),8*MIB)==ref
               for path,ref in prior_result['dependency_artifacts'].items())

finally:
    assert [checked_file(path,MIB) for path in vendor]==vendor_refs
    assert checked_file(Path(subject['path']),MIB)==subject
    record['source_unchanged']=True
    record['local_peak_bytes']=peak
    result=w/'result.json'
    result.write_text(json.dumps(record,indent=2)+'\n')
    sync_retained([*packet,result],[target,w,w.parent])
