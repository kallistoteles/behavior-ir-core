"""Bind actual native completion, independent assessment and retained failures."""
import hashlib,json,re,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from source_manifest import verify
from endpoint_baseline import executable_digest
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(read(guarded(p)))
def ref(p):
 raw=read(guarded(F/p));return {'path':p,'bytes':len(raw),'sha256':sha(raw)}
quality=load(E/'current-native-quality-015.json');verify(R,E,quality['files_manifest'])
assert quality['canonical_gate_passed'] and quality['completed_gate_count']==13
assert quality['rust_test_pass_occurrences']==1983 and quality['rust_test_failed_occurrences']==0 and quality['python_tests']==42
for app in quality['compiled_applications']:assert executable_digest(Path(app['path']))==app['sha256']
sources=load(E/'boundary-coverage-sources-001/index.json');assert len(sources['runs'])==14
negative={'boundary-coverage-red001':(101,None),'boundary-coverage-inventory-red001':(None,'ArtifactGrowthLimit'),'evidence160-red001':(1,None),'boundary-coverage-inventory-red002':(1,None),'canonical-033':(-9,'WallLimit')}
checks=[]
for item in sources['runs']:
 n=item['run'];rr=read(guarded(E/n/'receipt.json'));r=json.loads(rr);aa=read(guarded(E/(n+'-source-after.json')));a=json.loads(aa)
 assert (r['exit_code'],r['stop_reason'])==negative.get(n,(0,None))
 assert r['tree_empty'] and r['group_empty'] and not r['leftovers_killed'] and a['source_unchanged']
 checks.append({'run':n,'exit_code':r['exit_code'],'stop_reason':r['stop_reason'],'wall_ns':r['wall_ns'],'receipt_sha256':sha(rr),'source_after_sha256':sha(aa),'native_source_manifest':a['manifest']})
assert set(negative)<={v['run'] for v in checks}
assert b'8 passed; 0 failed' in read(guarded(E/'boundary-coverage-green001/stdout.txt'))
assert b'22 passed; 0 failed' in read(guarded(E/'session-fork-green001/stdout.txt'))
red=read(guarded(E/'boundary-coverage-red001/stdout.txt'));assert b'every publication boundary needs a real process exit' in red and b'before-staging' in red
assert load(E/'boundary-coverage-source-001/index.json')['entire_production_prefix_identical']
assert load(E/'session-fork-source-001/index.json')['entire_preexisting_test_file_is_exact_prefix']
bootstrap=load(P/'allocation-phase21-red/result.json');assert bootstrap['exit_code']==1 and bootstrap['cpu_workers']==1 and bootstrap['address_space_bytes']==8*1024**3
assert bootstrap['target_run_sha256']==sha(read(guarded(P/'allocation-phase21-red/run.py')))
assert b'Ran 6 tests' in read(guarded(P/'allocation-phase21-red/stderr.txt')) and b'UnknownAllocationPhase' in read(guarded(P/'allocation-phase21-red/stderr.txt'))
assert len(re.findall(r'^- \[x\] T\d+',read(guarded(F/'tasks.md')).decode(),re.M))==15
artifact=load(E/'boundary-coverage-pilot-001/manifest.json');assert len(artifact['entries'])==44 and len(artifact['members'])==33
for name in ['allocation-phase21-green','evidence160-green001']:
 text=read(guarded(E/name/'stderr.txt')).decode();assert ('Ran 6 tests' if name.startswith('allocation') else 'Ran 4 tests') in text and '\nOK\n' in text
result={'format':'core038.publication-boundary-and-protocol-result.v1','source_git_parent':'173531336ee0c76f17d00c1d6bc63cfa2f38e527','checks':checks,'native_quality':ref('evidence/current-native-quality-015.json'),'native_source_manifest':quality['files_manifest'],'journal_source_frame':ref('evidence/boundary-coverage-source-001/index.json'),'session_source_frame':ref('evidence/session-fork-source-001/index.json'),'source_retention':ref('evidence/boundary-coverage-sources-001/index.json'),'archive':ref('evidence/boundary-coverage-pilot-001/manifest.json'),'review':ref('evidence/boundary-coverage-review-001.md'),'task_assessment':ref('evidence/native-task-audit-001.json'),'journal_tests':8,'actual_process_exit_cases':72,'session_tests':22,'completed_native_tasks':['T019','T023','T024','T026','T027'],'total_checked_tasks':15,'total_tasks':37,'resource_amendment':ref('inputs/resource-amendment-006.json'),'allocation':ref('inputs/allocation-phase21.json'),'bootstrap_control':bootstrap,'cleanup':[ref('evidence/cleanup117-manifest.json'),ref('evidence/cleanup118-manifest.json')],'failed_outcomes':{'boundary-coverage-red001':'Genuine missing-before-staging coverage assertion.','boundary-coverage-inventory-red001':'ArtifactGrowthLimit before child start; not a semantic inventory result.','evidence160-red001':'Four controls, two failures/two errors: missing prospective profile selector.','boundary-coverage-inventory-red002':'Actual stale inventory rejection.','canonical-033':'Incomplete2400-second WallLimit,1039 reported passes, no reported test failures; not a full pass.','allocation-phase21-red':'Separate bounded lightweight old-selector probe, six controls with3 failures/2 errors; not a supervised native run.'},'scope':'Test-only native changes: journal production prefix byte-identical; every old Session test byte preserved as prefix. Current full unchanged13-stage canonical gate passes with1983 Rust and42 Python checks, all1627 native inputs and actual process closure rechecked. Independent review supports five literal native implementation/test task closures, separate from open source-bound P1-P8/Safety, all-language comparisons, full eight-observation/performance/lifecycle and independent release. No runtime, public API, event/history/command identity, trust, finality, main merge or deployment change. Earlier failures and actual scopes remain unchanged.','controller_sha256':sha(read(guarded(Path(__file__)))),'whole_product_complete':False}
p=guarded(E/'boundary-coverage-001.json');assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'closed_supervised_runs':len(checks),'native_tasks_completed':result['completed_native_tasks'],'checked_tasks':15,'native_quality_passed':True,'archive_bytes':artifact['archive_bytes'],'whole_product_complete':False}))
