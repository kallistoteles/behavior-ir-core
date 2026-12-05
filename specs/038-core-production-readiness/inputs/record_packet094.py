"""Preserve complete dependency-intake diagnostics without granting tool authority."""
import hashlib,json,os,resource,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');S=P/'packet094-source001'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from phase_profile_logic import require_closed
from source_manifest import verify
from research_packet089 import bundle,verify_bundle
from retention_io068 import sync_retained
sha=lambda b:hashlib.sha256(b).hexdigest()
RUNS=[('toolchain094-metadata002',1),('toolchain094-metadata003',0),('toolchain094-metadata004',0),('toolchain094-cache-metadata001',0),('toolchain094-cache-metadata002',0)]

def main():
 assert not guarded(P/'active-tree.json').exists();guarded(S).mkdir(mode=0o700,exist_ok=False)
 names=['record_packet094.py','research_packet089.py','test_research_packet089.py']
 captured={n:read(F/'inputs'/n) for n in names}
 for n,b in captured.items():guarded(S/n).write_bytes(b)
 guarded(S/'source-before.json').write_text(json.dumps({n:sha(b) for n,b in captured.items()})+'\n');sync_retained([S/n for n in names]+[S/'source-before.json'],[S])
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 for k,v in [(resource.RLIMIT_AS,1024**3),(resource.RLIMIT_CPU,180),(resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,8*1024**2)]:resource.setrlimit(k,(v,v))
 a=select_allocation(F,'phase65');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
 quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
 payload={};bundles=[];closures=[]
 def archive(label,rows):
  for i in range(0,len(rows),32):
   chunk=rows[i:i+32];name='toolchain094-'+label+'-'+str(i//32).zfill(3)+'.tar.xz';raw=bundle(chunk);assert verify_bundle(raw,chunk)==len(chunk);payload[name]=raw
   bundles.append(dict(path=name,members=[dict(path=n,bytes=len(b),sha256=sha(b)) for n,b in chunk]))
 for run,code in RUNS:
  receipt=read(E/run/'receipt.json');after=read(E/(run+'-source-after.json'));require_closed(json.loads(receipt),json.loads(after),{code})
  closures.append(dict(run=run,worker_exit=code,receipt_sha256=sha(receipt),source_after_sha256=sha(after)))
  rows=[('receipt.json',receipt),('source-after.json',after),('stdout.txt',read(E/run/'stdout.txt')),('stderr.txt',read(E/run/'stderr.txt'))]
  for path in sorted(guarded(E/run/'source-context').iterdir()):
   if path.name in {'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'} or 'cleanup126' in path.name:raise ValueError('ProtectedPacketName')
   if path.is_file():rows.append(('source-context/'+path.name,read(path)))
  frame_root=guarded(E/(run+'-supervisor-source-before'));frame_raw=read(frame_root/'index.json');frame=json.loads(frame_raw);assert frame['run']==run and len(frame['files'])==7
  rows.append(('supervisor-source-before/index.json',frame_raw))
  for item in frame['files']:
   assert '/' not in item['copy'] and item['copy'].endswith('.py')
   raw=read(frame_root/item['copy']);assert (len(raw),sha(raw))==(item['bytes'],item['sha256']);rows.append(('supervisor-source-before/'+item['copy'],raw))
  archive(run+'-closure',rows)
 context_names=['toolchain_metadata094.py','cache_metadata094.py','native_command082.py','admission_batch082.py','admission_native081.py','source-before.json','plan.json','result.json','metadata.nix','metadata.json','readonly-nix.command.json','readonly-nix.stdout.txt','readonly-nix.stderr.txt','ocaml.narinfo','dune_3.narinfo','findlib.narinfo']
 for name in ['toolchain094-metadata001',*[run for run,code in RUNS]]:
  root=guarded(P/name);rows=[]
  for item in context_names:
   path=guarded(root/item)
   if path.is_file():rows.append((item,read(path)))
  assert rows;archive(name+'-inputs-results',rows)
 root=P/'toolchain094-controls001'
 archive('regression-controls',[(n,read(root/n)) for n in ['test_toolchain_inputs094.py','toolchain_metadata094.py','cache_metadata094.py','red.json','red.stdout.txt','red.stderr.txt','green-test_toolchain_inputs094.py','green-toolchain_metadata094.py','green-cache_metadata094.py','green.json','green.stdout.txt','green.stderr.txt']]+[('initial-test-draft.py',read(P/'toolchain094-tests-draft001.py'))])
 upstream_blobs=0
 for name in ['toolchain094-origin001','toolchain094-pinned-origin002']:
  root=P/name;index=json.loads(read(root/'index.json'));rows=[('index.json',read(root/'index.json'))]
  for row in index['rows']:
   raw=read(root/row['path']);assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['git_blob_sha'];rows.append((row['path'],raw));upstream_blobs+=1
  archive(name,rows)
 root=P/'toolbuild093-origin001';index=json.loads(read(root/'index.json'));row=next(row for row in index['rows'] if row['path']=='flake.nix');raw=read(root/'flake.nix')
 assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['git_blob_sha']
 archive('aeneas-root-build-source',[('flake.nix',raw),('origin.json',(json.dumps(row,indent=2)+'\n').encode())]);upstream_blobs+=1
 refusal=json.loads(read(P/'toolchain094-prepare-refusal-control001/result.json'));assert refusal['outcome']=='NativeAccessorCanarySourceLink'
 archive('prepare-refusal-control',[(n,read(P/'toolchain094-prepare-refusal-control001'/n)) for n in ['original-controller.py','result.json']])
 archive('storage-custody-metadata',[(name+'/'+n,read(P/name/n)) for name,files in [('closed-reading-copies094001',['controller-before.py','plan.json','preflight.json','reuse-note.md']),('closed-export094001',['controller-before.py','plan.json','result.json'])] for n in files])
 old=read(P/'toolchain094-metadata003/metadata.json');new=read(P/'toolchain094-metadata004/metadata.json');assert old==new
 green=json.loads(read(P/'toolchain094-controls001/green.json'));red=json.loads(read(P/'toolchain094-controls001/red.json'))
 assert green['tests']==red['tests']==12 and green['exit_code']==0 and red['exit_code']==1 and green['unchanged_test_sha256']==red['source_hashes']['test_toolchain_inputs094.py']
 for label in ['', 'green-']:assert sha(read(P/'toolchain094-controls001'/(label+'test_toolchain_inputs094.py')))==green['unchanged_test_sha256']
 cache=json.loads(read(P/'toolchain094-cache-metadata002/result.json'));assert len(cache['rows'])==3 and cache['total_bytes']==sum(r['bytes'] for r in cache['rows'])==1946
 for row in cache['rows']:
  raw=read(P/'toolchain094-cache-metadata002'/row['path']);assert row['status']==200 and (len(raw),sha(raw))==(row['bytes'],row['sha256'])
 assessment=dict(format='core038.toolchain094-assessment.v1',closures=closures,bundles=bundles,regression_tests=green['tests'],actual_red_then_green=True,old_new_metadata_bytes_identical=True,upstream_complete_git_blobs=upstream_blobs,cache_metadata_bytes=cache['total_bytes'],preparation_failures=[dict(work='toolchain094-metadata001',outcome='NativeAccessorCanarySourceLink',supervised_native_run=False,original_exception_log_retained=False,fresh_condition_reproduction=refusal)],scope='Read-only dependency metadata and repaired intake provenance. No authenticated package closure, compiler installation, compatible Aeneas executable, native source theorem, runtime speedup or production acceptance.',whole_orchestration_qualification='incomplete',native_baseline=quality['files_manifest'],production_source_changed=False,whole_product_complete=False)
 payload['toolchain094-assessment.json']=(json.dumps(assessment,indent=2)+'\n').encode()
 total=sum(len(b) for b in payload.values());usage,free=observe(g);block=os.statvfs(E).f_frsize
 growth=dict(cache_growth=1024**2,temporary_growth=0,evidence_growth=total+32768,data_growth=sum(((len(b)+block-1)//block)*block for b in payload.values())+32768)
 guarded(S/'candidate-preflight.json').write_text(json.dumps(dict(files=len(payload),public_bytes=total,usage=usage,free=free,projection=growth))+'\n');admit(g.limits,usage,free,**growth)
 plan=dict(format='core038.research-packet094.v1',source_before_sha256={n:sha(b) for n,b in captured.items()},usage=usage,free=free,projection=growth,payloads=[dict(path=n,bytes=len(b),sha256=sha(b)) for n,b in payload.items()],whole_product_complete=False)
 guarded(S/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');sync_retained([S/'plan.json'],[S])
 for n,b in payload.items():
  with guarded(E/n).open('xb') as output:output.write(b)
  assert read(E/n)==b
 for n,b in captured.items():assert read(F/'inputs'/n)==b
 verify(R,E,quality['files_manifest']);sync_retained([E/n for n in payload],[E])
 report=dict(files=len(payload),public_bytes=total,archives=len(bundles),members=sum(len(b['members']) for b in bundles),source_unchanged=True,whole_product_complete=False)
 guarded(S/'result.json').write_text(json.dumps(report,indent=2)+'\n');sync_retained([S/'result.json'],[S]);print(json.dumps(report))

if __name__=='__main__':main()
