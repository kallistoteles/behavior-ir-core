"""Preserve explicitly scoped closed test executables one at a time."""
import gzip,hashlib,io,json,os,re,stat,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guard_owned_path
from retention_io068 import sync_retained
label=sys.argv[1];count=int(sys.argv[2]);assert re.fullmatch('[a-z0-9-]+',label) and 1<=count<=50
selection=sys.argv[3] if len(sys.argv)>3 else 'integration'
consumer=selection=='--consumer-before-record075'
current_workspace=selection=='--workspace-after-record075'
assert len(sys.argv)==3 or (len(sys.argv)==4 and (consumer or current_workspace))
assert not guard_owned_path(P/'active-tree.json').exists()
closed_run='canonical-052' if current_workspace else 'canonical-051' if consumer else 'evaluation-typing-proof001'
r=json.loads(read(guard_owned_path(E/closed_run/'receipt.json')));a=json.loads(read(guard_owned_path(E/(closed_run+'-source-after.json'))))
assert r['stop_reason']==(None if current_workspace else 'CacheGrowthLimit') and r['tree_empty'] and r['group_empty'] and not r['leftovers_killed'] and a['source_unchanged']
if current_workspace:assert r['exit_code']==0
cutoff=None
if consumer:
 snapshot=guard_owned_path(P/'record-projection075001/green-final.rs')
 assert hashlib.sha256(read(snapshot)).hexdigest()=='4eb3cda3d6ae796da15573210533e77be565816c6c8e0a1037df4afaf6fcae50'
 cutoff=snapshot.stat().st_mtime_ns
paths=subprocess.check_output(['git','ls-files','-z','--','consumer/tests/*.rs' if consumer else 'crates/*/tests/*.rs'],cwd=R).decode().split('\0');stems={Path(x).stem.replace('-','_') for x in paths if x};selected=[]
for p in guard_owned_path(P/('target/consumer/debug/deps' if consumer else 'target/debug/deps')).iterdir():
 match=re.fullmatch('([A-Za-z0-9_]+)-([a-f0-9]{16})',p.name)
 if not match or match[1] not in stems:continue
 p=guard_owned_path(p);s=p.lstat()
 if stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1 and s.st_mode&0o111 and 1024**2<=s.st_size<=32*1024**2 and (cutoff is None or s.st_mtime_ns<cutoff):selected.append((s.st_size,p,s))
selected=sorted(selected,key=lambda x:(-x[0],str(x[1])))[:count];assert len(selected)==count
stage=guard_owned_path(P/('test-executable-preservation-'+label));stage.mkdir(mode=0o700,exist_ok=False);(stage/'controller.py').write_bytes(read(guard_owned_path(Path(__file__))))
rows=[]
for i,(size,p,s) in enumerate(selected):
 raw=read(p);rows.append({'path':str(p.relative_to(P)),'bytes':size,'sha256':hashlib.sha256(raw).hexdigest(),'gzip_path':str(stage/(str(i)+'.gz')),'mode':stat.S_IMODE(s.st_mode),'uid':s.st_uid,'gid':s.st_gid,'mtime_ns':s.st_mtime_ns,'atime_ns':s.st_atime_ns,'inode':s.st_ino,'device':s.st_dev})
plan={'format':'core038.closed-test-executable-preservation.v1','rows':rows,'controller_sha256':hashlib.sha256(read(guard_owned_path(Path(__file__)))).hexdigest(),'scope':'Only explicit tracked integration-test stems, closed single-link owned executable caches. Complete standard gzip is flushed, directory-synced and roundtrip-verified before each unlink. Main CLI/consumer/endpoint binaries, libraries/probes, sources/proofs/SDKs and protected files are excluded. Restore exact bytes/mode/owner/mtime/atime before old cache-sensitive consumers.'};plan_path=stage/'plan.json';plan_path.write_text(json.dumps(plan,indent=2)+'\n');saved=[]
if consumer:
 plan.update(scope='Only tracked consumer integration-test executable stems whose file timestamp predates the exact frozen finalrecord075 source snapshot. Current consumer binaries built for051 are excluded. Full original gzip and metadata retained before unlink; no main CLI/consumer/endpoint/example or library/source/proof/SDK/protected artifact is selected.',closed_run=closed_run,cutoff_ns=cutoff,cutoff_source='record-projection075001/green-final.rs',cutoff_source_sha256='4eb3cda3d6ae796da15573210533e77be565816c6c8e0a1037df4afaf6fcae50')
 plan_path.write_text(json.dumps(plan,indent=2)+'\n')
if current_workspace:
 plan.update(scope='Only tracked workspace integration-test executable stems from the now closed, passing canonical052 cache. Full originals retained for exact restoration before future cache-sensitive QA. The completed logs/receipts and all source remain; main CLI, examples, endpoint binaries, libraries, proofs, SDKs and protected files are excluded.',closed_run=closed_run,closed_receipt_sha256=hashlib.sha256(read(guard_owned_path(E/closed_run/'receipt.json'))).hexdigest())
 plan_path.write_text(json.dumps(plan,indent=2)+'\n')
for row in rows:
 p=guard_owned_path(P/row['path']);raw=read(p);assert hashlib.sha256(raw).hexdigest()==row['sha256'];encoded=gzip.compress(raw,compresslevel=1,mtime=0);target=guard_owned_path(Path(row['gzip_path']))
 with target.open('xb') as stream:stream.write(encoded);stream.flush();os.fsync(stream.fileno())
 with gzip.GzipFile(fileobj=io.BytesIO(read(target))) as stream:assert stream.read(32*1024**2+1)==raw
 sync_retained([target,plan_path],[stage,stage.parent])
 s=p.lstat();assert (s.st_ino,s.st_dev,s.st_nlink)==(row['inode'],row['device'],1);assert hashlib.sha256(read(p)).hexdigest()==row['sha256'];p.unlink();saved.append({'path':row['path'],'gzip_bytes':len(encoded),'gzip_sha256':hashlib.sha256(encoded).hexdigest()})
result={'format':'core038.closed-test-executable-preservation-result.v1','files':len(rows),'bytes_reclaimed':sum(x['bytes'] for x in rows)-sum(x['gzip_bytes'] for x in saved),'all_original_bytes_preserved':True,'validation_acceptance':False,'rows':saved};(stage/'result.json').write_text(json.dumps(result,indent=2)+'\n');guard_owned_path(E/('test-executable-preservation-'+label+'-plan.json')).write_bytes(read(stage/'plan.json'));guard_owned_path(E/('test-executable-preservation-'+label+'-result.json')).write_bytes(read(stage/'result.json'));print(json.dumps({k:result[k] for k in ['files','bytes_reclaimed','all_original_bytes_preserved','validation_acceptance']}))
