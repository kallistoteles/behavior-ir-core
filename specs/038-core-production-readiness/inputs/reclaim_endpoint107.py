"""Maintenance only: retire exact closed endpoint raw copies already in checked archives.

Ordinary Native/QA/build/proof admission, including the8GiB Root floor, is never
waived. No new payload archive is created; all original outcomes remain unchanged.
"""
import gzip,hashlib,io,json,lzma,os,resource,stat,sys,tarfile
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';I=F/'inputs';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');W=P/'reclaim-endpoint107001'
sys.path[:0]=[str(R/'experiments/kernel037'),str(I)]
from runner import read,guarded,allocation_check,GateRunner37
from run import select_allocation,select_profile
from guarded_storage079 import observe,admit
from admission_native081 import checked_file
from phase_profile_logic import require_closed
from retention_io068 import sync_retained
H=lambda b:hashlib.sha256(b).hexdigest()
FORBIDDEN={'parameters.bin','compression_prover_key.bin','feature-before038.json','core.mir'}
NAMES=['reclaim_endpoint107.py','reclaim-endpoint107-origins.json','guarded_storage079.py','admission_native081.py','phase_profile_logic.py','retention_io068.py','run.py']

def safe_relative(value):
 p=Path(value)
 if p.is_absolute() or '..' in p.parts or any(v in FORBIDDEN or 'cleanup126' in v for v in p.parts):raise ValueError('RetirementPathScope')
 return p

def recorded(row):
 ref=row['ref'];assert checked_file(Path(ref['path']))==ref
 raw=read(Path(ref['path']))
 if row['encoding']=='raw':return raw
 assert row['encoding']=='gzip'
 with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
  raw=stream.read(32*1024**2+1)
  assert len(raw)<=32*1024**2 and stream.read(1)==b''
 assert len(raw)==row['decoded_bytes'] and H(raw)==row['decoded_sha256']
 return raw

def origins(frozen):
 for row in frozen['rows']:
  rr=recorded(row['receipt']);aa=recorded(row['source_after'])
  require_closed(json.loads(rr),json.loads(aa),{0})
  for key in ['stdout','manifest','controller','archive']:
   assert checked_file(Path(row[key]['path']))==row[key]
  assert row['stdout']['sha256']==json.loads(rr)['stdout_sha256']
  d=json.loads(read(Path(row['manifest']['path'])))
  assert d['format']==row['format'] and d['controller_sha256']==row['controller']['sha256']
  assert (d['archive_bytes'],d['archive_sha256'])==(row['archive']['bytes'],row['archive']['sha256'])

def metadata(path):
 s=guarded(path).lstat()
 assert stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1
 assert s.st_size<=32*1024**2
 return dict(device=s.st_dev,inode=s.st_ino,bytes=s.st_size,mode=stat.S_IMODE(s.st_mode),uid=s.st_uid,gid=s.st_gid,mtime_ns=s.st_mtime_ns,atime_ns=s.st_atime_ns,allocated_bytes=s.st_blocks*512)

def exact_bytes(path,size,digest):
 raw=read(guarded(path))
 if len(raw)!=size or H(raw)!=digest:raise ValueError('Endpoint107PayloadMismatch')
 return raw

def unchanged(path,row):
 actual=metadata(path)
 assert all(actual[k]==row[k] for k in ['device','inode','bytes','mode','uid','gid','mtime_ns'])

def main():
 assert sys.argv[1:]==['run'] and not guarded(P/'active-tree.json').exists()
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 for kind,bound in [(resource.RLIMIT_AS,1024**3),(resource.RLIMIT_CPU,180),(resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,8*1024**2)]:resource.setrlimit(kind,(bound,bound))
 guarded(W).mkdir(mode=0o700,exist_ok=False)
 for n in NAMES:guarded(W/n).write_bytes(read(I/n))
 captured={n:H(read(W/n))for n in NAMES}
 guarded(W/'source-before.json').write_text(json.dumps(captured)+'\n')
 sync_retained([*[W/n for n in NAMES],W/'source-before.json'],[W,P])
 allocation=select_allocation(F,'phase79');allocation_check(allocation)
 p,d=select_profile(F,'core-work10g75-data3792');gate=GateRunner37(profile_path=p,expected_sha=d,allocation_path=allocation);gate.control_paths=(F,)
 usage,free=observe(gate);growth=dict(cache_growth=8*1024**2,temporary_growth=0,evidence_growth=64*1024,data_growth=64*1024)
 physical_error=None
 try:admit(gate.limits,usage,free,**growth)
 except ValueError as failure:
  if str(failure)!='ProspectiveRootFloor':raise
  if free['root']-growth['cache_growth']<256*1024**2:raise
  if free['data']-max(growth['data_growth'],growth['evidence_growth'])<gate.limits['data_admission_bytes']:raise ValueError('ProspectiveDataFloor')
  physical_error=str(failure)
 frozen=json.loads(read(W/'reclaim-endpoint107-origins.json'));origins(frozen)
 rows=[];by_archive={};seen=set()
 allowed={'endpoint-endpoint'+project+'-'+case for project in ['003','004']for case in ['n2-h8','n256-h8','n2-h128','n256-h128']}|{'endpoint-endpoint030-n256-h8'}
 for authority in frozen['rows']:
  manifest=json.loads(read(Path(authority['manifest']['path'])))
  selected={}
  for entry in manifest['entries']:
   relative=safe_relative(entry['private_path'])
   if len(relative.parts)<3 or relative.parts[0]!='tmp' or relative.parts[1]not in allowed:continue
   path=guarded(P/relative)
   if str(path)in seen:raise ValueError('DuplicateRetirementPath')
   seen.add(str(path));meta=metadata(path)
   assert meta['bytes']==entry['bytes'] and meta['mode']==entry['mode']
   assert entry['archive_member']==entry['sha256']+'.payload'
   exact_bytes(path,entry['bytes'],entry['sha256'])
   row=dict(meta,path=str(path),sha256=entry['sha256'],archive=authority['archive'],archive_member=entry['archive_member'])
   rows.append(row);selected.setdefault(entry['archive_member'],[]).append(row)
  by_archive[authority['base']]=selected
 assert 0<len(rows)<=5000 and sum(r['bytes']for r in rows)<512*1024**2
 # Both rejection controls precede archive qualification and every unlink.
 control=bytearray(lzma.compress(b'endpoint107-control'));control[-9]^=1
 try:lzma.decompress(control)
 except lzma.LZMAError:pass
 else:raise ValueError('CorruptXZAccepted')
 try:exact_bytes(Path(rows[0]['path']),rows[0]['bytes'],'0'*64)
 except ValueError as failure:assert str(failure)=='Endpoint107PayloadMismatch'
 else:raise ValueError('WrongSourceAccepted')
 for authority in frozen['rows']:
  manifest=json.loads(read(Path(authority['manifest']['path'])))
  assert len(manifest['members'])<=5000 and sum(v['bytes']for v in manifest['members'])<4*1024**3
  expected=manifest['members'];selected=by_archive[authority['base']];index=0
  inventory={v['name'] for v in expected}
  assert len(inventory)==len(expected) and set(selected)<=inventory
  compared=set()
  with lzma.open(Path(authority['archive']['path']),'rb')as decoded:
   with tarfile.open(fileobj=decoded,mode='r|')as archive:
    for member in archive:
     assert index<len(expected);wanted=expected[index];index+=1
     assert member.isfile()and member.name==wanted['name']and member.size==wanted['bytes']
     assert member.name==wanted['sha256']+'.payload'
     digest=hashlib.sha256();length=0;payload=bytearray()if member.name in selected else None
     with archive.extractfile(member)as stream:
      while True:
       block=stream.read(65536)
       if not block:break
       length+=len(block);assert length<=wanted['bytes'];digest.update(block)
       if payload is not None:
        assert length<=32*1024**2;payload.extend(block)
     assert length==wanted['bytes']and digest.hexdigest()==wanted['sha256']
     for row in selected.get(member.name,[]):
      unchanged(Path(row['path']),row)
      assert read(Path(row['path']))==payload
     if member.name in selected:compared.add(member.name)
   assert index==len(expected) and compared==set(selected)
   # Read through the XZ trailer/CRC rather than stopping at the tar end marker.
   trailing=decoded.read(1024**2+1);assert len(trailing)<=1024**2 and trailing.strip(b'\0')==b'' and decoded.read(1)==b''
 ledger=dict(format='core038.endpoint107-custody.v1',authorities=frozen['rows'],rows=rows,
  preflight=dict(usage=usage,free=free,projection=growth),administrative_maintenance_only=True,
  ordinary_workload_admission_error=physical_error,native_or_QA_workload_admitted=False,
  controls=dict(corrupt_xz_rejected=True,wrong_source_hash_rejected=True),
  restoration='Before ANY historical raw-path consumer, decode the recorded unchanged standard tar/xz archive member; restore complete bytes, verify length/SHA, restore mode/uid/gid/atime_ns/mtime_ns at EACH original path. Existing directories remain. Inode/device/nlink guard retirement only. All original results/receipts/manifests/archives/sources/benchmarks remain unchanged.',
  scope='Only exact already-archived singly-linked closed endpoint temporary raw copies. No source/tool/parameter/index/cache cleanup, no new payload archive, no Native physical admission or semantic acceptance.',whole_product_complete=False)
 target=guarded(W/'custody.json');target.write_text(json.dumps(ledger,indent=2)+'\n');identity=checked_file(target)
 sync_retained([target],[W])
 origins(frozen);allocation_check(allocation)
 for n,h in captured.items():assert H(read(I/n))==H(read(W/n))==h
 assert checked_file(target)==identity
 for row in rows:
  path=Path(row['path']);unchanged(path,row)
  exact_bytes(path,row['bytes'],row['sha256']);path.unlink()
 sync_retained([],list({Path(row['path']).parent for row in rows}))
 for row in rows:assert not Path(row['path']).exists()
 assert checked_file(target)==identity
 for n,h in captured.items():assert H(read(I/n))==H(read(W/n))==h
 origins(frozen);allocation_check(allocation)
 s=os.statvfs(P);root_after=s.f_bavail*s.f_frsize
 report=dict(format=ledger['format'],status='qualified_archived_endpoint_raw_copies_retired',custody=identity,
  files=len(rows),gross_single_link_regular_bytes_retired=sum(v['bytes']for v in rows),gross_recorded_allocated_bytes=sum(v['allocated_bytes']for v in rows),
  root_free_after=root_after,ordinary_root_floor=gate.limits['root_admission_bytes'],root_floor_restored=root_after>=gate.limits['root_admission_bytes'],
  administrative_maintenance_only=True,native_or_QA_workload_admitted=False,global_net_saving_claim=False,
  all_original_archives_and_outcomes_unchanged=True,source_unchanged=True,whole_product_complete=False)
 guarded(W/'result.json').write_text(json.dumps(report,indent=2)+'\n')
 public=guarded(E/'reclaim-endpoint107-result001.json');assert not public.exists();public.write_text(json.dumps(report,indent=2)+'\n')
 sync_retained([W/'result.json',public],[W,E]);print(json.dumps(report))
if __name__=='__main__':main()
