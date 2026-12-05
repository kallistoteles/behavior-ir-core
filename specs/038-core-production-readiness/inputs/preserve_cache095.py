"""Preserve closed owned Cargo cache bytes; no compiler or product authority."""
import datetime,hashlib,json,os,re,sys
from pathlib import Path
import stat
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');W=P/'closed-cache095-cohort001';T=P/'tmp/closed-cache095-cohort001'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from phase_profile_logic import require_closed
from source_manifest import verify
from admission_native081 import checked_file
from admission_batch082 import run_guarded
from retention_io068 import sync_retained
from closed_cache095 import preserve_one,PROTECTED,MAX_SOURCE_BYTES,MAX_ENCODED_BYTES
NAMES=['preserve_cache095.py','test_preserve_cache095.py','closed_cache095.py','test_closed_cache095.py','admission_native081.py','admission_batch082.py','ir_stream084.py','retention_io068.py']
sha=lambda b:hashlib.sha256(b).hexdigest()

def canonical():
 rr=read(E/'canonical-060/receipt.json');aa=read(E/'canonical-060-source-after.json');receipt=json.loads(rr);require_closed(receipt,json.loads(aa),{0})
 assert receipt['argv']==[str(R/'scripts/gates.sh')]
 return rr,aa,int(datetime.datetime.fromisoformat(receipt['finished_at_utc']).timestamp()*10**9)

def classify(name):
 if name in PROTECTED or 'cleanup126' in name or re.fullmatch(r'behavior-[0-9a-f]{16}',name):return None
 library=re.fullmatch(r'lib([A-Za-z0-9_]+-[0-9a-f]{16})\.(rlib|rmeta)',name)
 if library:return library.group(2),library.group(1)+'.d'
 if re.fullmatch(r'[A-Za-z0-9_]+-[0-9a-f]{16}',name):return 'elf',name+'.d'
 return None

def main():
 mode=sys.argv[1]
 if mode=='prepare':
  assert not guarded(P/'active-tree.json').exists();guarded(W).mkdir(mode=0o700,exist_ok=False)
  for name in NAMES:guarded(W/name).write_bytes(read(F/'inputs'/name))
  guarded(W/'source-before.json').write_text(json.dumps({n:sha(read(W/n)) for n in NAMES})+'\n');sync_retained([W/n for n in NAMES]+[W/'source-before.json'],[W,W.parent])
  a=select_allocation(F,'phase66');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
  usage,free=observe(g);growth=dict(cache_growth=4*1024**2,temporary_growth=9*1024**2,evidence_growth=384*1024,data_growth=384*1024);admit(g.limits,usage,free,**growth)
  rr,aa,finished=canonical();quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
  controls=json.loads(read(P/'closed-cache095-controls002/green.json'));assert controls['exit_code']==0 and controls['tests']==13
  for name in ['closed_cache095.py','test_closed_cache095.py']:assert controls['source_hashes'][name]==sha(read(W/name))
  root=guarded(P/'target/debug/deps');targets=[];skipped=[]
  with os.scandir(root) as entries:entries=sorted(entries,key=lambda entry:entry.name)
  assert len(entries)<=8192
  for entry in entries:
   selected=classify(entry.name)
   if selected is None:continue
   kind,dependency=selected;info=entry.stat(follow_symlinks=False)
   if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_nlink!=1 or not 0<info.st_size<=MAX_SOURCE_BYTES or info.st_mtime_ns>finished:continue
   path=guarded(root/entry.name);stamp=guarded(root/dependency)
   if not stamp.is_file():continue
   with path.open('rb') as stream:header=stream.read(8)
   magic={'elf':b'\x7fELF','rlib':b'!<arch>\n','rmeta':b'rust\x00\x00\x00\x0a'}[kind]
   if not header.startswith(magic):skipped.append(dict(name=entry.name,reason='unrecognized cache header'));continue
   ref=checked_file(path,MAX_SOURCE_BYTES);stamp_ref=checked_file(stamp,1024**2)
   targets.append(dict(**ref,kind=kind,dependency=stamp_ref,device=info.st_dev,inode=info.st_ino,mode=stat.S_IMODE(info.st_mode),uid=info.st_uid,gid=info.st_gid,mtime_ns=info.st_mtime_ns))
  assert 0<len(targets)<=1024
  for name in ['records','archives']:guarded(W/name).mkdir(mode=0o700)
  guarded(T).mkdir(mode=0o700,exist_ok=False);assert W.stat().st_dev==T.stat().st_dev
  plan=dict(source_hashes={n:sha(read(W/n)) for n in NAMES},canonical_receipt_sha256=sha(rr),canonical_source_after_sha256=sha(aa),native_baseline=quality['files_manifest'],targets=targets,skipped=skipped,maximum_transport_bytes=MAX_ENCODED_BYTES,maximum_record_total_bytes=2*1024**2,minimum_root_free_bytes=g.limits['root_admission_bytes'],minimum_data_free_bytes=g.limits['data_admission_bytes'],preflight=dict(usage=usage,free=free,projection=growth),scope='Closed owned cache custody only. Canonical060 is a closure/configuration reference, not individual compiler provenance. Every complete original is preserved before unlink; no proof, compiler, runtime or product acceptance.',restoration='Read each durable records/NNNN.json. Recover complete source bytes from archive or temporary_archive only after checking encoded size/SHA, decoded source size/SHA; restore original path,mode,uid,gid,mtime,atime BEFORE historical raw-file consumers or admit an explicit fresh locked-source rebuild. In an interrupted run, a row may precede unlink/promotion; determine actual state by full bytes, never by row presence alone. At least one synced recovery archive survives source retirement. Protected3c libraries, advertised application paths outside target/debug/deps, behavior-<hash> CLI names and hardlinked entries remain excluded.',whole_orchestration_qualification='incomplete',whole_product_complete=False)
  guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');binding=guarded(F/'inputs/closed-cache095-binding001.json');binding.write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n');sync_retained([W/'plan.json',binding],[W/'records',W/'archives',W,W.parent,T,T.parent,binding.parent]);print(json.dumps(dict(prepared=True,files=len(targets),raw_bytes=sum(r['bytes'] for r in targets),skipped=len(skipped),whole_product_complete=False)));return
 if mode!='run':raise ValueError('CachePreservationMode')
 binding=json.loads(read(F/'inputs/closed-cache095-binding001.json'));plan_raw=read(W/'plan.json');assert sha(plan_raw)==binding['plan_sha256'];plan=json.loads(plan_raw)
 def sources():
  assert sha(read(W/'plan.json'))==binding['plan_sha256']
  for name,digest in plan['source_hashes'].items():assert sha(read(W/name))==sha(read(F/'inputs'/name))==digest
  rr,aa,finished=canonical();assert sha(rr)==plan['canonical_receipt_sha256'] and sha(aa)==plan['canonical_source_after_sha256']
  verify(R,E,plan['native_baseline'])
 def action():
  done=[];record_bytes=0
  try:
   for index,target in enumerate(plan['targets']):
    allocation_check(select_allocation(F,'phase66'))
    root_free=os.statvfs(P);data_free=os.statvfs(F)
    if root_free.f_bavail*root_free.f_frsize-plan['maximum_transport_bytes']<plan['minimum_root_free_bytes'] or data_free.f_bavail*data_free.f_frsize<plan['minimum_data_free_bytes']:raise ValueError('CachePreservationFreeFloor')
    path=guarded(Path(target['path']));info=path.lstat()
    assert (info.st_dev,info.st_ino,info.st_size,info.st_nlink,stat.S_IMODE(info.st_mode),info.st_uid,info.st_gid,info.st_mtime_ns)==(target['device'],target['inode'],target['bytes'],1,target['mode'],target['uid'],target['gid'],target['mtime_ns'])
    assert checked_file(Path(target['dependency']['path']),1024**2)==target['dependency']
    def persist(row):
     nonlocal record_bytes
     row=dict(row,kind=target['kind'],dependency=target['dependency'],canonical_receipt_sha256=plan['canonical_receipt_sha256'],scope=plan['scope'])
     body=(json.dumps(row,indent=2)+'\n').encode();record_bytes+=len(body)
     if record_bytes>plan['maximum_record_total_bytes']:raise ValueError('CachePreservationRecordBound')
     record=guarded(W/'records'/(str(index).zfill(4)+'.json'))
     with record.open('xb') as output:output.write(body)
     sync_retained([record],[record.parent])
    row=preserve_one(path,T/(str(index).zfill(4)+'.gz'),W/'archives'/(str(index).zfill(4)+'.gz'),expected_sha256=target['sha256'],persist_record=persist,max_encoded_bytes=plan['maximum_transport_bytes'])
    done.append(dict(source=row['source'],source_bytes=row['source_bytes'],archive_bytes=row['archive_bytes'],record='records/'+str(index).zfill(4)+'.json'))
    if (index+1)%64==0:print(json.dumps(dict(preserved_files=index+1)),flush=True)
  except BaseException as failure:
   report=dict(status='preservation_incomplete',completed=done,error=type(failure).__name__+': '+str(failure),restoration=plan['restoration'],whole_product_complete=False)
   guarded(W/'result.json').write_text(json.dumps(report,indent=2)+'\n');sync_retained([W/'result.json'],[W]);raise
  report=dict(status='closed_cache_preserved',files=len(done),gross_raw_bytes=sum(r['source_bytes'] for r in done),retained_archive_bytes=sum(r['archive_bytes'] for r in done),records=done,restoration=plan['restoration'],scope=plan['scope'],whole_orchestration_qualification='incomplete',whole_product_complete=False)
  guarded(W/'result.json').write_text(json.dumps(report,indent=2)+'\n');sync_retained([W/'result.json'],[W]);print(json.dumps({k:v for k,v in report.items() if k not in ['records','restoration','scope']}))
 run_guarded(sources,action)

if __name__=='__main__':main()
