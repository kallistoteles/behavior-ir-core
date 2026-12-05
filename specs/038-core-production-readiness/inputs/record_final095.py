"""Retain later custody outcomes and publication controls using tested packet089."""
import hashlib,json,os,resource,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');S=P/'packet095-final001'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from retention_io068 import sync_retained
from research_packet089 import bundle,verify_bundle
sha=lambda b:hashlib.sha256(b).hexdigest()
assert not guarded(P/'active-tree.json').exists();guarded(S).mkdir(mode=0o700)
source=read(Path(__file__));guarded(S/'controller.py').write_bytes(source);sync_retained([S/'controller.py'],[S,P])
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
for k,v in [(resource.RLIMIT_AS,1024**3),(resource.RLIMIT_CPU,120),(resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,8*1024**2)]:resource.setrlimit(k,(v,v))
a=select_allocation(F,'phase66');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
groups=[]
rows=[]
for name in ['closed-reading-copies095001','closed-reading-copies095002','closed-reading-copies095003']:
 for suffix in ['-plan.json.gz','-result.json']:
  rows.append((name+suffix,read(E/(name+suffix))))
 rows.append(('RESTORE-'+name+'.md',read(E/('RESTORE-'+name+'.md'))))
groups.append(('published-custody-outcomes',rows))
groups.append(('closed-supervisor-custody',[(n,read(P/'closed-supervisor095001'/n)) for n in ['controller-before.py','plan.json','result.json']]))
root=P/'publication095-controls001';rows=[]
for path in sorted(guarded(root).iterdir()):
 if path.name in {'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'} or 'cleanup126' in path.name:raise ValueError('ProtectedPacketName')
 if path.suffix in {'.py','.json','.txt'} and path.is_file():rows.append((path.name,read(path)))
groups.append(('publication-helper-controls',rows))
payload={};bundles=[]
for label,rows in groups:
 raw=bundle(rows);assert verify_bundle(raw,rows)==len(rows);name='toolchain095-'+label+'.tar.xz';payload[name]=raw;bundles.append(dict(path=name,members=[dict(path=n,bytes=len(b),sha256=sha(b)) for n,b in rows]))
assessment=dict(format='core038.toolchain095-supplement.v1',bundles=bundles,source_controller_sha256=sha(source),publication_controls='Missingmodule red then10 unchanged helper controls green; whole orchestration incomplete.',custody='Complete public-only reading-copy results and later21-copy supervisor custody, supplementing unchanged main095 packet. Restore original paths/bytes/metadata before historical consumers.',whole_product_complete=False)
payload['toolchain095-supplement.json']=(json.dumps(assessment,indent=2)+'\n').encode()
u,v=observe(g);block=os.statvfs(E).f_frsize;growth=dict(cache_growth=1024**2,temporary_growth=0,evidence_growth=sum(map(len,payload.values()))+16384,data_growth=sum(((len(b)+block-1)//block)*block for b in payload.values())+16384);admit(g.limits,u,v,**growth)
plan=dict(source_controller_sha256=sha(source),preflight=dict(usage=u,free=v,projection=growth),payloads=[dict(path=n,bytes=len(b),sha256=sha(b)) for n,b in payload.items()],whole_product_complete=False)
guarded(S/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');sync_retained([S/'plan.json'],[S])
for n,b in payload.items():
 with guarded(E/n).open('xb') as output:output.write(b)
 assert read(E/n)==b
assert read(Path(__file__))==source;sync_retained([E/n for n in payload],[E])
report=dict(files=len(payload),bytes=sum(map(len,payload.values())),archives=len(bundles),members=sum(len(b['members']) for b in bundles),whole_product_complete=False)
guarded(S/'result.json').write_text(json.dumps(report,indent=2)+'\n');sync_retained([S/'result.json'],[S]);print(json.dumps(report))
