"""Reuse a closed exact baseline executable with explicit historical source binding."""
import hashlib,json,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from endpoint_baseline import checked,executable_digest
sha=lambda b:hashlib.sha256(b).hexdigest()
plan=json.loads(read(guarded(F/'inputs/constructed-history-pilot.json')))
quality=json.loads(read(guarded(E/'current-native-quality-013.json')))
assert 'evidence/'+quality['files_manifest']['path']==plan['baseline_source_manifest']
closures=[]
for name in ['canonical-031','publication-check-once-build001','publication-check-retain001']:
 rr=read(guarded(E/name/'receipt.json'));r=json.loads(rr);aa=read(guarded(E/(name+'-source-after.json')));a=json.loads(aa)
 assert r['exit_code']==0 and r['stop_reason'] is None and r['tree_empty'] and r['group_empty'] and not r['leftovers_killed'] and a['source_unchanged']
 closures.append({'run':name,'receipt_sha256':sha(rr),'source_after_sha256':sha(aa)})
subject=json.loads(read(guarded(E/'publication-check-once-build001-subject.json')))
assert subject['files_manifest']==quality['files_manifest']
source,_=checked(plan['baseline_reused_build']);build=json.loads(read(guarded(source/'build-result.json')))
assert build['binary_sha256']==plan['baseline_binary_sha256'] and executable_digest(source/'endpoint.exe')==build['binary_sha256']
out=guarded(P/'endpoint-projects'/plan['baseline_project']);out.mkdir(mode=0o700,exist_ok=False);guarded(out/'src').mkdir(mode=0o700)
copied=[]
for rel in ['Cargo.toml','Cargo.lock','src/main.rs','src/ld8.rs','subject.json','build-result.json']:
 raw=read(guarded(source/rel));guarded(out/rel).write_bytes(raw);copied.append({'path':rel,'bytes':len(raw),'sha256':sha(raw)})
assert executable_digest(source/'endpoint.exe',out/'endpoint.exe')==build['binary_sha256'];guarded(out/'endpoint.exe').chmod(0o700)
provenance={'format':'core038.reused-endpoint-build.v1','original_project':str(source),'original_build_run':'publication-check-once-build001','native_source_manifest':quality['files_manifest'],
 'binary_sha256':build['binary_sha256'],'closures':closures,'copied_inputs':copied,'plan_sha256':sha(read(guarded(F/'inputs/constructed-history-pilot.json'))),
 'controller_sha256':sha(read(guarded(Path(__file__)))),'scope':'Exact historical published036 executable and original project inputs; no fresh baseline compilation. The original build logs and complete retained source archive remain authoritative. New cell/restart labels will refer to fresh runs only.','whole_product_complete':False}
guarded(out/'reused-build.json').write_text(json.dumps(provenance,indent=2)+'\n');checked(plan['baseline_project'])
print(json.dumps({'project':plan['baseline_project'],'historical_build_reused':True,'binary_sha256':build['binary_sha256']}))
