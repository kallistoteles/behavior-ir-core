"""Run the indexed read inside the pinned whole vendor decoder."""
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
growth = dict(cache_growth=0, temporary_growth=4608*1024, evidence_growth=128*1024,
              data_growth=128*1024)
admit(g.limits, usage, free, **growth)

w = guarded(P / 'tmp/decimal-decoder126-elaborated')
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

record = dict(format='core038.decimal-decoder126-indexed.v1',profile_sha256=profile_sha,
              prospective=dict(usage=usage,free=free,growth=growth), subject=subject,
              vendor_sources=vendor_refs, tools=qualified, commands={}, whole_product_complete=False)
packet = []
runtime_cap = 4352 * 1024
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

i = F/'inputs'
stage=w/'package'
stage.mkdir(mode=0o700)
previous=P/'tmp/decimal-decoder126-exact/result.json'
record['exact_receipt']=checked_file(previous,MIB)
parent=json.loads(read(previous))
assert parent['source_unchanged'] and parent['commands']['strict-indexed']['exit_code']==0
for name, old_ref in parent['stage_files'].items():
    rel=Path(name)
    assert not rel.is_absolute() and '..' not in rel.parts
    assert rel.name not in {'parameters.bin','compression_prover_key.bin'}
    old=Path(old_ref['path'])
    assert checked_file(old,MIB)==old_ref
    path=stage/rel
    path.parent.mkdir(parents=True,exist_ok=True)
    if name=='src/str.rs':
        body=read(old)
        signature=b'fn parse_str_radix_10_exact(str: &str) -> Result<Decimal, Error> {\n    let bytes = str.as_bytes();'
        new=b'fn parse_str_radix_10_exact(input: &str) -> Result<Decimal, Error> {\n    let bytes = input.as_bytes();'
        assert body.count(signature)==1 and new not in body
        amended=body.replace(signature,new)
        assert amended.replace(new,signature)==body
        path.write_bytes(amended)
    else:
        os.link(old,path)
    packet.append(path)
record['stage_files']={name:checked_file(stage/name,MIB) for name in parent['stage_files']}
record['edits']=dict(exact_entry_parameter_rename=['str','input'],checked_inverse=True)
check_live()
prior=json.loads(read(P/'tmp/decimal-decoder120-primary/result.json'))
assert prior['source_unchanged'] and prior['vendor_sources']==vendor_refs
prior_command=prior['commands']['promoted']
assert prior_command['exit_code']==0 and prior_command['group_empty'] and prior_command['stop_reason'] is None
doc = prior['build_script_doc']
assert checked_file(Path(doc['path']),MIB)==doc
assert all(checked_file(Path(path),8*MIB)==ref for path,ref in prior['dependency_artifacts'].items())
harness=HERE/'compare.rs'
record['harness']=checked_file(harness,MIB)
deps=P/'tmp/native-decimal115-rebuild002/target/release/deps'
pins = dict(arrayvec='098e39ba0ffe52c5',num_traits='e626e92023112e63',serde='978ee09aa7bb1236',rust_decimal='67d9bbe73ad89683')
stable_artifacts={key:deps/f'lib{key}-{pin}.rlib' for key,pin in pins.items()}
record['stable_artifacts']={key:checked_file(path,8*MIB) for key,path in stable_artifacts.items()}
assert record['stable_artifacts']['rust_decimal']['sha256']=='2640332ab618e76e1b0251aabbf2e56477fce83f30c7117a81206f09a51975df'
native=tools['native']['rustc']
record['native_compiler']=checked_tool(native)
record['native_linker']=checked_tool(tools['native']['cc'])
source = stage/'src/lib.rs'
analysis_env = env.copy()
env.clear()
env.update(os.environ)
env.update(TMPDIR=str(w),OUT_DIR=str(Path(doc['path']).parent))
common=[native['path'],'--edition=2021','-Copt-level=3','-Cdebug-assertions=yes','-Coverflow-checks=yes',
        '-L',f'dependency={deps}']
generated=w/'generated'
generated.mkdir()
try:
    lib=w/'librust_decimal_indexed.rlib'
    rust_args=common+['--crate-name=rust_decimal','--crate-type=rlib','-Cmetadata=decimal126_exact']
    for feature in ('default','serde','std'):
        rust_args.extend(['--cfg',f'feature="{feature}"'])
    for dep in ('arrayvec','num_traits','serde'):
        rust_args.extend(['--extern',f'{dep}={stable_artifacts[dep]}'])
    rust_args.extend([str(source),'-o',str(lib)])
    assert run('build-indexed',rust_args)==0
    record['native_library']=checked_file(lib,3*MIB)
    packet.append(lib)
    exe=w/'compare'
    assert run('build-compare',common+['-Cstrip=symbols','-Clinker='+tools['native']['cc']['path'],
                '--extern',f'original={stable_artifacts["rust_decimal"]}','--extern',f'indexed={lib}',
                str(harness),'-o',str(exe)])==0
    record['native_probe']=checked_file(exe,3*MIB)
    packet.append(exe)
    assert run('compare',[str(exe)])==0
    record['comparison']=read(w/'compare.stdout').decode().strip()
    print(record['comparison'],flush=True)
    env.clear()
    env.update(analysis_env,OUT_DIR=str(Path(doc['path']).parent),OCAMLRUNPARAM='o=20,v=0x420')
    raw=w/'indexed.llbc'
    cmd=prior_command['argv'].copy()
    cmd[cmd.index('--dest-file')+1]=str(raw)
    assert cmd[-1]==str(root/'src/lib.rs')
    cmd[-1]=str(source)
    if run('extract-indexed',cmd)==0:
        ref=checked_file(raw,3*MIB)
        packet.append(raw)
        record['ir']=ref
        model=json.loads(read(raw))
        assert not model['has_errors']
        t=model['translated']
        assert t['options']['exclude']==t['options']['opaque']==[]
        names={'::'.join(x['Ident'][0] for x in row['item_meta']['name'] if 'Ident' in x)
               for row in t['fun_decls'] if row and isinstance(row['body'],dict) and 'Structured' in row['body']}
        assert {'rust_decimal::str::split_first_indexed','rust_decimal::str::parse_str_radix_10_exact',
                'rust_decimal::str::handle_full_128_exact'} <= names
        assert 'rust_decimal::str::maybe_round' not in names
        record['structured_names']=sorted(names)
        previous=json.loads(read(P/'tmp/decimal-decoder125-concrete/result.json'))
        command=previous['commands']['strict-concrete']['argv'].copy()
        record['patched_aeneas']=checked_file(Path(command[command.index('--command')+1]),512*MIB)
        assert record['patched_aeneas']['sha256']=='e856a643058bcf75116746220ba56bd4024fc640f4cd33e04ef031aa253f7632'
        command[command.index('-dest')+1]=str(generated)
        command[-1]=str(raw)
        run('strict-indexed',command)
        assert checked_file(raw,3*MIB)==ref
        record['generated']=[]
        for path in sorted(generated.iterdir()):
            assert path.name not in {'parameters.bin','compression_prover_key.bin'}
            record['generated'].append(checked_file(path,3*MIB))
            packet.append(path)
    if record['commands']['strict-indexed']['exit_code']==0:
        binding={Path(ref['path']).name:ref for ref in record['generated']}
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
                data=read(Path(binding[path.name]['path']))
            path.write_bytes(data)
            path.chmod(0o400)
            packet.append(path)
            record['inputs'][name]=checked_file(path,MIB)
        for module in modules:
            if run('check-'+module.replace('/','-'),[str(bin_path),'-DwarningAsError=true','-j1',
                            '-s131072','-M4096','-R',str(project),'-o',str(compiled/(module+'.olean')),
                            str(project/(module+'.lean'))]):
                break
        assert all(checked_file(project/name,MIB)==ref for name,ref in record['inputs'].items())
        assert all(checked_file(Path(ref['path']),MIB)==ref for ref in binding.values())
        assert checked_file(Path(record['external_original']['path']),MIB)==record['external_original']
        record['artifacts']=[]
        for base in (compiled,compiled/'Indexed'):
            for path in sorted(base.iterdir()):
                assert path.name not in {'parameters.bin','compression_prover_key.bin'}
                if path==compiled/'Indexed':
                    continue
                record['artifacts'].append(checked_file(path,3*MIB))
                packet.append(path)
finally:
    assert [checked_file(path,MIB) for path in vendor]==vendor_refs
    assert checked_file(Path(subject['path']),MIB)==subject
    assert all(checked_file(stage/rel,MIB)==ref for rel,ref in record['stage_files'].items())
    assert all(checked_file(path,8*MIB)==record['stable_artifacts'][key] for key,path in stable_artifacts.items())
    assert checked_file(Path(doc['path']),MIB)==doc
    assert all(checked_file(Path(path),8*MIB)==ref for path,ref in prior['dependency_artifacts'].items())
    assert all(checked_file(Path(ref['path']),MIB)==ref for ref in parent['stage_files'].values())
    assert checked_file(harness,MIB)==record['harness']
    record['source_unchanged']=True
    record['local_peak_bytes']=peak
    result=w/'result.json'
    result.write_text(json.dumps(record,indent=2)+'\n')
    sync_retained([*packet,result],{generated,w,w.parent,*(path.parent for path in packet)})
