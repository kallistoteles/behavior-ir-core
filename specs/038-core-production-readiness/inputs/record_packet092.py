"""Complete bounded research sources and logs; no whole-Core acceptance."""
import hashlib,json,os,resource,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');S=P/'packet092-source001'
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
 names=['record_packet092.py','research_packet089.py','test_research_packet089.py'];captured={n:read(F/'inputs'/n) for n in names}
 for n,b in captured.items():guarded(S/n).write_bytes(b)
 guarded(S/'source-before.json').write_text(json.dumps({n:sha(b) for n,b in captured.items()})+'\n');sync_retained([S/n for n in names]+[S/'source-before.json'],[S])
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 for kind,bound in [(resource.RLIMIT_AS,1024**3),(resource.RLIMIT_CPU,180),(resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,8*1024**2)]:resource.setrlimit(kind,(bound,bound))
 a=select_allocation(F,'phase64');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
 q=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,q['files_manifest']);closures=[]
 runs=[('stdmap092-construct001',1),('stdmap092-model-red001',1),('stdmap092-model-red003',0),*[(f'stdmap092-model-green{i:03}',1) for i in [1,2,4,5,6,7,8]],('stdmap092-model-green009',0)]
 for name,code in runs:
  rr=read(E/name/'receipt.json');aa=read(E/(name+'-source-after.json'));require_closed(json.loads(rr),json.loads(aa),{code});closures.append(dict(run=name,worker_exit=code,receipt_sha256=sha(rr),source_after_sha256=sha(aa)))
 payload={};up=P/'stdlib092-origins001';rows=[(n,read(up/n)) for n in ['index.json','native-iterator.rs','analysis-iterator.rs']];rows.append(('LICENSE-MIT',read(P/'stdlib091-origins001/LICENSE-MIT')));payload['stdmap092-upstream-complete.tar.xz']=encoded(rows)
 native=P/'typing-extractions/stdmap092construct001';nr=json.loads(read(native/'result.json'));assert [r.get('test_exit') for r in nr['native']]==[None,0,101] and len(nr['variants'])==4 and all(r['charon_exit_code']==0 and r['aeneas_exit_code']==2 for r in nr['variants'])
 rows=[(n,read(native/n)) for n in ['native-red.rs','src/lib.rs','native-mutant.rs','plan.json','result.json','upstream/default-map-method.rs']]
 for label in ['missing-helper','correct','consume-first']:
  for kind in ['build',*(['tests'] if label!='missing-helper' else [])]:
   for suffix in ['command.json','stdout.txt','stderr.txt']:rows.append((label+'-'+kind+'.'+suffix,read(native/(label+'-'+kind+'.'+suffix))))
 payload['stdmap092-native-complete.tar.xz']=encoded(rows)
 for label in ['opaque-generic','source-generic','source-default','source-slice']:
  rows=[(n,read(native/label/n)) for n in ['stdmap092.llbc','charon.command.json','charon.stdout.txt','charon.stderr.txt','aeneas.command.json','aeneas.stdout.txt','aeneas.stderr.txt']];payload['stdmap092-'+label+'-complete.tar.xz']=encoded(rows)
 work=P/'stdlib092-model-green009';model=json.loads(read(work/'result.json'));assert model['status']=='candidate_library_and_declared_model_laws_checked' and model['roots']==3 and model['wrong_dispatch_exit']==1
 proof=json.loads(read(work/'proof/result.json'));assert proof['status']=='proved_for_declared_subject' and proof['export_policy']['root_count']==3
 payload['stdmap092-model-result.json']=read(work/'result.json');payload['stdmap092-model-proof-result.json']=read(work/'proof/result.json')
 rows=[(n,read(work/n)) for n in ['Iter-before.lean','project/Aeneas/Std/Core/Iter.lean','candidate.patch','project/Registry092.lean','proof/project/StdMapModel092.lean','mutant/project/StdMapModel092.lean','stdmap-model092-roots.json','proof/import-context.json','plan.json']];rows.append(('LICENSE-AENEAS',read(E/'iterator090-tool-source-LICENSE.md')));payload['stdmap092-model-complete-source.tar.xz']=encoded(rows)
 rows=[]
 for label in ['candidate-library','registry-before','registry-after','wrong-dispatch']:
  for suffix in ['command.json','stdout.txt','stderr.txt']:rows.append((label+'.'+suffix,read(work/(label+'.'+suffix))))
 payload['stdmap092-model-compiler-controls.tar.xz']=encoded(rows)
 rows=[]
 for label in ['lean-StdMapModel092','lean-Audit','export-roots','fresh-kernel','fresh-kernel-wrong-proof']:
  for name in ['result.json','stdout.txt','stderr.txt']:
   if label=='export-roots' and name=='stdout.txt':continue
   rows.append((label+'/'+name,read(work/'proof/check'/label/name)))
 payload['stdmap092-model-proof-checks.tar.xz']=encoded(rows)
 for index in [1,2,4,5,6,7,8]:
  root=P/(f'stdlib092-model-green{index:03}');rows=[('controller-before.py',read(root/'stdmap_model_green092.py')),('candidate-source.lean',read(root/'project/Aeneas/Std/Core/Iter.lean')),('plan.json',read(root/'plan.json')),('result.json',read(root/'result.json')),('worker.stderr.txt',read(E/(f'stdmap092-model-green{index:03}')/'stderr.txt'))]
  for label in ['candidate-library','registry-before']:
   for suffix in ['command.json','stdout.txt','stderr.txt']:
    p=guarded(root/(label+'.'+suffix))
    if p.is_file():rows.append((label+'.'+suffix,read(p)))
  payload[f'stdmap092-failed-green{index:03}.tar.xz']=encoded(rows)
 red=P/'stdlib092-model-red003';rows=[(n,read(red/n)) for n in ['plan.json','result.json','project/StdMapModel092.lean','lean-red.command.json','lean-red.stdout.txt','lean-red.stderr.txt']];payload['stdmap092-actual-model-red.tar.xz']=encoded(rows)
 phase=P/'allocation-phase64-source001';payload['stdmap092-phase64-controls.tar.xz']=encoded([(n,read(phase/n)) for n in ['phase64_continuation.py','test_allocation_phase64.py','run-before.py','run-after.py','red.stdout.txt','red.stderr.txt','green.stdout.txt','green.stderr.txt']])
 exports=[]
 for n in ['proof/check/export-roots/stdout.txt','proof/check/wrong-root-proof.jsonl']:
  raw=read(work/n);exports.append(dict(path=str(work/n),bytes=len(raw),sha256=sha(raw),retained_complete_private=True))
 assessment=dict(format='core038.stdmap092-assessment.v1',closures=closures,native_tests=6,all_four_existing_tool_translations_failed=True,private_model_roots=3,selected_declarations=proof['export_policy']['declaration_count'],exports=exports,candidate_module_scope='Actual pinned Core.Iter source private candidate only. Six runtime companions replace the staged module; seven stale Lake receipts excluded;3593explicit proof inputs. Original3600-entry library separately pinned/unchanged. No whole-library rebuild.',universe_scope='Self and item retain independent universes; callback state/output of map share Self universe. All three roots use Type0. Full universe/ABI/native refinement unestablished.',registry_scope='Core.Iter imported dependency descriptors, not full Aeneas registry or binary adoption.',whole_orchestration_unit_qualification='incomplete',native_baseline=q['files_manifest'],production_source_changed=False,whole_product_complete=False);payload['stdmap092-assessment.json']=(json.dumps(assessment,indent=2)+'\n').encode()
 total=sum(len(b) for b in payload.values());u,f=observe(g);growth=dict(cache_growth=4*1024**2,temporary_growth=0,evidence_growth=total+16384,data_growth=total+16384);admit(g.limits,u,f,**growth)
 plan=dict(format='core038.research-packet092.v1',source_before_sha256={n:sha(b) for n,b in captured.items()},usage=u,free=f,projection=growth,payloads=[dict(path=n,bytes=len(b),sha256=sha(b)) for n,b in payload.items()],whole_product_complete=False);guarded(S/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');sync_retained([S/'plan.json'],[S])
 for n,b in payload.items():
  with guarded(E/n).open('xb') as out:out.write(b)
  assert read(E/n)==b
 for n,b in captured.items():assert read(F/'inputs'/n)==b
 verify(R,E,q['files_manifest']);sync_retained([E/n for n in payload],[E]);guarded(S/'result.json').write_text(json.dumps(dict(files=len(payload),public_bytes=total,source_unchanged=True,whole_product_complete=False),indent=2)+'\n');print(json.dumps(dict(files=len(payload),public_bytes=total,source_unchanged=True)))
if __name__=='__main__':main()
