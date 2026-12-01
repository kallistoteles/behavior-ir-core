"""Bind exact originals and inclusive phase observations from two diagnostic operations."""
import hashlib,json,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from source_manifest import verify
from endpoint_compare import compare
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(read(guarded(p)))
plan=load(F/'inputs/phase-profile-001.json');quality=load(F/plan['published_quality']);verify(R,E,quality['files_manifest'])
checks=[]
for name in ['phase-profile-base-cell001','phase-profile-candidate-cell001','phase-profile-base-restart001','phase-profile-candidate-restart001']:
 rr=read(guarded(E/name/'receipt.json'));r=json.loads(rr);aa=read(guarded(E/(name+'-source-after.json')));a=json.loads(aa)
 assert r['exit_code']==0 and r['stop_reason'] is None and r['tree_empty'] and r['group_empty'] and not r['leftovers_killed'] and a['source_unchanged']
 checks.append({'run':name,'receipt_sha256':sha(rr),'source_after_sha256':sha(aa),'wall_ns':r['wall_ns']})
out=guarded(P/'phase-profile-runs001');values=[]
for label in ['base','profile']:
 run=load(out/(label+'-run.result.json'));restart=load(out/(label+'-restart.result.json'))
 assert run['plan_sha256']==restart['plan_sha256']==sha(read(guarded(F/'inputs/phase-profile-001.json')))
 assert run['native_result']['final_history']==restart['native_result']['history']
 assert restart['native_result']['exact_original_response'] and restart['native_result']['no_append']
 assert run['case']==plan['case'] and run['command']['runtime_native_source_manifest']==quality['files_manifest']
 values.append(run)
assert values[0]['binary_sha256']!=values[1]['binary_sha256'] and values[0]['native_result']['final_history']==values[1]['native_result']['final_history']
rows=compare(Path(values[0]['root']),Path(values[1]['root']))
subjects=[load(P/'endpoint-projects'/name/'subject.json') for name in [plan['baseline_project'],plan['instrumented_project']]]
assert all(subjects[0][k]==subjects[1][k] for k in ['sources','native_tools','hardware','release_environment','plan_sha256'])
phases=[]
for stage in ['prepare','commit','delivery']:
 source=sorted([v for v in values[1]['trace_rows'] if v['stage']==stage],key=lambda v:v['wall_ns'],reverse=True)
 phases.append({'stage':stage,'inclusive_areas':[dict(v,per_operation_average_ms=v['wall_ns']/plan['case']['samples']/1000000) for v in source]})
result={'format':'core038.native-phase-profile-comparison.v1','checks':checks,'plan_sha256':sha(read(guarded(F/'inputs/phase-profile-001.json'))),'binary_sha256':[v['binary_sha256'] for v in values],
 'compiled_native_source_manifests':[v['command']['compiled_native_source_manifest'] for v in values],'runtime_native_source_manifest':quality['files_manifest'],
 'exact_nontiming_files':rows,'all_nontiming_files_identical':True,'both_actual_restarts_exact_without_append':True,
 'inclusive_profile':phases,'all_trace_rows':values[1]['trace_rows'],'raw_endpoint_observations':{v['label']:v['native_result']['samples'] for v in values},
 'source_restoration':{'path':'evidence/phase-profile-source-restored-001.json','sha256':sha(read(guarded(E/'phase-profile-source-restored-001.json')))},
 'scope':plan['interpretation'],'controller_sha256':sha(read(guarded(Path(__file__)))),'whole_product_complete':False}
p=guarded(E/'phase-profile-cost-001.json');assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'identical_nontiming_files':len(rows),'both_restarts_exact_without_append':True,'native_source_restored':True,'whole_product_complete':False}))
