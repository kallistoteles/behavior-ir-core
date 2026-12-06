"""Translate and natively compare a bounds-checked split expression."""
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
growth = dict(cache_growth=0, temporary_growth=4*MIB, evidence_growth=128*1024,
              data_growth=128*1024)
admit(g.limits, usage, free, **growth)

w = guarded(P / 'tmp/decimal-decoder125-indexed')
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

record = dict(format='core038.decimal-decoder125-indexed.v1',profile_sha256=profile_sha,
              prospective=dict(usage=usage,free=free,growth=growth), subject=subject,
              vendor_sources=vendor_refs, tools=qualified, commands={}, whole_product_complete=False)
packet = []
runtime_cap = 3 * MIB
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
    resource.setrlimit(resource.RLIMIT_FSIZE,(1*MIB,)*2)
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
assert prior_command['exit_code']==0 and prior_command['group_empty'] and prior_command['stop_reason'] is None
doc=prior_result['build_script_doc']
assert checked_file(Path(doc['path']),MIB)==doc
env['OUT_DIR']=str(Path(doc['path']).parent)
env.update(OCAMLRUNPARAM='o=20,v=0x420')
mode='indexed'
record['mode']=mode
record['primary_receipt']=checked_file(source_ir/'result.json',MIB)
target=w/'generated'
target.mkdir(mode=0o700)
slice_source=Path('/var/tmp/behavior-ir-core036-v2/w001/analysis-toolchain/a0039/sysroot/lib/rustlib/src/rust/library/core/src/slice/mod.rs')
slice_ref=checked_file(slice_source,2*MIB)
record['slice_source']=slice_ref
source_line=slice_source.read_text().splitlines()[200].strip()
assert source_line=='if let [first, tail @ ..] = self { Some((first, tail)) } else { None }'
probe=HERE/'split_indexed.rs'
probe_ref=checked_file(probe,MIB)
harness=HERE/'native_check.rs'
harness_ref=checked_file(harness,MIB)
record['vendor_pattern_line']=source_line
record['probe']=probe_ref
record['harness']=harness_ref
try:
    raw=w/('decoder_'+mode+'.llbc')
    cmd=[tools['analysis']['charon']['path'],'rustc','--preset','aeneas','--sysroot','default',
         '--error-on-warnings','--mir','promoted','--start-from','crate::split_first_indexed',
         '--dest-file',str(raw),'--','--edition=2024','--crate-type=lib',str(probe)]
    code=run('extract-'+mode,cmd)
    if raw.exists():
        ref=checked_file(raw,8*MIB)
        packet.append(raw)
        record['ir']=ref
    if code==0:
        model=json.loads(read(raw))
        assert not model['has_errors']
        t=model['translated']
        assert t['options']['exclude']==t['options']['opaque']==[]
        bodies=[row['item_meta']['name'] for row in t['fun_decls']
            if row and isinstance(row['body'],dict) and 'Structured' in row['body']]
        record['bodies']=bodies
        names={'::'.join(x['Ident'][0] for x in name if 'Ident' in x) for name in bodies}
        assert 'split_indexed::split_first_indexed' in names
        aeneas=tools['analysis']['aeneas']
        record['binary']=checked_tool(aeneas)
        new=[aeneas['path'],'-backend','lean','-warnings-as-errors','-emit-json',
             '-strict-joins','-split-files','-gen-lib-entry','-dest',str(target),str(raw)]
        run('strict-'+mode,new)
        record['generated']=[]
        for path in sorted(target.iterdir()):
            if path.name in {'parameters.bin','compression_prover_key.bin'}:
                raise ValueError('Protected name in fresh local outputs')
            record['generated'].append(checked_file(path,8*MIB))
            packet.append(path)
        assert checked_file(raw,8*MIB)==ref
    native=tools['native']['rustc']
    record['native_compiler']=checked_tool(native)
    link=checked_tool(tools['native']['cc'])
    record['native_linker']=link
    native_env=env.copy()
    env['RUSTC']=native['path']
    for label in ('original','wrong-tail'):
        local=w/label
        local.mkdir(mode=0o700)
        local_source=local/'split_indexed.rs'
        body=read(probe)
        if label=='wrong-tail':
            old=b'&bytes[1..len]'
            assert body.count(old)==1
            body=body.replace(old,b'&bytes[..len - 1]')
        local_source.write_bytes(body)
        (local/'native_check.rs').write_bytes(read(harness))
        packet.extend([local_source,local/'native_check.rs'])
        exe=local/'native-check'
        compile_cmd=[native['path'],'--edition=2024','-Copt-level=2','-Coverflow-checks=yes',
                     '-Cstrip=symbols','-Ccodegen-units=1','-Clinker='+tools['native']['cc']['path'],
                     str(local/'native_check.rs'),'-o',str(exe)]
        assert run('build-'+label,compile_cmd)==0
        record[label]=dict(source=checked_file(local_source,MIB),binary=checked_file(exe,MIB))
        packet.append(exe)
        result=run('test-'+label,[str(exe)])
        if label=='original':
            assert result==0 and 'matched 33153 same-buffer slices' in (w/'test-original.stdout').read_text()
        else:
            assert result==101 and 'tail reference mismatch' in (w/'test-wrong-tail.stderr').read_text()
    assert record['original']['binary']['sha256']!=record['wrong-tail']['binary']['sha256']
    env.clear()
    env.update(native_env)
    assert checked_file(harness,MIB)==harness_ref
    assert checked_file(Path(doc['path']),MIB)==doc
    assert checked_file(slice_source,2*MIB)==slice_ref and checked_file(probe,MIB)==probe_ref
    assert all(checked_file(Path(path),8*MIB)==ref
               for path,ref in prior_result['dependency_artifacts'].items())

finally:
    assert [checked_file(path,MIB) for path in vendor]==vendor_refs
    assert checked_file(Path(subject['path']),MIB)==subject
    record['source_unchanged']=True
    record['local_peak_bytes']=peak
    result=w/'result.json'
    result.write_text(json.dumps(record,indent=2)+'\n')
    sync_retained([*packet,result],{target,w,w.parent,*(path.parent for path in packet)})
