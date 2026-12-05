"""Complete bounded library093 source/log packets; compiled payloads stay private/pinned."""
import hashlib,json,os,resource,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');S=P/'packet093-source003'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from phase_profile_logic import require_closed
from source_manifest import verify
from research_packet089 import bundle,verify_bundle
from retention_io068 import sync_retained
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
 assert not guarded(P/'active-tree.json').exists();guarded(S).mkdir(mode=0o700,exist_ok=False)
 names=['record_packet093.py','research_packet089.py','test_research_packet089.py'];captured={n:read(F/'inputs'/n) for n in names}
 for n,b in captured.items():guarded(S/n).write_bytes(b)
 guarded(S/'source-before.json').write_text(json.dumps({n:sha(b) for n,b in captured.items()})+'\n');sync_retained([S/n for n in names]+[S/'source-before.json'],[S])
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 for kind,bound in [(resource.RLIMIT_AS,1024**3),(resource.RLIMIT_CPU,180),(resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,8*1024**2)]:resource.setrlimit(kind,(bound,bound))
 a=select_allocation(F,'phase65');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
 quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
 payload={};bundles=[]
 def archive(label,rows):
  for i in range(0,len(rows),32):
   chunk=rows[i:i+32];name='library093-'+label+'-'+str(i//32).zfill(3)+'.tar.xz';data=bundle(chunk);assert verify_bundle(data,chunk)==len(chunk);payload[name]=data
   bundles.append(dict(path=name,members=[dict(path=n,bytes=len(b),sha256=sha(b)) for n,b in chunk]))
 closures=[]
 for run,code in [('library093-dependencies001',0),('library093-build002',0),('library093-proof001',1),('library093-proof003',0)]:
  receipt=read(E/run/'receipt.json');after=read(E/(run+'-source-after.json'));require_closed(json.loads(receipt),json.loads(after),{code});closures.append(dict(run=run,worker_exit=code,receipt_sha256=sha(receipt),source_after_sha256=sha(after)))
  rows=[('receipt.json',receipt),('source-after.json',after),('stdout.txt',read(E/run/'stdout.txt')),('stderr.txt',read(E/run/'stderr.txt'))]
  root=guarded(E/run/'source-context')
  for path in sorted(root.iterdir()):
   if path.name in {'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'}:raise ValueError('ProtectedPacketName')
   if path.is_file():rows.append(('source-context/'+path.name,read(path)))
  frame_root=guarded(E/(run+'-supervisor-source-before'));frame_raw=read(frame_root/'index.json');frame=json.loads(frame_raw);assert frame['run']==run and len(frame['files'])==7
  rows.append(('supervisor-source-before/index.json',frame_raw))
  for item in frame['files']:
   assert '/' not in item['copy'] and item['copy'].endswith('.py')
   raw=read(frame_root/item['copy']);assert (len(raw),sha(raw))==(item['bytes'],item['sha256']);rows.append(('supervisor-source-before/'+item['copy'],raw))
  archive(run+'-closure',rows)
 dep=P/'library093-dependencies001';build=P/'library093-build002';proof=P/'library093-proof003'
 dp=json.loads(read(dep/'plan.json'));dr=json.loads(read(dep/'result.json'));br=json.loads(read(build/'result.json'));pr=json.loads(read(proof/'result.json'))
 assert dr['modules']==272 and dr['affected_modules']==52 and br['rebuilt_modules']==52 and br['context_files']==3236 and pr['status']=='proved_for_declared_subject'
 archive('original-library-source',[(row['relative'],read(dep/'project'/row['relative'])) for row in dp['sources']])
 archive('library-source-and-context',[(n,read(build/n)) for n in ['project/Aeneas/Std/Core/Iter.lean','project/LibraryConsumer093.lean','mutant/LibraryConsumer093.lean','project/Registry093.lean','original-library-manifest.json','library-manifest.json','plan.json','result.json']]+[('LICENSE-AENEAS',read(E/'iterator090-tool-source-LICENSE.md'))])
 rows=[]
 for label in ['old-consumer',*[('deps-'+str(i).zfill(3)) for i in range(272)]]:
  for suffix in ['command.json','stdout.txt','stderr.txt']:rows.append((label+'.'+suffix,read(dep/(label+'.'+suffix))))
 archive('compiler-dependencies',rows)
 rows=[]
 for label in [*[('module-'+str(i).zfill(3)) for i in range(52)],'consumer','wrong-dispatch','registry-before','registry-after']:
  for suffix in ['command.json','stdout.txt','stderr.txt']:rows.append((label+'.'+suffix,read(build/(label+'.'+suffix))))
 archive('compiler-build',rows)
 archive('dependency-metadata',[(n,read(dep/n)) for n in ['plan.json','result.json','dependencies.json','project/LibraryConsumer093.lean']])
 rows=[(n,read(proof/n)) for n in ['plan.json','result.json','library-manifest.json','replay-tool.json','project/LibraryConsumer093.lean','project/Audit.lean','project/KernelLiteralReplay.lean','stdmap-model092-roots.json']]
 for label in ['lean-LibraryConsumer093','lean-Audit','export-roots','fresh-kernel','fresh-kernel-wrong-proof']:
  for n in ['result.json','stdout.txt','stderr.txt']:
   if label=='export-roots' and n=='stdout.txt':continue
   rows.append(('check/'+label+'/'+n,read(proof/'check'/label/n)))
 archive('proof-checks',rows)
 archive('unit-controls',[(n,read(P/'library093-controls001'/n)) for n in ['test_library_rebuild093.py','test_library_rebuild093-final.py','library_rebuild093.py','red.stdout.txt','red.stderr.txt','red002.stderr.txt','red003.stderr.txt','green.stdout.txt','green.stderr.txt','result.json']])
 for label in ['library093-build001','library093-proof001','library093-proof002']:
  root=P/label;rows=[(n,read(root/n)) for n in ['source-before.json']]
  for n in ['library_build093.py','library_proof093.py','plan.json']:
   path=guarded(root/n)
   if path.is_file():rows.append((n,read(path)))
  archive(label+'-retained-attempt',rows)
 up=P/'toolbuild093-origin001';index=json.loads(read(up/'index.json'));rows=[('index.json',read(up/'index.json'))]
 for row in index['rows']:
  if 'error' not in row:
   raw=read(up/row['path']);assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['git_blob_sha'];rows.append((row['path'],raw))
 archive('upstream-build-source',rows)
 rows=[]
 for i in range(1,9):
  root=P/('closed-private-index093'+str(i).zfill(3))
  for n in ['controller-before.py','plan.json','result.json']:rows.append((root.name+'/'+n,read(root/n)))
 archive('opaque-index-custody-metadata-only',rows)
 exports=[]
 for path in [proof/'check/export-roots/stdout.txt',proof/'check/wrong-root-proof.jsonl']:
  raw=read(path);exports.append(dict(path=str(path),bytes=len(raw),sha256=sha(raw),retained_complete_private=True))
 assessment=dict(format='core038.library093-assessment.v1',closures=closures,compiler_dependency_modules=272,original_source_bytes=1909517,rebuilt_modules=52,fresh_runtime_files=312,fresh_runtime_bytes=br['fresh_runtime_bytes'],context_files=3236,model_roots=3,selected_declarations=pr['export_policy']['declaration_count'],exports=exports,bundles=bundles,compiled_library_payloads='Complete private/pinned by published3236-entry manifest; not all public payloads.',scope='Compatible private library closure and three Type0 model laws. No native Rust constructor/dictionary/heap/compiler/ABI refinement, rebuilt Aeneas executable, full P1-P8 or production acceptance.',whole_orchestration_qualification='incomplete',native_baseline=quality['files_manifest'],production_source_changed=False,whole_product_complete=False)
 payload['library093-assessment.json']=(json.dumps(assessment,indent=2)+'\n').encode()
 total=sum(len(b) for b in payload.values());usage,free=observe(g);block=os.statvfs(E).f_frsize
 growth=dict(cache_growth=4*1024**2,temporary_growth=0,evidence_growth=total+32768,data_growth=sum(((len(b)+block-1)//block)*block for b in payload.values())+32768);guarded(S/'candidate-preflight.json').write_text(json.dumps(dict(files=len(payload),public_bytes=total,usage=usage,free=free,projection=growth))+'\n');admit(g.limits,usage,free,**growth)
 plan=dict(format='core038.research-packet093.v1',source_before_sha256={n:sha(b) for n,b in captured.items()},usage=usage,free=free,projection=growth,payloads=[dict(path=n,bytes=len(b),sha256=sha(b)) for n,b in payload.items()],whole_product_complete=False)
 guarded(S/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');sync_retained([S/'plan.json'],[S])
 for n,b in payload.items():
  with guarded(E/n).open('xb') as output:output.write(b)
  assert read(E/n)==b
 for n,b in captured.items():assert read(F/'inputs'/n)==b
 verify(R,E,quality['files_manifest']);sync_retained([E/n for n in payload],[E])
 report=dict(files=len(payload),public_bytes=total,archives=len(bundles),members=sum(len(b['members']) for b in bundles),source_unchanged=True,whole_product_complete=False)
 guarded(S/'result.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()

