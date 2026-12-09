"""Compare the two compiled commit paths without rebuilding Store or touching disk."""
import hashlib
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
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

MIB = 1024**2
assert not guarded(P/'active-tree.json').exists()
allocation = select_allocation(F, sys.argv[1] if len(sys.argv)>1 else 'phase111')
p, ph = select_profile(F, 'core-work10g75-root6g-data3792-active')
gate = GateRunner37(profile_path=p, expected_sha=ph, allocation_path=allocation)
os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
for kind, bound in [(resource.RLIMIT_AS, 8*1024**3), (resource.RLIMIT_CPU, 150),
                    (resource.RLIMIT_FSIZE, 16*MIB), (resource.RLIMIT_CORE, 0)]:
    resource.setrlimit(kind,(bound,bound))

loc = Path(__file__).absolute().parent
uid = os.getuid()
old_ram = ('129-typed','129-typed-checked','129-typed-resumed','129-endpoint-checked',
           '130-replay','131-commit','132-content','132-content-retry','133-recovery',
           '134-journal-fault','136-codec-red','136-codec-green','137-recovery','138-recovery')
roots = [Path('/dev/shm')/f'behavior-core{t}-{uid}' for t in old_ram]
roots += [Path('/dev/shm')/t for t in ('core038-transition138-first','core038-transition138-source',
          'core038-transition138-check','core038-transition139-handoff','core038-transition139-handoff-retry',
          'core038-transition139-integration','core038-transition139-tests',
          'core038-transition139-tests-retry','core038-transition139-tests-scoped')]
roots += [loc, Path('/dev/shm/core038-transition140-inputs'), Path('/dev/shm/core038-transition140-comparison')]
usage, free = observe(gate)
scope = {path.name:path for path in roots if guarded(path).exists()}
charged = {**usage, 'temporary':usage['temporary']+sum(footprints(scope).values())}
reserve = 4*1024**3
planned = 20*MIB
limits = {**gate.limits,'root_admission_bytes':reserve,'root_stop_bytes':reserve}
admit(limits, charged, free, temporary_growth=planned, evidence_growth=4096, data_growth=4096)
work = guarded(Path('/dev/shm/core038-transition140-comparison-retry'))
work.mkdir(mode=0o700)
inputs = work/'inputs'
temp = work/'scratch'
inputs.mkdir()
temp.mkdir()
receipts = [Path('/dev/shm/core038-transition139-handoff-retry/result.json'),
            Path('/dev/shm/core038-transition139-integration/result.json')]
typecheck, integration = [json.loads(read(path)) for path in receipts]
assert typecheck['status']==integration['status']=='passed'
assert all(x['group_empty'] and x['stop_reason'] is None and x['exit_code']==0
           for report in (typecheck,integration) for x in report['commands'].values())
assert all(integration['sources'][path]['sha256']==row['sha256']
           for path,row in typecheck['sources'].items())
archives = {n:typecheck['bindings'][n] for n in ('behavior_core','behavior_verify','serde_json')}
archives['behavior_store'] = integration['compiled_library']
assert all(checked_file(Path(row['path']),32*MIB)==row for row in archives.values())
copies = {n:checked_file(path,MIB) for n,path in [('controller',Path(__file__)),('probe',loc/'compare.rs')]}
source = inputs/'compare.rs'
source.write_bytes(read(loc/'compare.rs'))
assert checked_file(source,MIB)['sha256']==copies['probe']['sha256']
case = P/'tmp/endpoint128-profile-filtered'
frozen = {r['name']:r for r in json.loads(read(case/'result.json'))['non_timing_products']}
fixtures = {}
for name, rel in [('creation.json','journal/journal-00000000000000000000.json'),
                  ('operation.json','journal/operation-operation-0000.json')]:
    path = guarded(case/'products'/rel)
    ref = checked_file(path,MIB)
    assert all(ref[k]==frozen[rel][k] for k in ('sha256','bytes'))
    place = inputs/name
    place.write_bytes(read(path))
    fixtures[name] = dict(original=ref, staged=checked_file(place,MIB))
compiler = checked_tool(json.loads(read(F/'inputs/tools.json'))['native']['rustc'])
linker = checked_tool(json.loads(read(F/'inputs/tools.json'))['native']['cc'])
deps = P/'target/release/deps'
type_root, integration_root = (path.parent for path in receipts)
sandbox = [typecheck['bwrap']['path'],'--unshare-all','--die-with-parent','--new-session','--clearenv',
           '--dev','/dev','--proc','/proc','--ro-bind','/nix/store','/nix/store']
for path in (deps,type_root,integration_root):
    sandbox.extend(('--ro-bind',str(path),str(path)))
sandbox.extend(('--bind',str(work),str(work),'--chdir',str(work),'--setenv','TMPDIR',str(temp)))
status = 'incomplete'
records = {}
phase = dict(format='core038.transition-handoff-comparison140.v1',
             scope='Read-only host mounts. Component timings on memory-backed test storage.',
             profile_sha256=ph, allocation=checked_file(allocation,MIB), source=copies,
             previous=[checked_file(path,MIB) for path in receipts], deps=archives, fixtures=fixtures,
             bounds=dict(root=reserve, additional_tmpfs=planned, free=free, charged=charged),
             commands={}, whole_product_complete=False)
with (work/'prospective.json').open('x') as out:
    json.dump(phase,out,indent=2)
    out.flush()
    os.fsync(out.fileno())
print('comparison admitted',free,flush=True)
peak = 0

def watch():
    global peak
    allocation_check(allocation)
    peak=max(peak,footprints({'work':work})['work'])
    if peak>planned-2*MIB:
        raise ValueError(f'TmpfsStopMargin {peak}')
    for path, limit in ((P,reserve),(R,gate.limits['data_stop_bytes']),(work,64*MIB)):
        x=os.statvfs(path)
        if x.f_bavail*x.f_frsize<limit:
            raise ValueError('PhysicalFreeFloor')
    line=next(x for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:'))
    if int(line.split()[1])*1024<limits['host_available_stop_bytes']:
        raise ValueError('HostMemoryFloor')

def execute(label,args):
    stdout,stderr=work/(label+'.stdout'),work/(label+'.stderr')
    start=time.monotonic()
    stop=None
    cmd=[*sandbox,'--',*args]
    with stdout.open('xb') as out,stderr.open('xb') as err:
        proc=subprocess.Popen(cmd,stdout=out,stderr=err,stdin=subprocess.DEVNULL,start_new_session=True)
        while proc.poll() is None:
            try:
                watch()
                if time.monotonic()-start>85:
                    raise ValueError('ChildDeadline')
            except BaseException as ex:
                stop=f'{type(ex).__name__}:{ex}'
                try:
                    os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError:
                    pass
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
    phase['commands'][label]=dict(argv=cmd,exit_code=code,group_empty=closed,stop_reason=stop,
                                  stdout=checked_file(stdout,MIB),stderr=checked_file(stderr,MIB))
    print(label,code,stop,peak,flush=True)
    if stop or code:
        print(read(stderr)[-4700:].decode(errors='replace'),flush=True)
    assert code==0 and closed and not stop
    watch()
    return stdout

try:
    target=work/'compare'
    args=[compiler['path'],str(source),'--edition=2024','-Copt-level=1','-Cstrip=symbols',
          '-Coverflow-checks=yes',f'-Clinker={linker["path"]}',f'-Ldependency={deps}',
          f'-Ldependency={type_root}',f'-Ldependency={integration_root}','-o',str(target)]
    for name,row in archives.items():
        args+=['--extern',f'{name}={row["path"]}']
    execute('compile',args)
    phase['binary']=checked_file(target,16*MIB)
    for mode in ('memory','journal','reopen'):
        records[mode]=json.loads(read(execute(mode,[str(target),mode])))
    assert records['journal']['history']==records['reopen']['history']
    assert records['reopen']['exact_records']==4
    for name, count, warm in [('memory',24,8),('journal',4,0)]:
        row=records[name]
        assert row['samples']==count and row['warmup']==warm and len(row['measurements'])==count+warm
        assert all(not x['raw_same_owner'] and x['hashed_same_owner'] for x in row['measurements'])
    phase['journal_files']={}
    for i in range(5):
        name=f'journal-{i:020}.json'
        a=checked_file(work/'raw'/name,MIB)
        b=checked_file(work/'hashed'/name,MIB)
        assert all(a[k]==b[k] for k in ('bytes','sha256'))
        phase['journal_files'][name]=a
    status='passed'
finally:
    assert all(checked_file(Path(v['path']),32*MIB)==v for v in archives.values())
    assert all(checked_file(Path(v['path']),MIB)==v for v in copies.values())
    assert all(checked_file(Path(v['path']),MIB)==v for x in fixtures.values() for v in x.values())
    phase.update(status=status,records=records,peak_tmpfs_bytes=peak)
    path=work/'result.json'
    with path.open('x') as out:
        json.dump(phase,out,indent=2)
        out.flush()
        os.fsync(out.fileno())
    print(status,path,flush=True)
