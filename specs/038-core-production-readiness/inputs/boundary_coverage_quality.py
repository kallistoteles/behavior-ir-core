"""Derive current native quality only from the closed unchanged canonical gate."""
import hashlib,json,re,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from source_manifest import verify
from endpoint_baseline import executable_digest
sha=lambda b:hashlib.sha256(b).hexdigest()
run='canonical-034'
rraw=read(guarded(E/run/'receipt.json'));r=json.loads(rraw)
araw=read(guarded(E/(run+'-source-after.json')));a=json.loads(araw)
sraw=read(guarded(E/(run+'-subject.json')));s=json.loads(sraw)
assert r['exit_code']==0 and r['stop_reason'] is None and r['tree_empty'] and r['group_empty'] and not r['leftovers_killed']
assert a['source_unchanged'] and a['manifest']=={k:v for k,v in s['files_manifest'].items() if k!='root_id'}
verify(R,E,s['files_manifest'])
refs=json.loads(read(guarded(E/s['files_manifest']['path'])))

baseline=json.loads(read(guarded(E/'current-native-quality-014.json')))
oldrefs=json.loads(read(guarded(E/baseline['files_manifest']['path'])))
assert {v['path'] for v in refs}=={v['path'] for v in oldrefs}
previous={v['path']:v for v in oldrefs}
changed=sorted(v['path'] for v in refs if v!=previous[v['path']])
assert changed==['crates/behavior-store/src/journal.rs','crates/behavior-store/tests/session_protocol.rs']
journal=read(guarded(R/changed[0]));before=read(guarded(E/'boundary-coverage-source-001/before.rs'));green=read(guarded(E/'boundary-coverage-source-001/green.rs'))
assert journal==green and journal.split(b'\nmod tests {')[0]==before.split(b'\nmod tests {')[0]
oldtests=read(guarded(E/'session-fork-source-001/before.rs'));newtests=read(guarded(E/'session-fork-source-001/after.rs'))
assert read(guarded(R/changed[1]))==newtests and newtests.startswith(oldtests)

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
 'compiled_applications':applications,'native_input_changes_since_canonical032':['crates/behavior-store/src/journal.rs','crates/behavior-store/tests/session_protocol.rs'],
 'scope':'Complete unchanged thirteen-stage native suite after test-only declared publication-boundary coverage and a genuine valid-branch Session characterization. Runtime implementation is unchanged: the complete journal production prefix is byte-identical and the entire old Session test file remains an exact prefix. All nine existing publication hooks are exercised in72 actual exit86 schedules across creation/action/migration/support paths. Separate current journal8-test and Session22-test suites pass. Complete native inputs are rechecked after actual tree/group closure without killed leftovers. QA opt1 with assertions/overflow checks. Native test/adapter tasks are assessed separately from still-open P1-P8/Safety, all-language comparisons, full operation/lifecycle costs and independent release. No new endpoint/SLO or production-ready result is claimed.',
 'whole_product_complete':False}
p=guarded(E/'current-native-quality-015.json');assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ['rust_test_pass_occurrences','rust_test_failed_occurrences','native_input_files_rechecked','python_tests','wall_ns','whole_product_complete']}))

