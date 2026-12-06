"""Acquire promoted MIR by making the exact pinned library the primary crate."""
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
growth = dict(cache_growth=MIB, temporary_growth=20*MIB, evidence_growth=128*1024,
              data_growth=128*1024)
admit(g.limits, usage, free, **growth)

w = guarded(P / 'tmp/decimal-decoder120-primary')
w.mkdir(mode=0o700)
(w / 'src').mkdir()
(w / 'src/lib.rs').write_bytes(read(HERE / 'decode.rs'))
prior = P / 'tmp/native-decimal115-rebuild002'
prior_cargo = prior / 'candidate'
prior_record = json.loads(read(prior / 'result.json'))
prior_lock = read(prior_cargo / 'Cargo.lock')
assert __import__('hashlib').sha256(prior_lock).hexdigest() == prior_record['cargo_lock_sha256']
(w / 'Cargo.lock').write_bytes(prior_lock)
(w / 'Cargo.toml').write_text('''[package]
name = "decimal-validation-module"
version = "0.0.0"
edition = "2024"

[dependencies]
rust_decimal = "=1.43.0"

[profile.release]
debug = 0
incremental = false
overflow-checks = true
debug-assertions = true
''')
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

record = dict(format='core038.decimal-decoder120-acquisition.v1',profile_sha256=profile_sha,
              prospective=dict(usage=usage,free=free,growth=growth), subject=subject,
              vendor_sources=vendor_refs, tools=qualified, commands={}, whole_product_complete=False)
packet = [w/'Cargo.toml',w/'src/lib.rs']
runtime_cap = 18 * MIB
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

prior_pkgs={(row['name'],row['version'],row.get('source'),row.get('checksum'))
            for row in tomllib.loads(prior_lock.decode())['package'] if row.get('source')}
try:
    cargo = tools['analysis']['cargo']['path']
    charon = tools['analysis']['charon']['path']
    producer=P/'tmp/decimal-decoder120-check'
    prior_result=json.loads(read(producer/'result.json'))
    assert prior_result['source_unchanged'] and prior_result['vendor_sources']==vendor_refs
    metadata=prior_result['commands']['metadata']
    assert metadata['exit_code']==0 and metadata['group_empty'] and metadata['stop_reason'] is None
    producer_stdout=producer/'metadata.stdout'
    assert checked_file(producer_stdout,MIB)==metadata['stdout']
    (w/'Cargo.lock').write_bytes(read(producer/'Cargo.lock'))
    lock=checked_file(w/'Cargo.lock',MIB)
    packet.append(w/'Cargo.lock')
    selected=tomllib.loads((w/'Cargo.lock').read_text())['package']
    chosen={(row['name'],row['version'],row.get('source'),row.get('checksum'))
            for row in selected if row.get('source')}
    assert chosen <= prior_pkgs and any(row[:2]==('rust_decimal','1.43.0') for row in chosen)
    record['locked_packages']=sorted(chosen)
    assert record['locked_packages']==[tuple(row) for row in prior_result['locked_packages']]
    data=[json.loads(line) for line in producer_stdout.read_text().splitlines()]
    owners=[row for row in data if row.get('reason')=='compiler-artifact'
            and row['target']['name']=='rust_decimal'
            and row['target']['kind']==['lib']]
    assert len(owners)==1 and Path(owners[0]['manifest_path'])==root/'Cargo.toml'
    meta=[Path(path) for path in owners[0]['filenames'] if path.endswith('.rmeta')]
    assert len(meta)==1 and meta[0].is_relative_to(producer/'target/release')
    artifacts={}
    for row in data:
        if row.get('reason')!='compiler-artifact':
            continue
        for path in row['filenames']:
            if path.endswith(('.rmeta','.rlib','.so')) and not row['target']['src_path'].startswith(str(producer)):
                path=Path(path)
                assert path.is_relative_to(producer/'target/release')
                artifacts[str(path)]=checked_file(path,8*MIB)
    search_dirs=sorted({str(Path(path).parent) for path in artifacts})
    assert str(meta[0]) in artifacts
    record['cargo_decimal_features']=owners[0]['features']
    record['cargo_decimal_profile']=owners[0]['profile']
    record['artifact_producer_receipt']=checked_file(producer/'result.json',MIB)
    record['dependency_artifacts']=artifacts
    owners_id=owners[0]['package_id']
    script=[row for row in data if row.get('reason')=='build-script-executed'
            and row['package_id']==owners_id]
    assert len(script)==1 and not script[0]['cfgs'] and not script[0]['env']
    out_dir=Path(script[0]['out_dir'])
    assert out_dir.is_relative_to(producer/'target/release') and out_dir.is_dir()
    env['OUT_DIR']=str(out_dir)
    doc=checked_file(out_dir/'README-lib.md',MIB)
    record['build_script_doc']=doc
    imports={}
    for name in ('arrayvec','num_traits','serde'):
        selected=[Path(path) for row in data
                  if row.get('reason')=='compiler-artifact' and row['target']['name']==name
                  and row['target']['kind']==['lib'] for path in row['filenames'] if path.endswith('.rmeta')]
        assert len(selected)==1 and str(selected[0]) in artifacts
        imports[name]=selected[0]
    assert owners[0]['target']['src_path']==str(root/'src/lib.rs')
    profile=owners[0]['profile']
    assert profile['opt_level']=='3' and profile['debug_assertions'] and profile['overflow_checks']
    codegen=['--edition='+owners[0]['target']['edition'],'--crate-type=lib','--crate-name=rust_decimal',
             '-Copt-level=3','-Cdebug-assertions=yes','-Coverflow-checks=yes',
             '-Ctarget-cpu=x86-64','-Clinker-features=-lld']
    for feature in owners[0]['features']:
        codegen+=['--cfg',f'feature="{feature}"']
    for search in search_dirs:
        codegen+=['-L','dependency='+search]
    for name,path in imports.items():
        codegen+=['--extern',name+'='+str(path)]
    codegen.append(owners[0]['target']['src_path'])
    record['variants']={}
    for label,variant in [('promoted',[]),('monomorphic',['--monomorphize'])]:
        raw=w/(label+'.llbc')
        cmd=[charon,'rustc','--preset','aeneas','--sysroot','default','--error-on-warnings',
             '--mir','promoted','--include','core::str','--start-from','crate::str::parse_str_radix_10_exact',
             *variant,'--dest-file',str(raw),'--',*codegen]
        result=run(label,cmd)
        if not raw.exists():
            continue
        ref=checked_file(raw,8*MIB)
        packet.append(raw)
        row=dict(ir=ref,exit_code=result)
        record['variants'][label]=row
        if result==0:
            ir=json.loads(read(raw))
            t=ir['translated']
            assert ir['has_errors'] is False
            assert t['options']['exclude']==t['options']['opaque']==[]
            row['structured']=[f['item_meta']['name'] for f in t['fun_decls']
                if f and isinstance(f['body'],dict) and 'Structured' in f['body']]
    assert checked_file(w/'Cargo.lock',MIB)==lock
    assert all(checked_file(Path(path),8*MIB)==ref for path,ref in artifacts.items())
    assert checked_file(out_dir/'README-lib.md',MIB)==doc

finally:
    assert [checked_file(path,MIB) for path in vendor]==vendor_refs
    assert checked_file(Path(subject['path']),MIB)==subject
    record['source_unchanged']=True
    record['local_peak_bytes']=peak
    result=w/'result.json'
    result.write_text(json.dumps(record,indent=2)+'\n')
    sync_retained([*packet,result],[w/'src',w,w.parent])
