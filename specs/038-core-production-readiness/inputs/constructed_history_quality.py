"""Derive current native quality only from the closed unchanged canonical gate."""
import hashlib,json,re,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from source_manifest import verify
from endpoint_baseline import executable_digest
sha=lambda b:hashlib.sha256(b).hexdigest()
run='canonical-032'
rraw=read(guarded(E/run/'receipt.json'));r=json.loads(rraw)
araw=read(guarded(E/(run+'-source-after.json')));a=json.loads(araw)
sraw=read(guarded(E/(run+'-subject.json')));s=json.loads(sraw)
assert r['exit_code']==0 and r['stop_reason'] is None and r['tree_empty'] and r['group_empty'] and not r['leftovers_killed']
assert a['source_unchanged'] and a['manifest']=={k:v for k,v in s['files_manifest'].items() if k!='root_id'}
verify(R,E,s['files_manifest'])
refs=json.loads(read(guarded(E/s['files_manifest']['path'])))
stdout=read(guarded(E/run/'stdout.txt')).decode();stderr=read(guarded(E/run/'stderr.txt')).decode()
stages=re.findall(r'^gates: (.+)$',stderr,re.M)
expected=['cargo fmt','clippy','cargo test','prepared state work','incremental validation work','cargo build','determinism check','boundary','public surface','external consumer','workflows','terms','script tests','OK']
assert stages==expected
groups=re.findall(r'test result: (\w+)\. (\d+) passed; (\d+) failed; (\d+) ignored',stdout)
assert groups and all(g[0]=='ok' and int(g[2])==0 for g in groups)
python=[{'tests':int(n),'reported_seconds':float(t)} for n,t in re.findall(r'Ran (\d+) tests in ([0-9.]+)s',stderr)]
applications=[]
for p in [P/'target/debug/behavior',P/'target/consumer/debug/examples/durable_commands']:
 p=guarded(p);applications.append({'path':str(p),'bytes':p.stat().st_size,'sha256':executable_digest(p)})
result={'format':'core038.current-native-quality.v1','run':run,'source_git_parent':s['git_commit'],
 'canonical_gate_passed':True,'receipt_sha256':sha(rraw),'subject_sha256':sha(sraw),'source_after_sha256':sha(araw),
 'files_manifest':s['files_manifest'],'native_input_files_rechecked':len(refs),'stages':stages,'completed_gate_count':13,
 'rust_test_pass_occurrences':sum(int(g[1]) for g in groups),'rust_test_failed_occurrences':sum(int(g[2]) for g in groups),
 'preexisting_ignored_occurrences':sum(int(g[3]) for g in groups),'test_result_groups':len(groups),
 'python_tests':sum(v['tests'] for v in python),'python_suites':python,'wall_ns':r['wall_ns'],
 'profile_sha256':s['profile_sha256'],'argv':s['argv'],
 'compiled_applications':applications,'native_input_changes_since_canonical031':['crates/behavior-store/src/store.rs','crates/behavior-store/tests/history_identity_reuse.rs'],
 'scope':'Complete unchanged thirteen-stage native suite for retaining an initial complete action-event successful hash through the existing pure-result memo. Complete Store source frame apart from one call/two comments, fresh backend reads, error order, authority, publication and existing memo bodies remain unchanged. Separate feature-enabled history suite has10 passes, including exact expected identities and fresh reads at3positions in both formats with zero repeated hashes instead of one legacy/three v2. Fresh128-sample diagnostic cohorts observe218.257/241.428ms baseline and190.184/223.361ms candidate p50/p95. Historical baseline build reuse is explicit; actual binaries differ. All420 non-timing originals and independent no-append restarts match. No causal gain or general SLO inference;100ms target remains unmet. QA opt1, assertions/overflow checks. Complete native inputs rechecked after full process closure without killed leftovers. Complete native/P1-P8/Safety, all-language comparisons, full performance/lifecycle and independent release remain open.',
 'whole_product_complete':False}
p=guarded(E/'current-native-quality-014.json');assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ['rust_test_pass_occurrences','rust_test_failed_occurrences','native_input_files_rechecked','python_tests','wall_ns','whole_product_complete']}))
