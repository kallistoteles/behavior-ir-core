"""Derive/check native quality from the complete closed canonical037 only."""
import hashlib,json,re,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from source_manifest import verify
from phase_profile_logic import require_closed
from endpoint_baseline import executable_digest
sha=lambda x:hashlib.sha256(x).hexdigest()
mode=sys.argv[1];assert mode in ['write','check']
def load(p):return json.loads(read(guarded(p)))
run='canonical-037'
rraw=read(E/run/'receipt.json');r=json.loads(rraw)
araw=read(E/(run+'-source-after.json'));a=json.loads(araw)
sraw=read(E/(run+'-subject.json'));s=json.loads(sraw)
require_closed(r,a,{0})
assert sha(sraw)==r['source_subject_ref']['sha256']and len(sraw)==r['source_subject_ref']['bytes']
assert a['manifest']=={k:v for k,v in s['files_manifest'].items()if k!='root_id'}
assert s['argv']==[str(R/'scripts/gates.sh')]
refs=verify(R,E,s['files_manifest'])
baseline=load(E/'current-native-quality-015.json');previous={row['path']:row for row in load(E/baseline['files_manifest']['path'])}
assert set(previous)=={row['path']for row in refs}
changed=sorted(row['path']for row in refs if row!=previous[row['path']])
assert changed==['Cargo.toml','crates/behavior-core/src/lib.rs','crates/behavior-core/src/semantic/types.rs']
values={path:read(guarded(R/path))for path in changed};frames=[]
for folder in ['native-primitive-annotations-source-002','native-primitive-annotations-source-001']:
 base=guarded(E/folder);raw=read(base/'frame.json');frame=json.loads(raw)
 frames.append({'path':str((base/'frame.json').relative_to(R)),'bytes':len(raw),'sha256':sha(raw)})
 for row in frame['files']:
  before=read(base/row['before_file']);after=read(base/row['after_file']);path=row['path']
  assert sha(before)==row['before_sha256']and sha(after)==row['after_sha256']and values[path]==after
  inverse=after
  for patch in reversed(row['patches']):
   old,new=patch['before'].encode(),patch['after'].encode();assert inverse.count(new)==1
   inverse=inverse.replace(new,old,1)
  assert inverse==before;values[path]=inverse
for path,raw in values.items():assert (len(raw),sha(raw))==(previous[path]['bytes'],previous[path]['sha256'])
out_raw=read(E/run/'stdout.txt');err_raw=read(E/run/'stderr.txt')
assert sha(out_raw)==r['stdout_sha256']and sha(err_raw)==r['stderr_sha256']
stdout,stderr=out_raw.decode(),err_raw.decode()
stages=re.findall(r'^gates: (.+)$',stderr,re.M)
expected=['cargo fmt','clippy','cargo test','prepared state work','incremental validation work','cargo build','determinism check','boundary','public surface','external consumer','workflows','terms','script tests','OK']
assert stages==expected
groups=re.findall(r'test result: (\w+)\. (\d+) passed; (\d+) failed; (\d+) ignored',stdout)
assert groups and all(g[0]=='ok'and int(g[2])==0 for g in groups)
python=[{'tests':int(n),'reported_seconds':float(t)}for n,t in re.findall(r'Ran (\d+) tests in ([0-9.]+)s',stderr)]
assert sum(int(g[1])for g in groups)==baseline['rust_test_pass_occurrences']==1983
assert len(groups)==baseline['test_result_groups']==255
assert sum(int(g[3])for g in groups)==baseline['preexisting_ignored_occurrences']==34
assert [row['tests']for row in python]==[11,31]
assert 'check-public-surface: OK (150 items)'in stdout
applications=[]
for path in [P/'target/debug/behavior',P/'target/consumer/debug/examples/durable_commands']:
 path=guarded(path);applications.append({'path':str(path),'bytes':path.stat().st_size,'sha256':executable_digest(path)})
probe=load(F/'inputs/native-primitive-native-001.json')
for row in probe['libraries']:
 raw=read(guarded(Path(row['path'])));assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
result={'format':'core038.current-native-quality.v1','run':run,'source_git_parent':s['git_commit'],'canonical_gate_passed':True,'receipt_sha256':sha(rraw),'subject_sha256':sha(sraw),'source_after_sha256':sha(araw),'files_manifest':s['files_manifest'],'native_input_files_rechecked':len(refs),'stages':stages,'completed_gate_count':13,'rust_test_pass_occurrences':1983,'rust_test_failed_occurrences':0,'preexisting_ignored_occurrences':34,'test_result_groups':255,'python_tests':42,'python_suites':python,'wall_ns':r['wall_ns'],'profile_sha256':s['profile_sha256'],'argv':s['argv'],'compiled_applications':applications,'native_probe_libraries_rechecked':probe['libraries'],'public_surface_items':150,'native_input_changes_since_canonical034':changed,'analysis_annotation_frames':frames,'derivation_controller_sha256':sha(read(guarded(Path(__file__)))),'scope':'Complete unchanged thirteen-stage native suite after three analysis-only annotation/configuration input changes. Exact inverse of both source frames reproduces every old byte and all other native source inputs are unchanged. Function bodies, signatures, fields and public API are unchanged. Actual complete native inputs, output digests and process closure are checked; no killed leftovers. QA opt1 with assertions/overflow checks. Native primitive probe library identities still match after the successful current-source build. Canonical035 and036 remain WallLimit failures, including036 despite1983 Rust and42 Python passes; no final success was inferred. The prior endpoint benchmark remains historical. This closes current native canonical validation only; complete native/compiler/carrier correspondence, P1-P8/Safety, all-language comparisons, full performance/lifecycle and independent release remain required.','whole_product_complete':False}
path=guarded(E/'current-native-quality-016.json')
if mode=='write':assert not path.exists();path.write_text(json.dumps(result,indent=2)+'\n')
else:assert load(path)==result
print(json.dumps({k:result[k]for k in ['run','completed_gate_count','rust_test_pass_occurrences','rust_test_failed_occurrences','python_tests','native_input_files_rechecked','wall_ns','whole_product_complete']}))
