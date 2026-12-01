"""Bind the retained diagnostic, reviewed corrections and restored published source."""
import hashlib,json,re,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from source_manifest import verify
from endpoint_baseline import executable_digest
from phase_profile_logic import require_closed
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(read(guarded(p)))
def ref(path):
 raw=read(guarded(F/path));return {'path':path,'bytes':len(raw),'sha256':sha(raw)}
quality=load(E/'current-native-quality-014.json');verify(R,E,quality['files_manifest'])
for app in quality['compiled_applications']:assert executable_digest(Path(app['path']))==app['sha256']
plan=load(F/'inputs/phase-profile-001.json');assert executable_digest(P/'endpoint-projects'/plan['baseline_project']/'endpoint.exe')==plan['baseline_binary_sha256']
sources=load(E/'phase-profile-sources-001/index.json');negative={'allocation-phase20-red':1,'phase-profile-controls-red001':1,'phase-profile-controls-red002':1};checks=[]
for item in sources['runs']:
 name=item['run'];rr=read(guarded(E/name/'receipt.json'));r=json.loads(rr);aa=read(guarded(E/(name+'-source-after.json')));a=json.loads(aa);require_closed(r,a,{negative.get(name,0)})
 stderr=read(guarded(E/name/'stderr.txt')).decode()
 checks.append({'run':name,'receipt_sha256':sha(rr),'source_after_sha256':sha(aa),'native_source_manifest':a['manifest'],'exit_code':r['exit_code'],'wall_ns':r['wall_ns'],'python_test_counts':[int(v) for v in re.findall(r'Ran (\d+) tests in ',stderr)]})
assert set(negative)<={v['run'] for v in checks}
restored=load(E/'phase-profile-source-restored-001.json');assert restored['all_native_inputs_match_published'] and restored['published_source_manifest']==quality['files_manifest']
cost=load(E/'phase-profile-cost-001.json');assert cost['all_nontiming_files_identical'] and cost['both_actual_restarts_exact_without_append'] and len(cost['exact_nontiming_files'])==18
io=load(E/'phase-profile-io-001/index.json');assert io['all_nontiming_originals_identical'] and io['restart_result']['no_append'] and io['exact_original_files']==18
replay=load(E/'phase-profile-tested-replay-001.json');assert replay['raw_trace_replays_exactly'] and replay['source_inverse_frame_rechecked'] and replay['executed_controller_versions_retained']
groups=io['sync_groups'];measured=[v for v in groups if v['role']!='other'];assert sum(v['calls'] for v in measured)==12
elapsed=sum(v['complete_ns'] for v in io['native_result']['samples']);sync_ns=sum(v['reported_wall_ns'] for v in measured)
result={'format':'core038.native-phase-cost-investigation.v1','source_git_parent':plan['native_parent'],'checks':checks,
 'normal_native_quality':ref('evidence/current-native-quality-014.json'),'normal_native_source_manifest':quality['files_manifest'],'all_native_and_declared_normal_applications_still_match_published':True,
 'plan':ref('inputs/phase-profile-001.json'),'io_plan':ref('inputs/phase-profile-io-001.json'),'allocation':ref('inputs/allocation-phase20.json'),
 'source_variant':ref('evidence/phase-profile-source-001.json'),'source_restoration':ref('evidence/phase-profile-source-restored-001.json'),
 'cost':ref('evidence/phase-profile-cost-001.json'),'io':ref('evidence/phase-profile-io-001/index.json'),'pilots':ref('evidence/phase-profile-pilot-001/manifest.json'),
 'source_retention':ref('evidence/phase-profile-sources-001/index.json'),'tested_replay':ref('evidence/phase-profile-tested-replay-001.json'),
 'reviews':ref('evidence/phase-profile-review-001.md'),'executed_controller_versions':ref('evidence/phase-profile-controller-sources-001/index.json'),
 'observations':{'operations':2,'inclusive_native_stage_average_ms':{'prepare':82.436343/2,'commit':270.407905/2,'delivery':78.619356/2},'traced_sync_groups':groups,'measured_sync_calls':sum(v['calls'] for v in measured),'measured_sync_reported_wall_ns':sync_ns,'traced_endpoint_sum_ns':elapsed,'reported_sync_fraction_of_same_traced_endpoint_sum':sync_ns/elapsed},
 'failed_control_outcomes':{'allocation-phase20-red':'Unknown phase20 selector; six controls, three failures and two errors before selector implementation.','phase-profile-controls-red001':'Missing new pure-helper module, import/API failure before unit execution.','phase-profile-controls-red002':'Genuine filename-order nondeterminism: thirteen tests, twelve passes and one failure before sorting fix.'},
 'scope':'Cost diagnosis, not a product optimization. Eight native files were temporarily instrumented and exactly restored before measurements; complete normal native source and declared normal applications remain identical to published037. Two observations only; inclusive native wall areas overlap, trace durations include overhead and do not give CPU time, causal savings, lower bounds or product quantiles. All18 originals and actual restarts match in both comparisons. Review findings corrected with13 positive/refusal tests and independently replayed original data; original results/controller versions remain unchanged. No barrier, format, identity, trust or finality changes. Complete native/P1-P8/Safety, all-language comparisons, full original-eight/performance/lifecycle and independent release remain open; goal active10/37.',
 'controller_sha256':sha(read(guarded(Path(__file__)))),'whole_product_complete':False}
p=guarded(E/'phase-profile-001.json');assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'runs':len(checks),'native_restored':True,'exact_original_files':18,'measured_sync_calls':12,'measured_sync_average_ms_per_operation':sync_ns/2/1000000,'whole_product_complete':False}))
