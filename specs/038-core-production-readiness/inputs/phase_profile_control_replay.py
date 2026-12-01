"""Recheck retained raw observations with tested logic; preserve original result indices."""
import hashlib,json,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import parse_io_trace,ordered_payload_index,check_inverse_frame
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(read(guarded(p)))
io_raw=read(guarded(E/'phase-profile-io-001/index.json'));io=json.loads(io_raw);root=Path('/var/tmp/behavior-ir-core036-v2/w039/tmp/endpoint-phase-profile-io-n256-h8')
syncs,renames,groups=parse_io_trace(read(guarded(E/'phase-profile-io-001/syscalls.txt')).decode(),root,8)
assert syncs==io['syncs'] and renames==io['renames'] and groups==io['sync_groups']
payloads={}
for v in io['unique_files']:
 raw=read(guarded(E/'phase-profile-io-001'/v['path']));assert len(raw)==v['bytes'] and sha(raw)==v['sha256'];payloads[v['path']]=raw
ordered=ordered_payload_index(payloads);assert ordered==ordered_payload_index(dict(reversed(list(payloads.items()))))
variant=load(E/'phase-profile-source-001.json');archive=load(E/'phase-profile-pilot-001/manifest.json')
originals={};values={}
for row in variant['files']:
 base=Path('/var/tmp/behavior-ir-core036-v2/w039/phase-profile-source001');originals[row['path']]=read(guarded(base/row['before']['snapshot']));values[row['path']]=read(guarded(base/row['after']['snapshot']))
 assert len(originals[row['path']])==row['before']['bytes'] and sha(originals[row['path']])==row['before']['sha256']
 assert len(values[row['path']])==row['after']['bytes'] and sha(values[row['path']])==row['after']['sha256']
check_inverse_frame(originals,values,variant['patches'],'crates/behavior-core/src/canonical.rs',b'\n'+read(guarded(F/'inputs/phase_profile_probe.rs')))
old_sources=E/'phase-profile-controller-sources-001'
assert sha(read(guarded(old_sources/'phase_profile_source.py')))==variant['controller_sha256']
assert sha(read(guarded(old_sources/'phase_profile_source.py')))==load(E/'phase-profile-source-restored-001.json')['controller_sha256']
assert sha(read(guarded(old_sources/'phase_profile_io.py')))==io['controller_sha256']
result={'format':'core038.phase-profile-tested-replay.v1','original_io_index_sha256':sha(io_raw),'original_indices_preserved':True,'raw_trace_replays_exactly':True,'source_inverse_frame_rechecked':True,'executed_controller_versions_retained':True,'deterministic_unique_files':ordered,'logic_sha256':sha(read(guarded(F/'inputs/phase_profile_logic.py'))),'controller_sha256':sha(read(guarded(Path(__file__)))),'scope':'Tested deterministic filename projection and strict refusal logic; original raw observations and noncanonical directory iteration remain historical outcomes with exact original controller bytes. No native product or timing result changes.','whole_product_complete':False}
p=guarded(E/'phase-profile-tested-replay-001.json');assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'raw_trace_replays_exactly':True,'inverse_frame_rechecked':True,'unique_files_sorted':len(ordered),'original_controller_versions_retained':True}))
