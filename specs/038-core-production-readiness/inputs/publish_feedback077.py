"""Publish the already round-tripped diagnosis transport without replacing source evidence."""
import gzip,hashlib,json,os,resource,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from run import select_allocation
from source_manifest import verify
from retention_io068 import sync_retained
resource.setrlimit(resource.RLIMIT_CPU,(120,120));resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
assert not guarded(P/'active-tree.json').exists();allocation_check(select_allocation(F,'phase52'))
sha=lambda raw:hashlib.sha256(raw).hexdigest();stage=guarded(P/'feedback-retention077001');manifest=json.loads(read(stage/'manifest.json'));index=json.loads(read(stage/'index.json'))
assert (len(read(stage/'inputs.tar.xz')),sha(read(stage/'inputs.tar.xz')))==(index['archive_bytes'],index['archive_sha256'])
assert sha(read(stage/'manifest.json.gz'))==index['manifest_gzip_sha256'] and gzip.decompress(read(stage/'manifest.json.gz'))==read(stage/'manifest.json')
for row in manifest['files']:
 path=Path(row['source']);assert not any(p in ['parameters.bin','compression_prover_key.bin','core.mir'] for p in path.parts)
 raw=read(guarded(path));assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
verify(R,E,manifest['native_source_manifest'])
files=['inputs.tar.xz','manifest.json.gz','index.json'];target=guarded(E/'commit-diagnosis-077');assert not target.exists()
v=os.statvfs(E);required=sum(((len(read(stage/n))+v.f_frsize-1)//v.f_frsize)*v.f_frsize for n in files)+32768
assert v.f_bavail*v.f_frsize-required>=4009754624
target.mkdir(mode=0o755)
for name in files:
 with guarded(target/name).open('xb') as output:output.write(read(stage/name))
 assert read(target/name)==read(stage/name)
sync_retained([target/name for name in files],[target,E]);print(json.dumps(index))
