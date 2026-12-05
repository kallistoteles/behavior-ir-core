"""Capture complete source/diagnostic bytes with explicit proof limits."""
import difflib,hashlib,json,os,resource,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');S=P/'packet089-source001'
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
 assert not guarded(P/'active-tree.json').exists()
 guarded(S).mkdir(mode=0o700,exist_ok=False)
 names=['record_packet089.py','research_packet089.py','test_research_packet089.py']
 captured={name:read(F/'inputs'/name) for name in names}
 for name,raw in captured.items():guarded(S/name).write_bytes(raw)
 guarded(S/'source-before.json').write_text(json.dumps({name:sha(raw) for name,raw in captured.items()})+'\n')
 sync_retained([S/name for name in names]+[S/'source-before.json'],[S])
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 for which,bound in [(resource.RLIMIT_AS,1024**3),(resource.RLIMIT_CPU,180),(resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,8*1024**2)]:resource.setrlimit(which,(bound,bound))
 allocation=select_allocation(F,'phase61');allocation_check(allocation)
 profile,digest=select_profile(F,'data-reserve3824');gate=GateRunner37(profile_path=profile,expected_sha=digest,allocation_path=allocation);gate.control_paths=(F,)
 quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
 subjects=[];bodies=[];sources=[];patch=[];payload={};results=[]
 specs=[('088','admission088adapter001','adapter088-native001',693,1242,'literal_parts FnOnce signature Unimplemented; prior String::as_str failure absent.'),('089','admission089callbacks001','callback089-native001',692,1241,'str::trim_end_matches signature Unimplemented at exact.rs269; prior literal_parts FnOnce failure absent.')]
 for label,root,native,local_count,functions,remaining in specs:
  run='admission'+label+'-stream001';W=P/'typing-extractions'/('admission'+label+'stream001');C=P/'source-candidates'/root
  for name,code in [(native,0),(run,1)]:require_closed(json.loads(read(E/name/'receipt.json')),json.loads(read(E/(name+'-source-after.json'))),{code})
  raw_subject=read(C/'candidate-subject.json');subject=json.loads(raw_subject);subjects.append((label+'/candidate-subject.json',raw_subject))
  for row in subject['files']:assert sha(read(C/row['path']))==row['candidate_sha256']
  body=read(W/'body-closure.json');d=json.loads(body);assert d['local_body_counts']=={'Structured':local_count} and d['counts']['fun_decls']==functions and len(d['source_files'])==18 and d['find_declaration_names']==[]
  bodies.append((label+'/body-closure.json',body))
  for row in d['source_files']:assert sha(read(C/row['path']))==row['sha256']
  for relative in subject['changed_from_parent']:
   data=read(C/relative);old=read(Path(subject['parent_source_root'])/relative)
   sources.append((label+'/'+relative,data));patch.extend(difflib.unified_diff(old.decode().splitlines(True),data.decode().splitlines(True),fromfile='parent-'+label+'/'+relative,tofile='candidate-'+label+'/'+relative))
  nr=read(P/native/'result.json');nd=json.loads(nr);assert nd['cases']==202 and nd['admitted']==97 and nd['rejected']==105 and nd['complete_original_stream_equal'] is True
  assert read(P/native/'core-library.stderr.txt')==b''
  payload['native-admission-'+label+'.json']=nr
  for stream in ['stdout','stderr']:payload['admission'+label+'-aeneas.'+stream+'.txt']=read(W/('aeneas.'+stream+'.txt'))
  result=json.loads(read(W/'result.json'));assert result['aeneas_exit_code']==2 and result['charon_succeeded'] and result['inspection_succeeded']
  assert not list(guarded(W/'generated').iterdir())
  result.update(run=run,counts=d['counts'],local_body_counts=d['local_body_counts'],source_file_count=18,find_declarations=0,prepasses_completed=functions,remaining_failure=remaining,generated_lean_files=0,compiler_warning_bytes=0,production_source_changed=False,native_baseline=quality['files_manifest'],source_correspondence='unestablished',canonical_candidate_quality='not_run',whole_orchestration_unit_qualification='incomplete',complete_private_ir=json.loads(read(W/'artifact.json')),body_packet=dict(path='admission088089-body-closures.tar.xz',member=label+'/body-closure.json',bytes=len(body),sha256=sha(body)),candidate_subject_packet=dict(path='candidate088089-subjects.tar.xz',member=label+'/candidate-subject.json',bytes=len(raw_subject),sha256=sha(raw_subject)),qualification='Complete native finite comparisons and actual extraction/inspection succeed; retained Aeneas2 failure, no Lean/kernel/source/compiler/library theorem or product acceptance. All source/IR bytes and original failed statuses retained. New packet control tests do not qualify the entire orchestration.')
  results.append((label,result))
 for name,rows in [('candidate088089-subjects.tar.xz',subjects),('admission088089-body-closures.tar.xz',bodies),('candidate088089-source-complete.tar.xz',sources)]:
  encoded=bundle(rows);assert verify_bundle(encoded,rows)==len(rows);payload[name]=encoded
 payload['candidate088089-changes.patch']=''.join(patch).encode()
 source_archive=dict(path='candidate088089-source-complete.tar.xz',bytes=len(payload['candidate088089-source-complete.tar.xz']),sha256=sha(payload['candidate088089-source-complete.tar.xz']),members=[dict(path=name,bytes=len(raw),sha256=sha(raw)) for name,raw in sources])
 for label,result in results:
  result['complete_candidate_source_archive']=source_archive
  payload['complete-admission-'+label+'.json']=(json.dumps(result,indent=2)+'\n').encode()
 payload['recorder-sharing087003.json']=read(P/'recorder-sharing087003/result.json')
 payload['publication087-first-commit-reservation.json']=read(P/'research-publication087001/first-commit-failure.json')
 usage,free=observe(gate);total=sum(len(raw) for raw in payload.values());growth=dict(cache_growth=4*1024**2,temporary_growth=0,evidence_growth=total+16384,data_growth=total+16384);admit(gate.limits,usage,free,**growth)
 plan=dict(format='core038.research-packet089.v1',source_before_sha256={name:sha(raw) for name,raw in captured.items()},usage=usage,free=free,projection=growth,payloads=[dict(path=name,bytes=len(raw),sha256=sha(raw)) for name,raw in payload.items()],whole_orchestration_unit_qualification='incomplete',whole_product_complete=False)
 guarded(S/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');sync_retained([S/'plan.json'],[S])
 for name,raw in payload.items():
  with guarded(E/name).open('xb') as output:output.write(raw)
  assert read(E/name)==raw
 for name,raw in captured.items():assert read(F/'inputs'/name)==raw
 verify(R,E,quality['files_manifest']);sync_retained([E/name for name in payload],[E])
 guarded(S/'result.json').write_text(json.dumps(dict(files=len(payload),public_bytes=total,all_complete_bytes_preserved=True,source_unchanged=True,whole_product_complete=False),indent=2)+'\n')
 print(json.dumps(dict(files=len(payload),public_bytes=total,source_archive_bytes=len(payload['candidate088089-source-complete.tar.xz']),complete_subject_bundle_bytes=len(payload['candidate088089-subjects.tar.xz']),production_source_changed=False)))
if __name__=='__main__':main()
