"""Compare all frozen originals; report a failed latency hypothesis without widening claims."""
import hashlib,json,math,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from endpoint_compare import compare
from endpoint_baseline import executable_digest
sha=lambda b:hashlib.sha256(b).hexdigest()
checks=[]
for name in ['constructed-history-base-cell001','constructed-history-base-restart001','constructed-history-candidate-cell001','constructed-history-candidate-restart001']:
 raw=read(guarded(E/name/'receipt.json'));r=json.loads(raw);araw=read(guarded(E/(name+'-source-after.json')));a=json.loads(araw)
 assert r['exit_code']==0 and r['stop_reason'] is None and r['tree_empty'] and r['group_empty'] and not r['leftovers_killed'] and a['source_unchanged']
 checks.append({'run':name,'receipt_sha256':sha(raw),'source_after_sha256':sha(araw),'wall_ns':r['wall_ns'],'direct_waited':r['direct_waited']})
values=[];binaries=[]
for name in ['endpoint037base','endpoint037memo']:
 project=guarded(P/'endpoint-projects'/name);build=json.loads(read(guarded(project/'build-result.json')))
 assert executable_digest(project/'endpoint.exe')==build['binary_sha256']
 binaries.append({'project':name,'sha256':build['binary_sha256'],'bytes':build['binary_bytes']})
 native=json.loads(read(guarded(project/'cell-n256-h8.result.json')))['native_result']
 restart=json.loads(read(guarded(project/'restart-n256-h8.result.json')))['native_result']
 assert restart['exact_original_response'] and restart['no_append'] and restart['history']==native['final_history']
 assert native['sample_count']==128 and native['warmup']==8
 values.append(native)
assert binaries[0]['sha256']!=binaries[1]['sha256']
for key in ['population','initial_history','sample_count','warmup','final_history','behavior_version']:
 assert values[0][key]==values[1][key],key
left=guarded(P/'tmp/endpoint-endpoint037base-n256-h8');right=guarded(P/'tmp/endpoint-endpoint037memo-n256-h8')
rows=compare(left,right)
def timings(n):
 samples=n['samples'];index=math.ceil(len(samples)*.5)-1
 return {'p50_ns':n['p50_ns'],'p95_ns':n['p95_ns'],
 'component_medians_not_additive':{k:sorted(row[k] for row in samples)[index] for k in ['decode_ns','prepare_ns','commit_with_recovery_ns','delivery_ns']}}
reuse_raw=read(guarded(P/'endpoint-projects/endpoint037base/reused-build.json'))
reuse=json.loads(reuse_raw);assert reuse['binary_sha256']==binaries[0]['sha256']
result={'baseline_reused_build':{'sha256':sha(reuse_raw),'provenance':reuse},'format':'core038.constructed-history-cost-comparison.v1','plan_sha256':sha(read(guarded(F/'inputs/constructed-history-pilot.json'))),
 'checks':checks,'binaries':binaries,'exact_nontiming_files':rows,'all_nontiming_files_identical':True,
 'baseline':timings(values[0]),'candidate':timings(values[1]),
 'p50_relative_change':values[1]['p50_ns']/values[0]['p50_ns']-1,
 'p95_relative_change':values[1]['p95_ns']/values[0]['p95_ns']-1,
 'outcome':('observed_diagnostic_latency_reduction' if values[1]['p50_ns']<values[0]['p50_ns'] and values[1]['p95_ns']<values[0]['p95_ns'] else 'work_reduced_latency_gain_not_demonstrated'),
 'scope':'One diagnostic cell, separately timed fresh cohorts,128 samples each. Baseline explicitly reuses the exact closed published036 executable; candidate is freshly compiled from changed source, with a different digest. Actual work controls observe zero repeated hashes instead of one legacy/three v2 for fresh post-commit identities. Quantile changes are reported as observations, not causal regression/gain or general p95/SLO. All exact originals and independent no-append restarts match. Full original-eight/externalSafety/native/release and the100ms target remain open.',
 'controller_sha256':sha(read(guarded(Path(__file__)))),'whole_product_complete':False}
p=guarded(E/'constructed-history-cost-001.json');assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'identical_files':len(rows),'different_binaries':True,'baseline':result['baseline'],'candidate':result['candidate'],'outcome':result['outcome'],'whole_product_complete':False}))
