"""Fresh actual Rust encoding mutation: omit expression metadata in admission's JSON view."""
import hashlib,json,os,resource,stat,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from source_manifest import verify
from shared_source084 import share
from retention_io068 import sync_retained
sha=lambda raw:hashlib.sha256(raw).hexdigest()

def main():
 assert not guarded(P/'active-tree.json').exists()
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 for key,ceiling in [(resource.RLIMIT_AS,1024**3),(resource.RLIMIT_CPU,180),(resource.RLIMIT_CORE,0)]:resource.setrlimit(key,(ceiling,ceiling))
 allocation=select_allocation(F,'phase60');allocation_check(allocation)
 profile,digest=select_profile(F,'data-reserve3824');gate=GateRunner37(profile_path=profile,expected_sha=digest,allocation_path=allocation);gate.control_paths=(F,)
 usage,free=observe(gate);growth=dict(cache_growth=4*1024**2,temporary_growth=0,evidence_growth=16*1024,data_growth=16*1024);admit(gate.limits,usage,free,**growth)
 quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
 parent=guarded(P/'source-candidates/admission086json001');target=guarded(P/'source-candidates/admission086jsonmutant001');stage=guarded(P/'json086-mutant-source001')
 stage.mkdir(mode=0o700,exist_ok=False);target.mkdir(mode=0o700,exist_ok=False)
 guarded(stage/'controller.py').write_bytes(read(Path(__file__)));guarded(stage/'preflight.json').write_text(json.dumps(dict(usage=usage,free=free,projection=growth))+'\n')
 subject_raw=read(parent/'candidate-subject.json');subject=json.loads(subject_raw);assert subject['native_baseline']==quality['files_manifest']
 wire='crates/behavior-core/src/wire.rs';before=read(parent/wire).decode();start=before.index('    fn expr(source: &WExpr) -> J {');end=before.index('\n    fn ',start+1)
 region=before[start:end];needle='("loc", serde_json::to_value(loc)?),';assert region.count(needle)==1
 changed=region.replace(needle,'("loc", Value::Null),',1);after=before[:start]+changed+before[end:]
 assert after.startswith(read(P/'source-candidates/admission085clones001'/wire).decode())
 rows=[]
 for row in subject['files']:
  relative=row['path'];source=guarded(parent/relative);raw=read(source);assert sha(raw)==row['candidate_sha256']
  output=guarded(target/relative);output.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
  if relative==wire:
   data=after.encode()
   with output.open('xb') as stream:stream.write(data)
   output.chmod(stat.S_IMODE(source.stat().st_mode))
  else:
   data=raw;share(source,output,row['candidate_sha256'])
  rows.append(dict(path=relative,original_sha256=row['original_sha256'],parent_sha256=sha(raw),candidate_sha256=sha(data),shared_immutable_inode=relative!=wire))
 packet=dict(format='core038.private-admission-json086-mutant.v1',native_baseline=subject['native_baseline'],source_root=str(target),parent_source_root=str(parent),parent_subject_sha256=sha(subject_raw),files=rows,
  changed_from_parent=[wire],mutation='Expression loc becomes JSON Null in the new admission value. Public Serialize source stays unchanged; focused exact-value checks must reject this actual compiled source.',
  source_correspondence='unestablished',whole_product_complete=False)
 raw=(json.dumps(packet,separators=(',',':'))+'\n').encode();guarded(target/'candidate-subject.json').write_bytes(raw);guarded(stage/'subject.json').write_bytes(raw)
 guarded(stage/'wire-before.rs').write_text(before);guarded(stage/'wire-mutant.rs').write_text(after);guarded(stage/'parent-subject.json').write_bytes(subject_raw)
 for row in rows:
  assert sha(read(parent/row['path']))==row['parent_sha256'] and sha(read(target/row['path']))==row['candidate_sha256']
 verify(R,E,quality['files_manifest']);sync_retained([stage/'controller.py',stage/'subject.json',stage/'wire-before.rs',stage/'wire-mutant.rs',stage/'parent-subject.json',target/'candidate-subject.json'],[stage,target])
 print(json.dumps(dict(candidate=str(target),changed_source=wire,files=len(rows),control_acceptance='not_run')))
if __name__=='__main__':main()
