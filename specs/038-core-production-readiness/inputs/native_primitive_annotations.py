"""Frame analysis-only selection annotations over exact published production source."""
import hashlib,json,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
sha=lambda raw:hashlib.sha256(raw).hexdigest()
run='native-primitive-attributes-red001'
require_closed(json.loads(read(guarded(E/run/'receipt.json'))),json.loads(read(guarded(E/(run+'-source-after.json')))),{1})
assert b'MissingActualPrimitiveBodies'in read(guarded(E/run/'stderr.txt'))
folder=guarded(E/'native-primitive-annotations-source-001');folder.mkdir(mode=0o700,exist_ok=False)
patches=[
 ('Cargo.toml',[('[workspace.lints.clippy]',"[workspace.lints.rust]\nunexpected_cfgs = { level = \"warn\", check-cfg = ['cfg(core038_analysis)'] }\n\n[workspace.lints.clippy]")]),
 ('crates/behavior-core/src/lib.rs',[('#![forbid(unsafe_code)]','#![forbid(unsafe_code)]\n#![cfg_attr(core038_analysis, feature(register_tool))]\n#![cfg_attr(core038_analysis, register_tool(verify))]')]),
 ('crates/behavior-core/src/semantic/types.rs',[
  ('impl Prim {\n    pub fn is_numeric(self) -> bool {','impl Prim {\n    #[cfg_attr(core038_analysis, verify::start_from)]\n    pub fn is_numeric(self) -> bool {'),
  ('impl NominalInfo {\n    pub fn has(&self, op: u8) -> bool {','impl NominalInfo {\n    #[cfg_attr(core038_analysis, verify::start_from)]\n    pub fn has(&self, op: u8) -> bool {')])]
rows=[];values=[]
for index,(relative,changes)in enumerate(patches):
 path=guarded(R/relative);before=read(path)
 assert before==subprocess.check_output(['git','show','12df6d8a8fca1400328574edc6a1d78fd95919c1:'+relative],cwd=R)
 after=before.decode()
 for old,new in changes:assert after.count(old)==1;after=after.replace(old,new,1)
 inverse=after
 for old,new in reversed(changes):inverse=inverse.replace(new,old,1)
 assert inverse.encode()==before
 for label,raw in [('before',before),('after',after.encode())]:guarded(folder/(str(index)+'-'+label+'.txt')).write_bytes(raw)
 rows.append({'path':relative,'before_sha256':sha(before),'after_sha256':sha(after.encode()),'before_file':str(index)+'-before.txt','after_file':str(index)+'-after.txt','patches':[{'before':old,'after':new}for old,new in changes]})
 values.append((path,before,after.encode()))
frame={'format':'core038.analysis-only-primitive-selection-frame.v1','files':rows,'scope':'Only source-root selection attributes, conditional tool registration and explicit cfg lint declaration. Exact inverse reproduces every original byte. No computation/signature/field/public API change; native quality and actual-source correspondence must be revalidated.'}
guarded(folder/'frame.json').write_text(json.dumps(frame,indent=2)+'\n')
for path,before,after in values:assert read(path)==before;path.write_bytes(after)
plan=guarded(F/'inputs/native-primitive-attributes-001.json');before=read(plan);data=json.loads(before);owner=read(guarded(R/data['owner']['path']));data['owner'].update(bytes=len(owner),sha256=sha(owner));after=(json.dumps(data,indent=2)+'\n').encode()
guarded(folder/'plan-before.json').write_bytes(before);guarded(folder/'plan-after.json').write_bytes(after);plan.write_bytes(after)
print(json.dumps({'files':len(rows),'inverse_frame_checked':True,'computation_bodies_unchanged':True}))
