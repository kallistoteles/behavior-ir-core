"""Bounded ext4 publication and restart diagnostic with the Stage141 endpoint."""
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
planned=9*MIB
assert not guarded(P/'active-tree.json').exists()
allocation=select_allocation(F, sys.argv[1] if len(sys.argv)>1 else 'phase111')
p,d=select_profile(F,'core-work10g75-root6g-data3792-active')
g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=allocation)
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
for kind,bound in [(resource.RLIMIT_AS,8*1024**3),(resource.RLIMIT_CPU,420),
                   (resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,32*MIB)]:
    resource.setrlimit(kind,(bound,bound))
known=('129-typed','129-typed-checked','129-typed-resumed','129-endpoint-checked','130-replay','131-commit',
       '132-content','132-content-retry','133-recovery','134-journal-fault','136-codec-red','136-codec-green','137-recovery','138-recovery')
roots=[Path('/dev/shm')/f'behavior-core{n}-{os.getuid()}' for n in known]
roots += [Path('/dev/shm')/n for n in ('core038-transition138-first','core038-transition138-source','core038-transition138-check',
    'core038-transition139-handoff','core038-transition139-handoff-retry','core038-transition139-integration',
    'core038-transition139-tests','core038-transition139-tests-retry','core038-transition139-tests-scoped',
    'core038-transition140-inputs','core038-transition140-inputs-retry','core038-transition140-comparison',
    'core038-transition140-comparison-retry','core038-endpoint141-inputs','core038-endpoint141-custody','core038-endpoint141','core038-endpoint141-run','core038-endpoint142-inputs')]
usage,free=observe(g)
charged={**usage,'temporary':usage['temporary']+sum(footprints({r.name:r for r in roots if guarded(r).exists()}).values())}
admit({**g.limits,'root_admission_bytes':root},charged,free,temporary_growth=planned,evidence_growth=4096,data_growth=4096)
work=guarded(Path('/dev/shm/core038-endpoint142'))
work.mkdir(mode=0o700)
scratch=work/'scratch'
scratch.mkdir()

subject=Path('/dev/shm/core038-endpoint141')
source_receipt=checked_file(subject/'result.json',MIB)
build=json.loads(read(subject/'result.json'))
assert build['status']=='incomplete'
assert all(x['group_empty'] and x['stop_reason'] is None for x in build['commands'].values())
assert [r['exit_code'] for n,r in build['commands'].items() if n.startswith('build-')]==[0,0,0]
assert build['commands']['raw']['exit_code']==1 and b'unowned benchmark path' in read(subject/'raw.stderr')
assert all(checked_file(Path(x['path']),32*MIB)==x for x in build['artifacts'].values())
manifest=build['source_manifest']
native=verify(R,E,manifest)
assert len(native)==1631
binary=build['artifacts']['candidate_endpoint079']
products=guarded(P/'tmp/endpoint142-ext4-products')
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
receipt=dict(format='core038.endpoint142-ext4-diagnostic.v1',profile_sha256=d,source_manifest=manifest,
             mount=host_mount, canonical_root_floor=g.limits['root_admission_bytes'],
             criteria='256 objects, eight-step history, two actions per route, exact 22 files and fresh restart.',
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
    for mode in ('raw','handoff'):
        dest=products/mode
        actual_path=alias+'/'+mode
        output=execute(mode,[binary['path'],'run',actual_path,'256','8','0','2'],{'CORE141_PATH':mode})
        assert ('forwarded_transition_count='+('10' if mode=='handoff' else '0')).encode() in read(output)
        execute(mode+'-restart',[binary['path'],'restart',actual_path])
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
        results[mode]=dict(timing=timing,restart=restart,exact_products=same,
                           forwarded=10 if mode=='handoff' else 0)
    assert results['raw']['restart']['history']==results['handoff']['restart']['history']
    assert results['raw']['restart']['response_sha256']==results['handoff']['restart']['response_sha256']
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
