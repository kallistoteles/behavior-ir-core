"""Two-action exact comparison of the original and candidate binaries."""
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import time

R=Path('/data/repos/behavior-ir-core-033')
F=R/'specs/038-core-production-readiness'
E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import footprints,observe,admit
from admission_native081 import checked_file,checked_tool
from source_manifest import verify

MIB=1024**2
root=4*1024**3
planned=12*MIB
assert sys.argv[1:] in (['baseline'], ['candidate'])
mode = sys.argv[1]
assert not guarded(P/'active-tree.json').exists()
allocation=select_allocation(F, 'phase116')
p,d=select_profile(F,'core-work10g75-root6g-data3792-active')
g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=allocation)
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
for kind,bound in [(resource.RLIMIT_AS,8*1024**3),(resource.RLIMIT_CPU,420),
                   (resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,32*MIB)]:
    resource.setrlimit(kind,(bound,bound))
sys.path.insert(0,'/dev/shm/core038-replay144-inputs')
import retain
roots=retain.active_ram()
for name in ('core038-replay144','core038-replay144-retry','core038-replay144-probe',
             'core038-endpoint145-inputs','core038-endpoint145-build','core038-endpoint145-matrix',
             'core038-endpoint145-control','core038-endpoint145-publication','core038-endpoint146-inputs',
             'core038-endpoint146-build','core038-endpoint146-baseline',
             'core038-endpoint146-instrumented','core038-endpoint147-build',
             'core038-endpoint147-inputs','core038-endpoint147-baseline'):
    path=guarded(Path('/dev/shm')/name)
    if path.exists():
        roots[name]=path
usage,free=observe(g)
charged={**usage,'temporary':usage['temporary']+sum(footprints(roots).values())}
admit({**g.limits,'root_admission_bytes':root,'temporary_bytes':g.limits['temporary_bytes']+192*MIB},
      charged,free,temporary_growth=planned,evidence_growth=0,data_growth=0)
work=guarded(Path('/dev/shm/core038-endpoint147-'+mode))
work.mkdir(mode=0o700)
scratch=work/'scratch'
scratch.mkdir()

subject=Path('/dev/shm/core038-endpoint145-build' if mode=='baseline' else '/dev/shm/core038-endpoint147-build')
source_receipt=checked_file(subject/'result.json',MIB)
build=json.loads(read(subject/'result.json'))
assert build['status']=='passed'
assert all(x['group_empty'] and x['stop_reason'] is None and x['exit_code']==0
           for x in build['commands'].values())
assert all(checked_file(Path(x['path']),32*MIB)==x for x in build['artifacts'].values())
manifest=build['source_manifest']
native=verify(R,E,manifest)
assert len(native)==1631
binary=build['artifacts']['candidate_endpoint079']
products=guarded(P/('tmp/endpoint147-'+mode+'-products'))
products.mkdir(mode=0o700)
alias=str(products)
assert products.stat().st_dev==P.stat().st_dev and products.stat().st_dev!=R.stat().st_dev
host_mounts=[line.split(' - ',1) for line in Path('/proc/self/mountinfo').read_text().splitlines()]
host_mount=max((row for row in host_mounts if products.is_relative_to(Path(row[0].split()[4]))),
               key=lambda row:len(row[0].split()[4]))
assert host_mount[1].split()[0]=='ext4' and 'rw' in host_mount[0].split()[5].split(',')
bwrap='/nix/store/dk88liwfgr1c3zgv1ic54kd01x58if5q-bubblewrap-0.13.1/bin/bwrap'
sandbox=[bwrap,'--unshare-all','--die-with-parent','--new-session','--clearenv','--dev','/dev','--proc','/proc',
         '--ro-bind','/nix/store','/nix/store','--ro-bind',str(subject),str(subject),
         '--bind',str(products),alias,'--chdir',alias,'--setenv','TMPDIR',alias,'--setenv','TZ','UTC']
receipt=dict(format='core038.endpoint147-candidate-identity-ext4.v1',profile_sha256=d,source_manifest=manifest,
             mount=host_mount, canonical_root_floor=g.limits['root_admission_bytes'],
             criteria='256 objects, eight-step history, two actions, exact 22 files and fresh restart.',
             bounds=dict(root=root,temporary=planned,charged=charged,free=free),subject=source_receipt,
             controller=checked_file(Path(__file__),MIB),binary=binary,alias=alias,sandbox=sandbox,
             commands={}, whole_product_complete=False)
with (work/'prospective.json').open('x') as out:
    json.dump(receipt,out,indent=2)
    out.flush()
    os.fsync(out.fileno())
print('ext4 diagnostic admitted',charged['temporary'],flush=True)
peak=0
def watch():
    global peak
    allocation_check(allocation)
    peak=max(peak,sum(footprints({'work':work,'ext4-products':products}).values()))
    if peak>planned-2*MIB:
        raise ValueError(f'TmpfsStopMargin:{peak}')
    for path, floor in ((P,root),(R,g.limits['data_stop_bytes']),(work,64*MIB)):
        x=os.statvfs(path)
        if x.f_bavail*x.f_frsize<floor:
            raise ValueError('PhysicalFreeFloor')
    line=next(x for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:'))
    if int(line.split()[1])*1024<g.limits['host_available_stop_bytes']:
        raise ValueError('HostMemoryFloor')

def execute(label,args,env=None):
    cmd=sandbox.copy()
    for k,v in (env or {}).items():
        cmd.extend(('--setenv',k,v))
    cmd+=['--',*args]
    stdout,stderr=work/(label+'.stdout'),work/(label+'.stderr')
    start=time.monotonic()
    stop=None
    with stdout.open('xb') as out,stderr.open('xb') as err:
        proc=subprocess.Popen(cmd,stdout=out,stderr=err,stdin=subprocess.DEVNULL,start_new_session=True)
        while proc.poll() is None:
            try:
                watch()
                if time.monotonic()-start>200:
                    raise ValueError('ChildDeadline')
            except BaseException as ex:
                stop=f'{type(ex).__name__}:{ex}'
                try:
                    os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError:
                    pass
                break
            time.sleep(.2)
        code=proc.wait(timeout=5)
    try:
        os.killpg(proc.pid,0)
    except ProcessLookupError:
        closed=True
    else:
        os.killpg(proc.pid,signal.SIGKILL)
        closed=False
    receipt['commands'][label]=dict(argv=cmd,exit_code=code,group_empty=closed,stop_reason=stop,
                                    stdout=checked_file(stdout,MIB),stderr=checked_file(stderr,MIB))
    print(label,code,stop,peak,flush=True)
    if stop or code:
        print(read(stderr)[-4700:].decode(errors='replace'),flush=True)
    assert code==0 and closed and not stop
    watch()
    return stdout


status='incomplete'
results={}
try:
    python='/nix/store/15120b86w96z11g40jksih7vmr49pqzb-python3-3.13.15-env/bin/python3'
    execute('mounts',[python,'-B','-c',"""import os
from pathlib import Path
for p in ('/nix/store',os.environ['SUBJECT']):
    assert os.statvfs(p).f_flag & os.ST_RDONLY
p=Path.cwd()
lines=[line.split(' - ',1) for line in Path('/proc/self/mountinfo').read_text().splitlines()]
mount,= (r for r in lines if r[0].split()[4]==str(p))
assert mount[1].split()[0]=='ext4' and 'rw' in mount[0].split()[5].split(',')
assert not (os.statvfs(p).f_flag & os.ST_RDONLY)
print('write mount',mount[1].split()[0],mount[1].split()[1])
assert str(p)==os.environ['TEST_ALIAS']
assert not (p.parent/'replay135-matrix').exists()
q=p/'test-mount'
q.write_bytes(b'owned tmpfs alias')
assert q.read_bytes()==b'owned tmpfs alias'
"""],{'SUBJECT':str(subject),'TEST_ALIAS':alias})
    baseline=P/'tmp/endpoint128-profile-filtered'
    expected=json.loads(read(baseline/'result.json'))['non_timing_products']
    assert len(expected)==22 and len(set(row['name'] for row in expected))==22
    names={'journal','responses','observations'}
    for route in ['handoff']:
        dest=products/route
        actual_path=alias+'/'+route
        output=execute(route,[binary['path'],'run',actual_path,'256','8','0','2'],{'CORE141_PATH':route})
        assert ('forwarded_transition_count='+'10').encode() in read(output)
        execute(route+'-restart',[binary['path'],'restart',actual_path])
        timing=json.loads(read(dest/'result.json'))
        restart=json.loads(read(dest/'restart-result.json'))
        assert timing['full_original_eight_observations'] and timing['sample_count']==2
        assert restart['exact_original_response'] and restart['no_append'] and restart['history']==timing['final_history']
        actual=set()
        for top in (dest, *(dest/k for k in names)):
            with os.scandir(top) as entries:
                for item in entries:
                    assert item.name not in {'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'}
                    if item.name not in names|{'result.json','restart-result.json'}:
                        actual.add(str(Path(item.path).relative_to(dest)))
        assert actual==set(row['name'] for row in expected)
        same={}
        for row in expected:
            pre=guarded(baseline/'products'/row['name'])
            after=guarded(dest/row['name'])
            assert checked_file(pre,4*MIB)['sha256']==row['sha256']
            assert read(after)==read(pre)
            same[row['name']]=checked_file(after,4*MIB)
        results[route]=dict(timing=timing,restart=restart,exact_products=same,
                           forwarded=10)
    raw=results['handoff']['timing']
    assert len(raw['samples'])==2
    receipt['diagnostic_median_exceeds_target']=min(row['complete_ns'] for row in raw['samples'])>50_000_000
    status='passed'
finally:
    assert verify(R,E,manifest)==native
    assert checked_file(subject/'result.json',MIB)==source_receipt
    assert all(checked_file(Path(x['path']),32*MIB)==x for x in build['artifacts'].values())
    receipt.update(status=status,results=results,peak_tmpfs_bytes=peak)
    path=work/'result.json'
    with path.open('x') as out:
        json.dump(receipt,out,indent=2)
        out.flush()
        os.fsync(out.fileno())
    print(status,path,flush=True)
