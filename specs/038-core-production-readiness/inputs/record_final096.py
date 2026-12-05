"""Preserve complete publication helper controls with the tested089 bundle codec."""
import hashlib,json,os,resource,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');S=P/'packet096-final001'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from research_packet089 import bundle,verify_bundle
from retention_io068 import sync_retained
sha=lambda b:hashlib.sha256(b).hexdigest()
assert not guarded(P/'active-tree.json').exists();guarded(S).mkdir(mode=0o700)
source=read(Path(__file__));guarded(S/'controller.py').write_bytes(source);sync_retained([S/'controller.py'],[S,P])
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
for k,v in [(resource.RLIMIT_AS,1024**3),(resource.RLIMIT_CPU,120),(resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,8*1024**2)]:resource.setrlimit(k,(v,v))
a=select_allocation(F,'phase67');allocation_check(a);p,d=select_profile(F,'compiler-build10g-data3808');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
rows=[('controller.py',source)]
for path in sorted(guarded(P/'publication096-controls001').iterdir()):
 if path.name in {'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'} or 'cleanup126' in path.name:raise ValueError('ProtectedPacketName')
 if path.suffix in {'.py','.json','.txt'} and path.is_file():rows.append(('controls/'+path.name,read(path)))
encoded=bundle(rows);assert verify_bundle(encoded,rows)==len(rows)
name='toolchain096-publication-controls.tar.xz';assessment=dict(format='core038.toolchain096-supplement.v1',bundles=[dict(path=name,members=[dict(path=n,bytes=len(b),sha256=sha(b)) for n,b in rows])],publication_scope='Missingmodule red then10 unchanged helper controls green. Source/controls only; complete orchestration qualification incomplete.',whole_product_complete=False)
payload={name:encoded,'toolchain096-supplement.json':(json.dumps(assessment,indent=2)+'\n').encode()}
u,v=observe(g);block=os.statvfs(E).f_frsize;growth=dict(cache_growth=1024**2,temporary_growth=0,evidence_growth=sum(map(len,payload.values()))+16384,data_growth=sum(((len(b)+block-1)//block)*block for b in payload.values())+16384);admit(g.limits,u,v,**growth)
plan=dict(source_controller_sha256=sha(source),preflight=dict(usage=u,free=v,projection=growth),payloads=[dict(path=n,bytes=len(b),sha256=sha(b)) for n,b in payload.items()],whole_product_complete=False)
guarded(S/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');sync_retained([S/'plan.json'],[S])
for n,b in payload.items():
 with guarded(E/n).open('xb') as output:output.write(b)
 assert read(E/n)==b
assert read(Path(__file__))==source;sync_retained([E/n for n in payload],[E])
report=dict(files=len(payload),bytes=sum(map(len,payload.values())),archives=1,members=len(rows),whole_product_complete=False)
guarded(S/'result.json').write_text(json.dumps(report,indent=2)+'\n');sync_retained([S/'result.json'],[S]);print(json.dumps(report))
