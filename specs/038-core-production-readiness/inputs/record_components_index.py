"""Bind closed component observations without treating them as endpoint performance."""
import hashlib,json,math,statistics,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from source_manifest import verify
from endpoint_baseline import executable_digest
from phase_profile_logic import require_closed
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(read(guarded(p)))
def ref(p):
 raw=read(guarded(F/p));return {'path':p,'bytes':len(raw),'sha256':sha(raw)}
quality=load(E/'current-native-quality-014.json');verify(R,E,quality['files_manifest'])
for app in quality['compiled_applications']:assert executable_digest(Path(app['path']))==app['sha256']
checks=[]
for name in ['record-components-red001','record-components-complete001','record-components-retain001']:
 rr=read(guarded(E/name/'receipt.json'));r=json.loads(rr);aa=read(guarded(E/(name+'-source-after.json')));a=json.loads(aa)
 require_closed(r,a,{1 if name=='record-components-red001' else 0})
 assert a['manifest']['sha256']==quality['files_manifest']['sha256']
 checks.append({'run':name,'receipt_sha256':sha(rr),'source_after_sha256':sha(aa),'native_source_manifest':a['manifest'],'exit_code':r['exit_code'],'wall_ns':r['wall_ns']})
result=load(P/'record-components-complete001/result.json');plan=load(F/'inputs/record-components-001.json')
assert result['plan_sha256']==sha(read(guarded(F/'inputs/record-components-001.json')))
assert result['controller_sha256']==sha(read(guarded(F/'inputs/record_components.py')))
assert len(result['libraries'])==49
for row in result['libraries']:assert executable_digest(Path(row['path']))==row['sha256']
stats={}
for name,values in result['durations_ns'].items():
 assert len(values)==plan['samples']==128 and all(type(v) is int and v>0 for v in values)
 ordered=sorted(values);stats[name]={'median_ns':statistics.median(values),'rank95_ns':ordered[math.ceil(len(values)*.95)-1],'minimum_ns':ordered[0],'maximum_ns':ordered[-1]}
assert set(stats)==set(plan['operations'])
assert b'5 passed; 0 failed' in read(guarded(P/'record-components-complete001/checks.stdout.txt'))
assert b'record_component_subject.rs' in read(guarded(P/'record-components-red001/compile-checks.exe.stderr.txt'))
archive=load(E/'record-components-pilot-001/manifest.json')
out={'format':'core038.record-components-investigation.v1','checks':checks,'plan':ref('inputs/record-components-001.json'),'native_quality':ref('evidence/current-native-quality-014.json'),'native_source_manifest':quality['files_manifest'],'native_source_bytes_retained_by':ref('evidence/phase-profile-sources-001/index.json'),'archive':ref('evidence/record-components-pilot-001/manifest.json'),'cleanup':ref('evidence/cleanup116-manifest.json'),'component_statistics':stats,'fixture_bytes':plan['fixture']['bytes'],'fixture_position':10,'checks_passed':5,'test_first_red':'Missing subject module before fixture decoder implementation; API failure, not a semantic native defect.','scope':plan['scope'],'interpretation':'One clone/drop or warm journal record read is approximately1ms. Full equality is approximately0.13ms. These single-record component measurements do not identify their aggregate endpoint contribution or justify a shared-storage API. Direct record.hash() includes complete candidate reconstruction outside Store document_scope/candidate_memo; its approximately21ms median is not established Session hashing cost. The profiled library adds timing overhead. No product implementation/endpoint/native-proof/SLO/release result follows.','controller_sha256':sha(read(guarded(Path(__file__)))),'whole_product_complete':False}
p=guarded(E/'record-components-001.json');assert not p.exists();p.write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'component_operations':len(stats),'samples_each':128,'checks_passed':5,'native_source_unchanged':True,'archive_bytes':archive['archive_bytes'],'whole_product_complete':False}))
