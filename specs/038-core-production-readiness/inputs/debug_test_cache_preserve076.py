"""Retain complete closed debug test caches using the existing temporary budget."""
import gzip,hashlib,io,json,os,re,resource,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from run import select_allocation
from source_manifest import verify
from endpoint_baseline import executable_digest
from retention_io068 import sync_retained
resource.setrlimit(resource.RLIMIT_CPU,(240,240));resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
assert not guarded(P/'active-tree.json').exists();allocation_check(select_allocation(F,'phase50'))
sha=lambda raw:hashlib.sha256(raw).hexdigest()
stage=guarded(P/'tmp/closed-debug-test-cache076001');final=guarded(P/'closed-debug-test-cache076001');assert not final.exists();stage.mkdir(mode=0o700)
captured=guarded(stage/'controller.py');captured.write_bytes(read(Path(__file__)));sync_retained([captured],[stage,stage.parent])
receipt=read(E/'borrowed076-candidate-build001/receipt.json');after=read(E/'borrowed076-candidate-build001-source-after.json');r,a=json.loads(receipt),json.loads(after)
assert r['exit_code']==-9 and r['stop_reason']=='CacheGrowthLimit' and r['tree_empty'] and r['group_empty'] and not r['leftovers_killed'] and a['source_unchanged']
quality=json.loads(read(E/'current-native-quality-021.json'));assert quality['canonical_gate_passed'] and len(verify(R,E,quality['files_manifest']))==1631
preserved=quality['compiled_applications']+quality['protected_library_after']
for row in preserved:
 path=guarded(Path(row['path']));assert path.stat().st_size==row['bytes'] and executable_digest(path)==row['sha256']
root=guarded(P/'target/debug/deps');groups={}
for entry in sorted(os.scandir(root),key=lambda entry:entry.name):
 if entry.name in {'parameters.bin','compression_prover_key.bin','core.mir'}:continue
 # Only extensionless Rust executable names. Protected rlib/rmeta and all
 # sources/archives/SDKs/frozen endpoints are excluded before classification.
 if not re.fullmatch('[A-Za-z0-9_-]+-[0-9a-f]{16}',entry.name):continue
 s=entry.stat(follow_symlinks=False)
 if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or not s.st_mode&0o111 or not 256*1024<=s.st_size<=32*1024**2:continue
 groups.setdefault((s.st_dev,s.st_ino),[]).append((Path(entry.path),s))
candidates=[aliases for aliases in groups.values() if len(aliases)==aliases[0][1].st_nlink]
candidates.sort(key=lambda aliases:(-aliases[0][1].st_size,str(aliases[0][0])))
selected=[];total=0
for aliases in candidates:
 amount=aliases[0][1].st_size*len(aliases)
 if len(selected)>=1024 or total+amount>192*1024**2:continue
 raw=read(guarded(aliases[0][0]));assert raw.startswith(b'\x7fELF')
 rows=[]
 for path,s in aliases:
  assert read(guarded(path))==raw
  rows.append(dict(path=str(path.relative_to(P)),mode=stat.S_IMODE(s.st_mode),uid=s.st_uid,gid=s.st_gid,mtime_ns=s.st_mtime_ns,atime_ns=s.st_atime_ns))
 selected.append(dict(bytes=len(raw),sha256=sha(raw),device=aliases[0][1].st_dev,inode=aliases[0][1].st_ino,aliases=rows,gzip_path=str(final/(str(len(selected))+'.gz')),staging_gzip_path=str(stage/(str(len(selected))+'.gz'))));total+=amount
assert selected and total<=192*1024**2 and stage.stat().st_dev==final.parent.stat().st_dev
assert not ({row['path'] for group in selected for row in group['aliases']} & {str(Path(row['path']).relative_to(P)) for row in preserved})
plan=dict(format='core038.closed-debug-test-cache076.v1',groups=selected,temporary_holding_root=str(stage),retained_root=str(final),controller_sha256=sha(read(Path(__file__))),closure_receipt_sha256=sha(receipt),closure_source_after_sha256=sha(after),closed_producer_exit_code=-9,closed_producer_stop_reason='CacheGrowthLimit',native_quality='evidence/current-native-quality-021.json',limits=dict(cpu_seconds=240,address_space_bytes=512*1024**2,raw_file_bytes=32*1024**2,all_alias_raw_cohort_bytes=192*1024**2,encoded_temporary_bytes=194*1024**2,groups=1024),scope='Only complete closed owned extensionless debug executable inode groups under target/debug/deps. Exact current applications, protected3c libraries, all release caches, frozen private executables, SDKs/sources/proofs/archives and protected artifacts remain. Release build failure supplies physical lease closure only; it stays failed.',restoration='Every complete original is gzip-retained. During interruption before final rename use staging_gzip_path; after completed rename use gzip_path. Restore full decoded bytes to every exact alias, verify bytes/SHA/mode/uid/gid, recreate recorded hardlink groups and restore recorded timestamps before historical raw/cache-sensitive consumers.',validation_acceptance=False,whole_product_complete=False)
plan_raw=(json.dumps(plan,indent=2)+'\n').encode();assert len(plan_raw)<=1024*1024
private_plan=guarded(stage/'plan.json');private_plan.write_bytes(plan_raw);public_plan=guarded(E/'closed-debug-test-cache076-plan.json')
with public_plan.open('xb') as out:out.write(plan_raw)
encoded_total=0;payloads=[]
for group in selected:
 raw=read(guarded(P/group['aliases'][0]['path']));assert (len(raw),sha(raw))==(group['bytes'],group['sha256'])
 encoded=gzip.compress(raw,compresslevel=1,mtime=0);encoded_total+=len(encoded);assert len(encoded)<=32*1024**2 and encoded_total<=194*1024**2
 target=guarded(Path(group['staging_gzip_path']))
 with target.open('xb') as out:out.write(encoded);out.flush();os.fsync(out.fileno())
 with gzip.GzipFile(fileobj=io.BytesIO(read(target))) as stream:assert stream.read(32*1024**2+1)==raw
 payloads.append(dict(path=group['gzip_path'],bytes=len(encoded),sha256=sha(encoded)))
# Complete payloads and both restoration maps/names are durable before any
# original alias is unlinked; payloads are staged in the separately bounded tmp.
sync_retained([captured,Path(__file__),private_plan,public_plan,*[Path(g['staging_gzip_path']) for g in selected]],[stage,stage.parent,E,F/'inputs'])
for group in selected:
 for offset,alias in enumerate(group['aliases']):
  path=guarded(P/alias['path']);s=path.lstat()
  assert (s.st_dev,s.st_ino,s.st_nlink,s.st_size,stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid)==(group['device'],group['inode'],len(group['aliases'])-offset,group['bytes'],alias['mode'],alias['uid'],alias['gid'])
  assert sha(read(path))==group['sha256'];path.unlink()
sync_retained([],[root]);stage.rename(final);sync_retained([],[final,final.parent,P/'tmp'])
for row in preserved:
 path=guarded(Path(row['path']));assert path.stat().st_size==row['bytes'] and executable_digest(path)==row['sha256']
assert len(verify(R,E,quality['files_manifest']))==1631
result=dict(format=plan['format'],groups=len(selected),names=sum(len(g['aliases']) for g in selected),raw_unique_bytes=sum(g['bytes'] for g in selected),retained_gzip_bytes=encoded_total,net_cache_payload_bytes_reclaimed=sum(g['bytes'] for g in selected)-encoded_total,full_originals_retained=True,current_applications_and_protected_library_unchanged=True,native_inputs_unchanged=True,failed_release_build_stays_failed=True,payloads=payloads,validation_acceptance=False,whole_product_complete=False)
output=guarded(E/'closed-debug-test-cache076-result.json')
with output.open('x') as out:out.write(json.dumps(result,indent=2)+'\n')
sync_retained([output],[E]);print(json.dumps({key:value for key,value in result.items() if key!='payloads'}))
