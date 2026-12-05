"""Preserve complete090 source and bounded Iterator diagnostics; no proof acceptance."""
import difflib,hashlib,json,os,resource,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');S=P/'packet090-source001'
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
 assert not guarded(P/'active-tree.json').exists()
 guarded(S).mkdir(mode=0o700,exist_ok=False)
 names=['record_packet090.py','research_packet089.py','test_research_packet089.py']
 captured={n:read(F/'inputs'/n) for n in names}
 for n,b in captured.items():guarded(S/n).write_bytes(b)
 guarded(S/'source-before.json').write_text(json.dumps({n:sha(b) for n,b in captured.items()})+'\n')
 sync_retained([S/n for n in names]+[S/'source-before.json'],[S])
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 for kind,bound in [(resource.RLIMIT_AS,1024**3),(resource.RLIMIT_CPU,180),(resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,8*1024**2)]:resource.setrlimit(kind,(bound,bound))
 a=select_allocation(F,'phase62');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
 quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
 closures=[]
 for name,code in [('trim090-unit-red001',0),('trim090-unit-green001',0),('trim090-native001',0),('admission090-stream001',1),('iterator090-diagnostic001',0),('iterator091-repro001',0),('iterator091-matrix001',0)]:
  rr=read(E/name/'receipt.json');aa=read(E/(name+'-source-after.json'));require_closed(json.loads(rr),json.loads(aa),{code});closures.append(dict(run=name,worker_exit=code,receipt_sha256=sha(rr),source_after_sha256=sha(aa)))
 C=P/'source-candidates/admission090zeros001';W=P/'typing-extractions/admission090stream001';payload={}
 sr=read(C/'candidate-subject.json');subject=json.loads(sr)
 for row in subject['files']:assert sha(read(C/row['path']))==row['candidate_sha256']
 assert sha(sr)=='3f7c5ffe3b08af784056d64a38a93b1a0576745fcfef0fd99308c66059282e90'
 sources=[];patch=[]
 for relative in subject['changed_from_parent']:
  old=read(Path(subject['parent_source_root'])/relative);new=read(C/relative);sources.append((relative,new));patch.extend(difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),fromfile='parent089/'+relative,tofile='candidate090/'+relative))
 assert len(sources)==2
 payload['candidate090-source-complete.tar.xz']=encoded(sources);payload['candidate090-subject.tar.xz']=encoded([('candidate-subject.json',sr)])
 payload['candidate090-changes.patch']=''.join(patch).encode()
 body=read(W/'body-closure.json');bd=json.loads(body);assert bd['local_body_counts']=={'Structured':694} and bd['counts']['fun_decls']==1240 and len(bd['source_files'])==18 and bd['find_declaration_names']==[]
 payload['admission090-body-closure.tar.xz']=encoded([('body-closure.json',body)])
 nr=read(P/'trim090-native001/result.json');nd=json.loads(nr);assert nd['cases']==202 and nd['admitted']==97 and nd['rejected']==105 and nd['complete_original_stream_equal'] is True
 assert read(P/'trim090-native001/core-library.stderr.txt')==b'';payload['native-admission-090.json']=nr
 focus=[]
 for label in ['red','green']:
  root=P/('trim090-unit-'+label+'001')
  for name in ['result.json','plan.json','build.command.json','build.stdout.txt','build.stderr.txt']+(['checks.command.json','checks.stdout.txt','checks.stderr.txt'] if label=='green' else []):focus.append((label+'/'+name,read(root/name)))
 payload['numeric090-focused-checks.tar.xz']=encoded(focus)
 result=json.loads(read(W/'result.json'));assert result['aeneas_exit_code']==2 and result['charon_succeeded'] and result['inspection_succeeded'] and not list(guarded(W/'generated').iterdir())
 result.update(counts=bd['counts'],local_body_counts=bd['local_body_counts'],source_file_count=18,complete_private_ir=json.loads(read(W/'artifact.json')),candidate_subject_sha256=sha(sr),source_correspondence='unestablished',canonical_candidate_quality='not_run',generated_lean_files=0,whole_orchestration_unit_qualification='incomplete',production_source_changed=False,native_baseline=quality['files_manifest'],remaining_failure='Aeneas internal sanity check on nonempty flattened associated-type constraints; standalone cloned reproduces it. No assertion bypass or tool/IR edit.')
 payload['complete-admission-090.json']=(json.dumps(result,indent=2)+'\n').encode()
 for stream in ['stdout','stderr']:payload['admission090-aeneas.'+stream+'.txt']=read(W/('aeneas.'+stream+'.txt'))
 diagnostic=read(P/'iterator090-diagnostic001/result.json');trait=json.loads(diagnostic)['trait'];methods=[m['skip_binder']['name'] for m in trait['methods'] if m]
 constrained=[m['skip_binder']['name'] for m in trait['methods'] if m and m['params']['trait_type_constraints']];assert len(methods)==13 and constrained==['cloned']
 payload['iterator090-trait-diagnostic.tar.xz']=encoded([('result.json',diagnostic)])
 toolroot=P/'iterator090-toolsource001';idx=read(toolroot/'index.json');index=json.loads(idx)
 rows=[('index.json',idx)]
 for row in index['files']:
  raw=read(toolroot/row['path']);assert (len(raw),sha(raw))==(row['bytes'],row['sha256']);rows.append((row['path'],raw))
 payload['iterator090-tool-sources.tar.xz']=encoded(rows)
 repro=P/'typing-extractions/iterator091repro001';payload['iterator091-repro-result.json']=read(repro/'result.json')
 rows=[('src/lib.rs',read(repro/'src/lib.rs')),('plan.json',read(repro/'plan.json'))]
 for label in ['cloned','mapped']:
  for name in ['charon.command.json','charon.stdout.txt','charon.stderr.txt','aeneas.command.json','aeneas.stdout.txt','aeneas.stderr.txt','iterator091.llbc']:rows.append((label+'/'+name,read(repro/label/name)))
 payload['iterator091-repro-complete.tar.xz']=encoded(rows)
 matrix=P/'typing-extractions/iterator091matrix001';mr=read(matrix/'result.json');md=json.loads(mr);assert len(md['rows'])==15
 passed=[r['name'] for r in md['rows'] if r['aeneas_exit_code']==0];assert passed==['next','enumerate','all','any','step_by','take']
 failed=[r['name'] for r in md['rows'] if r['aeneas_exit_code']!=0];assert failed==['chain','zip','map','filter','filter_map','skip','collect','rev','cloned']
 payload['iterator091-matrix-result.json']=mr
 payload['iterator091-matrix-source.tar.xz']=encoded([('src/lib.rs',read(matrix/'src/lib.rs')),('plan.json',read(matrix/'plan.json'))])
 for group in range(3):
  rows=[]
  for item in md['rows'][group*5:(group+1)*5]:
   for name in ['charon.command.json','charon.stdout.txt','charon.stderr.txt','aeneas.command.json','aeneas.stdout.txt','aeneas.stderr.txt']:rows.append((item['name']+'/'+name,read(matrix/item['name']/name)))
  payload['iterator091-matrix-streams-'+str(group+1)+'.tar.xz']=encoded(rows)
 rows=[]
 for item in md['rows']:
  for name in item['generated_names']:
   assert '/' not in name and name.endswith(('.lean','.json'));rows.append((item['name']+'/'+name,read(matrix/item['name']/'generated'/name)))
 payload['iterator091-generated-complete.tar.xz']=encoded(rows)
 assessment=dict(format='core038.iterator090091-assessment.v1',closures=closures,core_methods=methods,core_constrained_methods=constrained,standalone_methods=15,translation_exit0=passed,translation_exit2=failed,core_retained_methods_translation_exit0=[n for n in methods if n in passed],source_correspondence='unestablished',lean_kernel_check='not_run',external_templates_must_be_resolved=True,latest_two_source_files_equal=index['latest_symbolic_and_iter_bytes_equal'],latest_commit=index['latest_inspected_commit'],whole_orchestration_unit_qualification='incomplete',setup_capture_scope='New standalone prepare controllers captured their own/helper bytes after allocation/storage preflight and before crate creation. No failed preflight observed; this does not establish capture before every failure-prone setup. The packet builder captures before its own setup.',whole_product_complete=False)
 payload['iterator090091-assessment.json']=(json.dumps(assessment,indent=2)+'\n').encode()
 total=sum(len(b) for b in payload.values());u,f=observe(g);growth=dict(cache_growth=4*1024**2,temporary_growth=0,evidence_growth=total+16384,data_growth=total+16384);admit(g.limits,u,f,**growth)
 plan=dict(format='core038.research-packet090.v1',source_before_sha256={n:sha(b) for n,b in captured.items()},usage=u,free=f,projection=growth,payloads=[dict(path=n,bytes=len(b),sha256=sha(b)) for n,b in payload.items()],whole_product_complete=False)
 guarded(S/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');sync_retained([S/'plan.json'],[S])
 for n,b in payload.items():
  with guarded(E/n).open('xb') as out:out.write(b)
  assert read(E/n)==b
 for n,b in captured.items():assert read(F/'inputs'/n)==b
 verify(R,E,quality['files_manifest']);sync_retained([E/n for n in payload],[E])
 guarded(S/'result.json').write_text(json.dumps(dict(files=len(payload),public_bytes=total,source_unchanged=True,whole_product_complete=False),indent=2)+'\n');print(json.dumps(dict(files=len(payload),public_bytes=total,source_unchanged=True)))
if __name__=='__main__':main()
