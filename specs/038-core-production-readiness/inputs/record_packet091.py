"""Publish complete bounded std Map sources/logs; retain full private proof exports."""
import hashlib,json,os,resource,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');S=P/'packet091-source001'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from phase_profile_logic import require_closed
from source_manifest import verify
from research_packet089 import bundle,verify_bundle
from retention_io068 import sync_retained
sha=lambda b:hashlib.sha256(b).hexdigest()
def encoded(rows):
 data=bundle(rows);assert verify_bundle(data,rows)==len(rows);return data
def main():
 assert not guarded(P/'active-tree.json').exists();guarded(S).mkdir(mode=0o700,exist_ok=False)
 names=['record_packet091.py','research_packet089.py','test_research_packet089.py'];captured={n:read(F/'inputs'/n) for n in names}
 for n,b in captured.items():guarded(S/n).write_bytes(b)
 guarded(S/'source-before.json').write_text(json.dumps({n:sha(b) for n,b in captured.items()})+'\n');sync_retained([S/n for n in names]+[S/'source-before.json'],[S])
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 for kind,bound in [(resource.RLIMIT_AS,1024**3),(resource.RLIMIT_CPU,180),(resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,8*1024**2)]:resource.setrlimit(kind,(bound,bound))
 a=select_allocation(F,'phase63');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
 quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest']);closures=[]
 for name,code in [('foreign091-inventory001',1),('stdmap091-source001',1),('stdmap091-exact001',1),('stdmap091-fields001',0),('stdmap091-proof-checked001',1),('stdmap091-proof-reused001',0),('stdmap091-variants001',1),('stdmap091-variants003',0)]:
  rr=read(E/name/'receipt.json');aa=read(E/(name+'-source-after.json'));require_closed(json.loads(rr),json.loads(aa),{code});closures.append(dict(run=name,worker_exit=code,receipt_sha256=sha(rr),source_after_sha256=sha(aa)))
 rr=read(E/'stdmap091-variants002/receipt.json');aa=read(E/'stdmap091-variants002-source-after.json');r=json.loads(rr);s=json.loads(aa)
 assert r['exit_code'] is None and r['stop_reason']=='SpawnError' and r['group_empty'] and r['tree_empty'] and r['leftovers_killed'] is False and s['source_unchanged'] and s['error'] is None
 closures.append(dict(run='stdmap091-variants002',worker_exit=None,stop='SpawnError',receipt_sha256=sha(rr),source_after_sha256=sha(aa)))
 payload={};origins=P/'stdlib091-origins001';native=read(origins/'native-map.rs');analysis=read(origins/'analysis-map.rs');assert native==analysis and len(native)==6425
 payload['stdmap091-upstream-source.tar.xz']=encoded([(n,read(origins/n)) for n in ['native-map.rs','analysis-map.rs','LICENSE-MIT']])
 native_work=P/'typing-extractions/stdmap091source001';nr=json.loads(read(native_work/'result.json'));assert [r['exit_code'] for r in nr['native']]==[0,101]
 rows=[]
 for n in ['src/lib.rs','mutant.rs','plan.json','result.json']:
  p=guarded(native_work/n)
  if p.is_file():rows.append((n,read(p)))
 for label in ['correct','mutant']:
  for kind in ['build','tests']:
   for suffix in ['command.json','stdout.txt','stderr.txt']:
    p=guarded(native_work/(label+'-'+kind+'.'+suffix))
    assert p.is_file();rows.append((p.name,read(p)))
 for label in ['native-version','analysis-version']:
  for suffix in ['command.json','stdout.txt','stderr.txt']:rows.append((label+'.'+suffix,read(native_work/(label+'.'+suffix))))
 for n in ['Cargo.toml','Cargo.lock']:rows.append((n,read(native_work/n)))
 payload['stdmap091-native-complete.tar.xz']=encoded(rows)
 acquisitions=[]
 for directory in ['foreign091001','stdmap091source001','stdmap091exact001','stdmap091fields001']:
  root=P/'typing-extractions'/directory
  for n in ['plan.json','result.json']:
   p=guarded(root/n)
   if p.is_file():acquisitions.append((directory+'/'+n,read(p)))
 payload['stdmap091-acquisition-results.tar.xz']=encoded(acquisitions)
 fields=P/'typing-extractions/stdmap091fields001';variants=P/'typing-extractions/stdmap091variants002';rows=[];ir=[]
 for label,root in [('ordinary',fields/'source-fields'),('except-types',fields/'source-fields-mut'),('benign',variants/'benign'),('wrong-rust',variants/'wrong-rust')]:
  for n in ['Types.lean','Funs.lean','Stdmap091.lean','translation.json']:rows.append((label+'/'+n,read(root/'generated'/n)))
  assert not guarded(root/'generated/FunsExternal_Template.lean').exists()
  ir.append((label+'/stdmap091.llbc',read(root/'stdmap091.llbc')))
 payload['stdmap091-generated-complete.tar.xz']=encoded(rows);payload['stdmap091-ir-complete.tar.xz']=encoded(ir)
 original=P/'stdmap091-proof-reused001';result=json.loads(read(original/'result.json'));assert result['status']=='proved_for_declared_subject' and len(result['expected_roots'])==8 and result['export_policy']['declaration_count']==723
 vr=json.loads(read(variants/'result.json'));assert [r['name'] for r in vr['rows']]==['benign','wrong-rust','weakened-type','injected-axiom'] and vr['rows'][0]['status']=='proved_for_declared_subject' and all('rejected' in r for r in vr['rows'][1:])
 payload['stdmap091-proof-result.json']=read(original/'result.json');payload['stdmap091-control-results.json']=read(variants/'result.json')
 for label,root in [('original',original),*[(n,variants/n) for n in ['benign','wrong-rust','weakened-type','injected-axiom']]]:
  rows=[]
  for n in ['project/StdMapStep091.lean','project/Audit.lean','project/Stdmap091/Types.lean','project/Stdmap091/Funs.lean','src/lib.rs','result.json']:
   p=guarded(root/n)
   if p.is_file():rows.append((n,read(p)))
  check=guarded(root/'check');logs=[]
  for name in ['lean-Stdmap091-Types','lean-Stdmap091-Funs','lean-StdMapStep091','lean-Audit','export-roots','fresh-kernel','fresh-kernel-wrong-proof']:
   directory=guarded(check/name)
   if not directory.is_dir():continue
   for n in ['result.json','stdout.txt','stderr.txt']:
    if name=='export-roots' and n=='stdout.txt':continue
    p=guarded(directory/n)
    if p.is_file():logs.append((name+'/'+n,read(p)))
  payload['stdmap091-'+label+'-sources.tar.xz']=encoded(rows)
  payload['stdmap091-'+label+'-checks.tar.xz']=encoded(logs)
 exports=[]
 for label,root in [('original',original),('benign',variants/'benign')]:
  for n in ['check/export-roots/stdout.txt','check/wrong-root-proof.jsonl']:
   b=read(root/n);exports.append(dict(subject=label,path=str(root/n),bytes=len(b),sha256=sha(b),retained_complete_private=True))
 assert exports[0]['sha256']==exports[2]['sha256'] and exports[1]['sha256']==exports[3]['sha256']
 rows=[]
 for directory in ['stdmap091-library-pin-controls001','stdmap091-library-pin-controls002','replay091-window-controls001','replay091-tool-controls001','allocation-phase63-source001']:
  root=guarded(P/directory);members=[]
  with os.scandir(root) as items:
   for entry in items:
    if entry.name in {'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'}:raise ValueError('ProtectedControlName')
    if entry.name.endswith(('.py','.json','.stdout.txt','.stderr.txt')):members.append((entry.name,read(guarded(root/entry.name))))
  payload['stdmap091-'+directory+'.tar.xz']=encoded(members)
 failed=P/'stdmap091-proof-checked001';rows=[('proof-before.lean',read(failed/'project/StdMapStep091.lean')),('controller-before.py',read(failed/'stdmap_proof_checked091.py')),('KernelLiteralReplay.lean',read(failed/'project/KernelLiteralReplay.lean')),('KernelLiteralReplay.c',read(failed/'project/KernelLiteralReplay.c'))]
 for label in ['compile-kernel-replay','link-kernel-replay','lean-StdMapStep091']:
  for n in ['result.json','stdout.txt','stderr.txt']:rows.append((label+'/'+n,read(failed/'check'/label/n)))
 payload['stdmap091-failed-proof-complete.tar.xz']=encoded(rows)
 failed_variant=P/'typing-extractions/stdmap091variants001';payload['stdmap091-failed-control-setup.tar.xz']=encoded([('controller-before.py',read(failed_variant/'stdmap_variants091.py')),('plan.json',read(failed_variant/'plan.json')),('stderr.txt',read(E/'stdmap091-variants001/stderr.txt'))])
 assessment=dict(format='core038.stdmap091-assessment.v1',closures=closures,native_tests=12,actual_native_mutant_exit=101,upstream_source_bytes=6425,upstream_sources_equal=True,expected_roots=8,selected_declarations=723,original_and_benign_exports_equal=True,exports=exports,private_export_scope='Each complete4,361,107-byte export and invalid-proof export remains at the pinned private path; source/type/audit/command/kernel logs are public. No exported proof bytes were retired. Reproduce using published exact sources and pinned tools.',actual_source_control_scope='Wrong actual caller, not mutation of the Nix std source. Both source acquisitions retain the real standard Map.next body; imported representation/dictionaries/native compiler/heap relations remain open.',whole_orchestration_unit_qualification='incomplete',native_baseline=quality['files_manifest'],production_source_changed=False,whole_product_complete=False)
 payload['stdmap091-assessment.json']=(json.dumps(assessment,indent=2)+'\n').encode()
 total=sum(len(b) for b in payload.values());u,f=observe(g);growth=dict(cache_growth=4*1024**2,temporary_growth=0,evidence_growth=total+16384,data_growth=total+16384);admit(g.limits,u,f,**growth)
 plan=dict(format='core038.research-packet091.v1',source_before_sha256={n:sha(b) for n,b in captured.items()},usage=u,free=f,projection=growth,payloads=[dict(path=n,bytes=len(b),sha256=sha(b)) for n,b in payload.items()],whole_product_complete=False)
 guarded(S/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');sync_retained([S/'plan.json'],[S])
 for n,b in payload.items():
  with guarded(E/n).open('xb') as out:out.write(b)
  assert read(E/n)==b
 for n,b in captured.items():assert read(F/'inputs'/n)==b
 verify(R,E,quality['files_manifest']);sync_retained([E/n for n in payload],[E]);guarded(S/'result.json').write_text(json.dumps(dict(files=len(payload),public_bytes=total,source_unchanged=True,whole_product_complete=False),indent=2)+'\n');print(json.dumps(dict(files=len(payload),public_bytes=total,source_unchanged=True)))
if __name__=='__main__':main()
