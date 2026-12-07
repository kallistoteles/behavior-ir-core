"""Compare borrowed recovery checking with exact text replay and durable endpoint."""

import hashlib
import json
import os
from pathlib import Path
import re
import resource
import shlex
import signal
import subprocess
import sys
import time

HERE=Path(__file__).absolute().parent
R=Path('/data/repos/behavior-ir-core-033')
F=R/'specs/038-core-production-readiness'
E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check,GateRunner37
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit,footprints
from admission_native081 import checked_file,checked_tool
from retention_io068 import sync_retained
from source_manifest import verify
from phase_profile_logic import require_closed
from recovery133 import ancestor, patch as patch_recovery, PRIMARY, ANCESTORS

MIB=1024**2
assert not guarded(P/'active-tree.json').exists()
allocation=select_allocation(F,'phase83')
allocation_check(allocation)
profile,profile_sha=select_profile(F,'core-work10g75-root6g-data3792-active')
gate=GateRunner37(profile_path=profile,expected_sha=profile_sha,allocation_path=allocation)
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
resource.setrlimit(resource.RLIMIT_AS,(8*1024**3,)*2)
resource.setrlimit(resource.RLIMIT_CPU,(300,300))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
usage,free=observe(gate)
disk_growth=8*MIB
ram_growth=84*MIB
older=[]
for kind in ('129-typed','129-typed-checked','129-typed-resumed','129-endpoint-checked',
             '130-replay','131-commit','132-content','132-content-retry'):
    prior=guarded(Path('/dev/shm')/f'behavior-core{kind}-{os.getuid()}')
    if prior.exists():
        older.append(prior)
prior_ram=sum(footprints({f'prior{i}':d for i,d in enumerate(older)}).values())
evidence_growth=256*1024
projection=dict(temporary_growth=disk_growth,evidence_growth=evidence_growth,data_growth=evidence_growth)
admit(gate.limits,usage,free,**projection)
assert usage['temporary']+prior_ram+disk_growth+ram_growth<=gate.limits['temporary_bytes']
assert sum(usage.values())+prior_ram+disk_growth+ram_growth+evidence_growth<=gate.limits['combined_bytes']


def free_bytes(path):
    fs=os.statvfs(path)
    return fs.f_bavail*fs.f_frsize


def memory():
    available=next(line for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemAvailable:'))
    return int(available.split()[1])*1024


assert free_bytes('/dev/shm')>ram_growth+64*MIB
assert memory()>gate.limits['host_available_stop_bytes']+ram_growth
w=guarded(Path('/dev/shm')/f'behavior-core133-recovery-{os.getuid()}')
w.mkdir(mode=0o700)
assert w.stat().st_dev!=P.stat().st_dev
disk=guarded(P/'tmp/recovery133')
disk.mkdir(mode=0o700)
products=disk/'products'
out=guarded(E/'recovery133')
out.mkdir(mode=0o700)
env={**os.environ,'TMPDIR':str(w),'PYTHONDONTWRITEBYTECODE':'1'}
record=dict(format='core038.borrowed-recovery133.v1',profile_sha256=profile_sha,
            prospective=dict(usage=usage,free=free,disk_outputs=disk_growth,
                             owned_tmpfs_growth=ram_growth,prior_owned_tmpfs=prior_ram,evidence_growth=evidence_growth),
            controller=checked_file(Path(__file__),MIB),commands={},whole_product_complete=False)
record['patch_source']=checked_file(HERE/'recovery133.py',MIB)
base130=E/'replay130-endpoint/result.json'
base132=E/'candidate132-content-retry/result.json'
and_custody=P/'tmp/custody-closed-130-132/result.json'
old130=json.loads(read(base130))
old132=json.loads(read(base132))
record['ancestors']=[checked_file(base130,MIB),checked_file(base132,MIB)]
record['retirement']=checked_file(and_custody,MIB)
assert all(receipt['source_unchanged'] and receipt['exact_unchanged_products']==22 for receipt in (old130,old132))
assert all(item['exit_code']==0 and item['group_empty'] and item['stop_reason'] is None
           for receipt in (old130,old132) for item in receipt['commands'].values())
reference=old132['built_artifacts']['candidate_endpoint079']
reference_binary=guarded(Path(reference['path']))
assert checked_file(reference_binary,32*MIB)==reference
record['reference_binary']=reference
native=json.loads(read(E/'current-native-quality-022.json'))
manifest=native['files_manifest']
files=verify(R,E,manifest)
assert len(files)==1631
record['native_source_manifest']=manifest
by_path={row['path']:row for row in files}
subject_root=P/'endpoint-projects/candidate079'
subject_path=subject_root/'subject.json'
built=json.loads(read(subject_root/'build-result.json'))
assert hashlib.sha256(read(subject_path)).hexdigest()==built['subject_sha256']
subject=json.loads(read(subject_path))
assert subject['native_source_manifest']==manifest
closure=[E/'candidate079-endpoint-build001/receipt.json',
         E/'candidate079-endpoint-build001-source-after.json']
require_closed(*(json.loads(read(path)) for path in closure),{0})
baseline=P/'target/release/candidate-endpoint079'
record['normal_endpoint']=checked_file(baseline,32*MIB)
assert record['normal_endpoint']['sha256']==built['binary_sha256']
model_rows=subject['unchanged_external_model_sources']
assert len(model_rows)==120
for row in model_rows:
    p=guarded(R/row['path'])
    assert all(checked_file(p,4*MIB)[key]==row[key] for key in ('sha256','bytes'))
model_root=R/'experiments/reuse-study035/private/cargo/git/checkouts/behavior-ir-b14b1014413630d7/8c0849f/crates/behavior-models'
assert str(model_root.relative_to(R)/'src/lib.rs') in {row['path'] for row in model_rows}
record['model_inputs']=model_rows
record['normal_subject']=checked_file(subject_path,MIB)
record['normal_build_receipts']=[checked_file(path,MIB) for path in closure]

overlay=w/'sources'
staged={}
core_prefix='crates/behavior-core/'
store_prefix='crates/behavior-store/'
verify_prefix='crates/behavior-verify/'
engine_prefix='crates/behavior-engine/'
touched=ANCESTORS|PRIMARY
coverage={key for key in by_path if key.startswith(tuple(p+'src/' for p in (core_prefix,store_prefix,verify_prefix,engine_prefix)))}
assert set(touched)<=coverage


def add_embedded(checked_sources):
    for rel in sorted(checked_sources):
        if not rel.endswith('.rs'):
            continue
        data=read(R/rel).decode()
        for inc in re.findall(r'include_(?:str|bytes)!\(\s*"([^"]+)"',data):
            dep=os.path.normpath(str(Path(rel).parent/inc))
            assert dep in by_path,(dep,rel)
            coverage.add(dep)
        for inc in re.findall(r'include_(?:str|bytes)!\(\s*concat!\(\s*env!\("CARGO_MANIFEST_DIR"\)\s*,\s*"([^"]+)"',data):
            prefix=next(prefix for prefix in (store_prefix,verify_prefix,engine_prefix) if rel.startswith(prefix))
            dep=os.path.normpath(prefix+inc.lstrip('/'))
            assert dep in by_path,(dep,rel)
            coverage.add(dep)


add_embedded({rel for rel in coverage if rel.startswith(store_prefix)})
for rel in sorted(coverage):
    src=R/rel
    data=read(src)
    assert hashlib.sha256(data).hexdigest()==by_path[rel]['sha256']
    path=guarded(overlay/rel)
    path.parent.mkdir(parents=True,exist_ok=True)
    if rel in ANCESTORS:
        data=ancestor(rel,data)
        previous=old130 if rel.startswith(core_prefix) else old132
        assert hashlib.sha256(data).hexdigest()==previous['staged'][rel]['sha256']
    if rel in PRIMARY:
        data=patch_recovery(rel,data)
    path.write_bytes(data)
    staged[rel]=checked_file(path,4*MIB)
for row in subject['sources']:
    if row['path'].startswith('src/'):
        body=read(subject_root/row['path'])
        assert hashlib.sha256(body).hexdigest()==row['sha256']
        path=guarded(overlay/'endpoint'/row['path'])
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(body)
        staged['endpoint/'+row['path']]=checked_file(path,4*MIB)
record['staged']=staged
record['changed_source']=sorted(PRIMARY)
record['unchanged_ancestor_path_set']=sorted(ANCESTORS-PRIMARY)
tools=json.loads(read(F/'inputs/tools.json'))['native']
compiler=tools['rustc']['path']
record['rustc']=checked_tool(tools['rustc'])
record['cc']=checked_tool(tools['cc'])
logs={
    'behavior_core':P/'endpoint-projects/record075/build001.stderr.txt',
    'behavior_verify':P/'candidate-probe079002/build-candidate-final.stderr.txt',
    **{tag:subject_root/'build001.stderr.txt' for tag in
       ('behavior_store','behavior_engine','behavior_models','candidate_endpoint079')},
}
record['recipe_logs']={tag:checked_file(path,8*MIB) for tag,path in logs.items()}
release=P/'target/release/deps'
deps_pinned={}
ram_peak=0
disk_peak=0
artifacts={}


def observe_growth():
    global ram_peak,disk_peak
    allocation_check(allocation)
    observed=footprints({'ram':w,'disk':disk})
    ram_peak=max(ram_peak,observed['ram'])
    disk_peak=max(disk_peak,observed['disk'])
    assert ram_peak<ram_growth and disk_peak<disk_growth
    assert free_bytes(P)>=gate.limits['root_stop_bytes']
    assert free_bytes(R)>=gate.limits['data_stop_bytes']
    assert free_bytes('/dev/shm')>=64*MIB
    assert memory()>=gate.limits['host_available_stop_bytes']


def limits():
    resource.setrlimit(resource.RLIMIT_FSIZE,(32*MIB,)*2)
    resource.setrlimit(resource.RLIMIT_CPU,(180,180))


def run(label,argv,extra_env=None):
    print(label,'start',flush=True)
    public_out=w/(label+'.stdout')
    public_err=w/(label+'.stderr')
    start=time.monotonic()
    stop=None
    with public_out.open('xb') as stdout, public_err.open('xb') as stderr:
        proc=subprocess.Popen(argv,cwd=w,env={**env,**(extra_env or {})},stdin=subprocess.DEVNULL,
                              stdout=stdout,stderr=stderr,start_new_session=True,preexec_fn=limits)
        while proc.poll() is None:
            try:
                observe_growth()
                if time.monotonic()-start>240:
                    raise ValueError('ChildDeadline')
            except BaseException as exc:
                stop=f'{type(exc).__name__}:{exc}'
                os.killpg(proc.pid,signal.SIGKILL)
                break
            time.sleep(.15)
        code=proc.wait(timeout=5)
    try:
        os.killpg(proc.pid,0)
    except ProcessLookupError:
        closed=True
    else:
        os.killpg(proc.pid,signal.SIGKILL)
        closed=False
    record['commands'][label]=dict(argv=argv,exit_code=code,stop_reason=stop,group_empty=closed,
        elapsed_seconds=time.monotonic()-start,
        stdout=checked_file(public_out,MIB),stderr=checked_file(public_err,MIB))
    print(label,code,'RAM peak',ram_peak,'disk peak',disk_peak,'stop',stop,flush=True)
    if code or stop:
        print(read(public_err)[-3500:].decode(errors='replace'),flush=True)
    assert closed and stop is None and code==0
    observe_growth()


def recipe(tag,src,output,replace,original_manifest_dir):
    needle=compiler+' --crate-name '+tag+' '
    line=next(line for line in read(logs[tag]).decode().splitlines() if needle in line)
    command=shlex.split(line[line.index(needle):].removesuffix('`'))
    assert command[0]==compiler
    args=[compiler]
    index=1
    source_hits=0
    seen=set()
    while index<len(command):
        current=command[index]
        index+=1
        if current=='--out-dir':
            index+=1
            continue
        if current=='-C' and command[index].startswith(('extra-filename=','metadata=')):
            index+=1
            continue
        if current.startswith('--emit='):
            args.append('--emit=link')
            continue
        if current=='--extern':
            name,path=command[index].split('=',1)
            index+=1
            seen.add(name)
            old=Path(path)
            assert old.parent==release
            deps_pinned[path]=checked_file(old,32*MIB)
            args.extend(('--extern',f'{name}={replace.get(name,old)}'))
            continue
        if current in {'src/lib.rs','src/main.rs'} or current.endswith(('/src/lib.rs','/src/main.rs')):
            current=str(src)
            source_hits+=1
        args.append(current)
    assert source_hits==1 and set(replace)<=seen
    args.extend(('-Cmetadata=recovery133_'+tag,'-Ldependency='+str(w),
                 '-Clinker='+tools['cc']['path'],'-o',str(output)))
    env_version=next(iter(re.findall(r'CARGO_PKG_VERSION=([.0-9]+)',line)),None)
    context={'CARGO_MANIFEST_DIR':str(original_manifest_dir)}
    if env_version:
        context['CARGO_PKG_VERSION']=env_version
    if tag=='behavior_models':
        release_env=dict(re.findall(r'(BEHAVIOR_CORE_RELEASE_(?:VERSION|COMMIT))=([0-9a-f.]+)',line))
        assert set(release_env)=={'BEHAVIOR_CORE_RELEASE_VERSION','BEHAVIOR_CORE_RELEASE_COMMIT'}
        assert re.fullmatch(r'[0-9a-f]{40}',release_env['BEHAVIOR_CORE_RELEASE_COMMIT'])
        assert re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',release_env['BEHAVIOR_CORE_RELEASE_VERSION'])
        context.update(release_env)
        record['exact_model_build_stamp']=release_env
    return args,context


def compile_one(tag,source,replacements=None,cargo_root=None):
    outpath=w/(f'lib{tag}.rlib' if tag!='candidate_endpoint079' else 'endpoint')
    args,context=recipe(tag,source,outpath,replacements or {},cargo_root or source.parent.parent)
    run('build-'+tag,args,context)
    artifacts[tag]=checked_file(outpath,32*MIB)
    return outpath


try:
    k=compile_one('behavior_core',overlay/core_prefix/'src/lib.rs')
    leaf_src=w/'proof_probe.rs'
    leaf_src.write_bytes(read(HERE/'probe133.rs'))
    record['probe_source']=checked_file(HERE/'probe133.rs',MIB)
    assert record['probe_source']['sha256']==checked_file(leaf_src,MIB)['sha256']
    leaf_probe=w/'replay-probe'
    deps=[('behavior_core',k),
          ('serde_json',release/'libserde_json-30d4ecabb5419899.rlib')]
    args=[compiler,'--edition=2024','-Copt-level=3','-Coverflow-checks=yes',
          '-Cdebug-assertions=no','-Cstrip=symbols','-Ldependency='+str(w),
          '-Ldependency='+str(release),'-Clinker='+tools['cc']['path']]
    for name,path in deps:
        deps_pinned[str(path)]=checked_file(path,32*MIB)
        args.extend(('--extern',f'{name}={path}'))
    run('build-probe',[*args,str(leaf_src),'-o',str(leaf_probe)])
    artifacts['replay_probe']=checked_file(leaf_probe,32*MIB)
    fixture_root=P/'tmp/endpoint128-profile-filtered/products/journal'
    fixture_paths=[fixture_root/f'operation-operation-{i:04d}.json' for i in range(2)]
    record['probe_fixtures']=[checked_file(path,MIB) for path in fixture_paths]
    run('probe',[str(leaf_probe),*(str(path) for path in fixture_paths)])
    record['probe_results']=[json.loads(line) for line in read(w/'probe.stdout').splitlines()]
    assert len(record['probe_results'])==2 and all(r['matched'] for r in record['probe_results'])
    print(json.dumps(record['probe_results']),flush=True)
    v=compile_one('behavior_verify',overlay/verify_prefix/'src/lib.rs',{'behavior_core':k})
    s=compile_one('behavior_store',overlay/store_prefix/'src/lib.rs',{'behavior_core':k,'behavior_verify':v})
    e=compile_one('behavior_engine',overlay/engine_prefix/'src/lib.rs',{'behavior_core':k,'behavior_store':s,'behavior_verify':v})
    m=compile_one('behavior_models',model_root/'src/lib.rs',{'behavior_engine':e},model_root)
    x=compile_one('candidate_endpoint079',overlay/'endpoint/src/main.rs',{'behavior_engine':e,'behavior_models':m})
    assert artifacts['candidate_endpoint079']['sha256']!=record['normal_endpoint']['sha256']
    original_products=disk/'original'
    run('reference-endpoint',[str(reference_binary),'run',str(original_products),'256','8','0','2'])
    reference_timing=json.loads(read(original_products/'result.json'))
    run('reference-restart',[str(reference_binary),'restart',str(original_products)])
    reference_restart=json.loads(read(original_products/'restart-result.json'))
    assert reference_timing['full_original_eight_observations'] and reference_timing['sample_count']==2
    assert reference_restart['no_append'] and reference_restart['exact_original_response']
    record['reference_timing']=reference_timing
    record['reference_restart']=reference_restart
    run('endpoint',[str(x),'run',str(products),'256','8','0','2'])
    native_result=json.loads(read(products/'result.json'))
    assert native_result['full_original_eight_observations'] and native_result['sample_count']==2
    run('restart',[str(x),'restart',str(products)])
    recovered=json.loads(read(products/'restart-result.json'))
    assert recovered['no_append'] and recovered['exact_original_response'] and recovered['history']==native_result['final_history']
    baseline_dir=P/'tmp/endpoint128-profile-filtered'
    exact_reference=json.loads(read(baseline_dir/'result.json'))['non_timing_products']
    assert len(exact_reference)==22
    names=[]
    for base in (products,products/'journal',products/'responses',products/'observations'):
        for entry in base.iterdir():
            assert entry.name not in {'parameters.bin','compression_prover_key.bin'}
            if entry in [products/'journal',products/'responses',products/'observations']:
                continue
            if entry.name not in {'result.json','restart-result.json'}:
                names.append(str(entry.relative_to(products)))
    assert sorted(names)==sorted(ref['name'] for ref in exact_reference)
    for reference in exact_reference:
        original=read(baseline_dir/'products'/reference['name'])
        assert hashlib.sha256(original).hexdigest()==reference['sha256']
        assert read(products/reference['name'])==original
        assert read(original_products/reference['name'])==original
    assert recovered['history']==reference_restart['history'] and recovered['response_sha256']==reference_restart['response_sha256']
    record['exact_unchanged_products']=len(exact_reference)
    record['native_result']=native_result
    record['restarted']=recovered
    print(json.dumps({key:native_result[key] for key in ('sample_count','p50_ns','p95_ns')}),flush=True)
finally:
    assert checked_file(reference_binary,32*MIB)==record['reference_binary']
    assert [checked_file(base130,MIB),checked_file(base132,MIB)]==record['ancestors']
    assert checked_file(and_custody,MIB)==record['retirement']
    assert checked_file(HERE/'recovery133.py',MIB)==record['patch_source']
    assert verify(R,E,manifest)==files
    assert all(checked_file(Path(ref['path']),4*MIB)==ref for ref in staged.values())
    assert all(checked_file(Path(path),32*MIB)==ref for path,ref in deps_pinned.items())
    assert all(checked_file(Path(ref['path']),32*MIB)==ref for ref in artifacts.values())
    for row in model_rows:
        p=guarded(R/row['path'])
        assert all(checked_file(p,4*MIB)[k]==row[k] for k in ('sha256','bytes'))
    assert checked_file(baseline,32*MIB)==record['normal_endpoint']
    assert checked_file(Path(__file__),MIB)==record['controller']
    record['dependency_inputs']=deps_pinned
    record['built_artifacts']=artifacts
    record['source_unchanged']=True
    record['tmpfs_peak_bytes']=ram_peak
    record['temporary_disk_peak_bytes']=disk_peak
    result=out/'result.json'
    result.write_text(json.dumps(record,indent=2)+'\n')
    files_to_keep=[result]
    for label,command in record['commands'].items():
        for stream in ('stdout','stderr'):
            path=Path(command[stream]['path'])
            if path.stat().st_size:
                target=out/f'{label}.{stream}.txt'
                target.write_bytes(read(path))
                files_to_keep.append(target)
    assert sum(path.stat().st_size for path in files_to_keep)<evidence_growth
    sync_retained(files_to_keep,{out,E})
