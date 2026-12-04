"""Prepare private publication metadata from the exact closed derived index."""
import gzip,hashlib,json,os,resource,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check,GateRunner37
from run import select_allocation,select_profile
from publication076 import git,index_digest
from retention_io068 import sync_retained
from guarded_storage078 import observe,admit
resource.setrlimit(resource.RLIMIT_CPU,(120,120));resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
assert not guarded(P/'active-tree.json').exists();allocation_check(select_allocation(F,'phase52'))
assert git(['rev-parse','HEAD']).decode().strip()=='7bf7100d0373376ed91cb6c25377b5ff827eb6de'
original=guarded(Path(git(['rev-parse','--git-path','index']).decode().strip()));source=guarded(P/'metadata-publication077001/index');checksum=index_digest(original);assert index_digest(source)==checksum
s=source.lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1 and s.st_size<=40*1024**2
stage=guarded(P/'metadata-publication078001');stage.mkdir(mode=0o700);temporary_root=guarded(P/'tmp/index-publication078001');temporary_root.mkdir(mode=0o700);backup=guarded(temporary_root/'original-index.gz')
with original.open('rb') as input_stream:opaque=input_stream.read(40*1024**2+1)
assert len(opaque)<=40*1024**2 and hashlib.sha256(opaque).hexdigest()==checksum
encoded=gzip.compress(opaque,compresslevel=1,mtime=0);del opaque
profile,profile_sha=select_profile(F,'data-reserve3824');gate=GateRunner37(profile_path=profile,expected_sha=profile_sha,allocation_path=select_allocation(F,'phase52'))
gate.control_paths=(F,R/'docs/production.md',R/'scripts/check-boundary.sh',R/'scripts/tests/test_check_boundary.sh',R/'crates/behavior-cli/src/lib.rs',R/'crates/behavior-cli/tests/cli_delivery.rs')
usage,free=observe(gate);admit(gate.limits,usage,free,cache_growth=65536,temporary_growth=len(encoded)+65536);limits=gate.profile['limits']
# Account for the new compressed copy while the raw derived cache is still in tmp,
# then for moving the whole raw derived cache into cache. Metadata has64KiB reserve.
assert usage['temporary']+len(encoded)+65536<=limits['temporary_bytes']
assert usage['cache']+s.st_size+65536<=limits['cache_bytes']
with os.fdopen(os.open(backup,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'wb') as output:
 output.write(encoded);output.flush();os.fsync(output.fileno())
h=hashlib.sha256();size=0
with gzip.open(backup,'rb') as stream:
 for block in iter(lambda:stream.read(65536),b''):
  size+=len(block);assert size<=40*1024**2;h.update(block)
assert (size,h.hexdigest())==(s.st_size,checksum) and index_digest(source)==index_digest(original)==checksum
ready=guarded(stage/'index');assert not ready.exists() and source.stat().st_dev==stage.stat().st_dev
plan=dict(prospective_roles=dict(observed=usage,encoded_backup_bytes=len(encoded),raw_cache_move_bytes=s.st_size,metadata_reserve_bytes=65536),original_index=str(original),original_index_sha256=checksum,original_index_bytes=size,backup=str(backup),old_derived_index=str(source),prepared_index=str(ready),derived_metadata=dict(mode=stat.S_IMODE(s.st_mode),uid=s.st_uid,gid=s.st_gid,mtime_ns=s.st_mtime_ns,atime_ns=s.st_atime_ns),restoration='The closed derived077 raw path is moved into a private metadata workspace for reuse. Before historical raw consumers restore its entire original bytes from the complete private backup and verify hash/metadata. All original backup paths remain untouched; never publish opaque contents.')
private=guarded(stage/'plan.json');private.write_text(json.dumps(plan,indent=2)+'\n');controller=guarded(stage/'controller.py');controller.write_bytes(read(Path(__file__)));sync_retained([private,controller,backup],[stage,stage.parent,temporary_root,temporary_root.parent])
assert source.lstat().st_ino==s.st_ino and index_digest(source)==index_digest(original)==checksum
source.rename(ready);sync_retained([ready],[source.parent,stage]);assert index_digest(ready)==index_digest(original)==checksum
print(json.dumps(dict(prepared=True,raw_index_bytes=size,real_index_unchanged=True,complete_private_backup_verified=True,opaque_contents_published=False)))
