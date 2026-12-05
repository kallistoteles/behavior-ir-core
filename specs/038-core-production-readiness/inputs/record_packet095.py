"""Complete SDK and closed-cache evidence using the unchanged tested089 codec.

This checkpoint recorder grants no compiler/Core authority. Whole orchestration
unit/test-first qualification remains incomplete, as in the preceding recorders.
"""
import hashlib,json,os,resource,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');S=P/'packet095-source001'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from phase_profile_logic import require_closed
from source_manifest import verify
from research_packet089 import bundle,verify_bundle
from retention_io068 import sync_retained
sha=lambda b:hashlib.sha256(b).hexdigest()
RUNS=['cache095-preserve001','toolchain095-closure001','toolchain095-bootstrap001']

def main():
 assert not guarded(P/'active-tree.json').exists();guarded(S).mkdir(mode=0o700,exist_ok=False)
 names=['record_packet095.py','research_packet089.py','test_research_packet089.py']
 captured={n:read(F/'inputs'/n) for n in names}
 for n,b in captured.items():guarded(S/n).write_bytes(b)
 guarded(S/'source-before.json').write_text(json.dumps({n:sha(b) for n,b in captured.items()})+'\n');sync_retained([S/n for n in names]+[S/'source-before.json'],[S])
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 for k,v in [(resource.RLIMIT_AS,1024**3),(resource.RLIMIT_CPU,180),(resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,8*1024**2)]:resource.setrlimit(k,(v,v))
 a=select_allocation(F,'phase66');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
 quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
 payload={};bundles=[];closures=[]
 def archive(label,rows):
  for i in range(0,len(rows),32):
   chunk=rows[i:i+32];name='toolchain095-'+label+'-'+str(i//32).zfill(3)+'.tar.xz';raw=bundle(chunk);assert verify_bundle(raw,chunk)==len(chunk);payload[name]=raw
   bundles.append(dict(path=name,members=[dict(path=n,bytes=len(b),sha256=sha(b)) for n,b in chunk]))
 def flat(root):
  rows=[]
  for path in sorted(guarded(root).iterdir()):
   if path.name in {'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'} or 'cleanup126' in path.name:raise ValueError('ProtectedPacketName')
   if path.suffix not in {'.py','.json','.txt','.md'}:continue
   if path.is_file():rows.append((path.name,read(path)))
  return rows
 for run in RUNS:
  receipt=read(E/run/'receipt.json');after=read(E/(run+'-source-after.json'));require_closed(json.loads(receipt),json.loads(after),{0})
  closures.append(dict(run=run,worker_exit=0,receipt_sha256=sha(receipt),source_after_sha256=sha(after)))
  rows=[('receipt.json',receipt),('source-after.json',after),('stdout.txt',read(E/run/'stdout.txt')),('stderr.txt',read(E/run/'stderr.txt'))]
  rows += [('source-context/'+n,b) for n,b in flat(E/run/'source-context')]
  frame_root=guarded(E/(run+'-supervisor-source-before'));frame_raw=read(frame_root/'index.json');frame=json.loads(frame_raw);assert frame['run']==run and len(frame['files'])==7
  rows.append(('supervisor-source-before/index.json',frame_raw))
  for item in frame['files']:
   assert '/' not in item['copy'] and item['copy'].endswith('.py')
   raw=read(frame_root/item['copy']);assert (len(raw),sha(raw))==(item['bytes'],item['sha256']);rows.append(('supervisor-source-before/'+item['copy'],raw))
  archive(run+'-closure',rows)
 for name in ['closed-cache095-cohort001','toolchain095-closure001','toolchain095-bootstrap001']:
  root=P/name;rows=flat(root);sources=json.loads(read(root/'source-before.json'))
  for n,digest in sources.items():assert sha(read(root/n))==digest
  if name=='toolchain095-bootstrap001':rows.append(('source/Hello095.ml',read(root/'source/Hello095.ml')))
  archive(name+'-inputs-results',rows)
 root=P/'closed-cache095-cohort001';cohort=json.loads(read(root/'result.json'))
 assert cohort['files']==333 and cohort['gross_raw_bytes']==660431299 and cohort['retained_archive_bytes']==223105106
 records=[]
 for item in cohort['records']:
  name=item['record'];assert name.startswith('records/') and Path(name).parts[0]=='records' and len(Path(name).parts)==2 and Path(name).suffix=='.json'
  records.append((name,read(root/name)))
 assert len(records)==333 and len({n for n,b in records})==333;archive('complete-cache-custody-records',records)
 controls=['closed-cache095-controls001','closed-cache095-controls002','cache-cohort095-controls001','toolchain095-closure-controls001','toolchain095-bootstrap-controls001']
 for name in controls:archive(name,flat(P/name))
 archive('initial-cache-test-draft',[('test-draft.py',read(P/'closed-cache095-tests-draft001.py'))])
 archive('phase66',flat(P/'allocation-phase66-source001')+[('current-inputs/'+n,read(F/'inputs'/n)) for n in ['allocation-phase66.json','phase66_continuation.py','test_allocation_phase66.py']]+[('admission.json',read(E/'allocation-phase66-admission001.json'))])
 root=P/'toolchain095-nix-origin001';index=json.loads(read(root/'index.json'));rows=[('index.json',read(root/'index.json'))]
 for item in index['rows']:
  name=item['path'];assert not Path(name).is_absolute() and '..' not in Path(name).parts
  raw=read(root/name);assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==item['git_blob_sha'];assert (len(raw),sha(raw))==(item['bytes'],item['sha256']);rows.append((name,raw))
 archive('pinned-nix-source-and-license',rows)
 for name in ['closed-libraries095001','closed-reading-copies095001','closed-reading-copies095002','closed-reading-copies095003']:
  archive(name+'-custody',flat(P/name))
 red=json.loads(read(P/'closed-cache095-controls002/red.json'));green=json.loads(read(P/'closed-cache095-controls002/green.json'))
 assert red['exit_code']==1 and green['exit_code']==0 and red['tests']==green['tests']==13
 assert red['source_hashes']['test_closed_cache095.py']==green['source_hashes']['test_closed_cache095.py']
 boot=json.loads(read(P/'toolchain095-bootstrap001/result.json'));assert boot['status']=='private_sdk_operational' and boot['paths']==9 and boot['nar_bytes']==425703352 and boot['payload_contents_verified'] and boot['missing_sdk_negative'] and boot['bytecode_compile_and_run']
 assert read(P/'toolchain095-bootstrap001/run-bytecode.stdout.txt')==b'core038-ocaml-bootstrap\n'
 assessment=dict(format='core038.toolchain095-assessment.v1',closures=closures,bundles=bundles,cache_files=333,raw_cache_bytes=660431299,retained_private_archive_bytes=223105106,observed_cache_usage_reduction_bytes=436831513,sdk=boot,private_store=str(P/'ocaml095-private-store001'),private_payloads='Complete333 gzip archives and nine SDK payloads remain private, pinned by full custody/metadata. Public packet contains complete source, command streams, controls, receipts, graph metadata and all333 custody rows, not their binary payloads.',controls=dict(cache_helper=13,cache_caller=4,closure_metadata=13,installed_graph=4,scope='Actual durability/caller regression reds; initial module-absence reds for new helpers/graph checks; full logs retained. All qualification remains scoped.'),whole_orchestration_qualification='incomplete',native_baseline=quality['files_manifest'],production_source_changed=False,scope='Operational owned OCaml/Dune/findlib SDK and qualified closed-cache preservation only. No rebuilt Aeneas executable, native Core theorem, Core speedup, release adoption or production acceptance.',whole_product_complete=False)
 payload['toolchain095-assessment.json']=(json.dumps(assessment,indent=2)+'\n').encode()
 total=sum(len(b) for b in payload.values());usage,free=observe(g);block=os.statvfs(E).f_frsize
 growth=dict(cache_growth=1024**2,temporary_growth=0,evidence_growth=total+32768,data_growth=sum(((len(b)+block-1)//block)*block for b in payload.values())+32768)
 guarded(S/'candidate-preflight.json').write_text(json.dumps(dict(files=len(payload),public_bytes=total,usage=usage,free=free,projection=growth))+'\n');admit(g.limits,usage,free,**growth)
 plan=dict(format='core038.research-packet095.v1',source_before_sha256={n:sha(b) for n,b in captured.items()},usage=usage,free=free,projection=growth,payloads=[dict(path=n,bytes=len(b),sha256=sha(b)) for n,b in payload.items()],whole_product_complete=False)
 guarded(S/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');sync_retained([S/'plan.json'],[S])
 for n,b in payload.items():
  with guarded(E/n).open('xb') as output:output.write(b)
  assert read(E/n)==b
 for n,b in captured.items():assert read(F/'inputs'/n)==b
 verify(R,E,quality['files_manifest']);sync_retained([E/n for n in payload],[E])
 report=dict(files=len(payload),public_bytes=total,archives=len(bundles),members=sum(len(b['members']) for b in bundles),source_unchanged=True,whole_product_complete=False)
 guarded(S/'result.json').write_text(json.dumps(report,indent=2)+'\n');sync_retained([S/'result.json'],[S]);print(json.dumps(report))

if __name__=='__main__':main()
