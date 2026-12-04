"""Lossless closed-cache repair; retain every binary linked by canonical057."""
import datetime,gzip,hashlib,io,json,os,re,resource,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check,GateRunner37
from run import select_profile,select_allocation
from source_manifest import verify
from endpoint_baseline import executable_digest
from retention_io068 import sync_retained
from guarded_storage078 import observe
resource.setrlimit(resource.RLIMIT_CPU,(240,240));resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2));resource.setrlimit(resource.RLIMIT_CORE,(0,0));os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
assert not guarded(P/'active-tree.json').exists();allocation_check(select_allocation(F,'phase54'));sha=lambda raw:hashlib.sha256(raw).hexdigest()
receipt_raw=read(E/'canonical-057/receipt.json');receipt=json.loads(receipt_raw);after_raw=read(E/'canonical-057-source-after.json');after=json.loads(after_raw)
assert receipt['exit_code']==-9 and receipt['stop_reason']=='CacheGrowthLimit' and receipt['tree_empty'] and receipt['group_empty'] and not receipt['leftovers_killed'] and after['source_unchanged']
native=json.loads(read(E/'canonical-057-subject.json'))['files_manifest'];verify(R,E,native)
cutoff=int(datetime.datetime.fromisoformat(receipt['started_at_utc']).timestamp()*10**9)
q=json.loads(read(E/'current-native-quality-021.json'));preserved=[]
for row in q['protected_library_after']:
    assert executable_digest(Path(row['path']))==row['sha256'];preserved.append(dict(row))
for row in q['compiled_applications']:
    path=guarded(Path(row['path']));preserved.append(dict(path=str(path),bytes=path.stat().st_size,sha256=executable_digest(path)))
profile,digest=select_profile(F,'data-reserve3824');gate=GateRunner37(profile_path=profile,expected_sha=digest,allocation_path=select_allocation(F,'phase54'));gate.control_paths=(F,);usage,free=observe(gate);limits=gate.profile['limits']
encoded_cap=128*1024**2;metadata_cap=1024**2;raw_cap=384*1024**2
# This is a closed failed-run repair, not another Native admission. Existing
# cache overage is recorded; no cache byte is added before sufficient unlink.
assert usage['temporary']+encoded_cap+metadata_cap<=limits['temporary_bytes']
assert usage['artifacts']+64*1024<=limits['evidence_bytes']
assert sum(usage.values())+encoded_cap+metadata_cap+64*1024<=limits['combined_bytes']
assert free['root']-encoded_cap-metadata_cap>=limits['root_admission_bytes'] and free['data']-64*1024>=limits['data_admission_bytes']
root=guarded(P/'target/debug/deps');groups={};newer=[]
for entry in sorted(os.scandir(root),key=lambda entry:entry.name):
    if entry.name in {'parameters.bin','compression_prover_key.bin','core.mir'} or '3c84244afc5e1a4f' in entry.name:continue
    if not re.fullmatch('[A-Za-z0-9_-]+-[0-9a-f]{16}',entry.name):continue
    s=entry.stat(follow_symlinks=False)
    if not (stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_mode&0o111 and 256*1024<=s.st_size<=32*1024**2):continue
    if s.st_mtime_ns>=cutoff:
        newer.append(dict(path=entry.path,inode=s.st_ino,device=s.st_dev,bytes=s.st_size,mtime_ns=s.st_mtime_ns));continue
    groups.setdefault((s.st_dev,s.st_ino),[]).append((Path(entry.path),s))
candidates=[rows for rows in groups.values() if len(rows)==rows[0][1].st_nlink];candidates.sort(key=lambda rows:(-rows[0][1].st_size,str(rows[0][0])))
selected=[];payloads=[];raw_total=encoded_total=0
for aliases in candidates:
    if raw_total+aliases[0][1].st_size>raw_cap:continue
    raw=read(aliases[0][0]);assert raw.startswith(b'\x7fELF');encoded=gzip.compress(raw,compresslevel=1,mtime=0)
    if encoded_total+len(encoded)>encoded_cap:continue
    assert gzip.decompress(encoded)==raw;rows=[]
    for path,s in aliases:
        assert read(path)==raw
        rows.append(dict(path=str(path),inode=s.st_ino,device=s.st_dev,mode=stat.S_IMODE(s.st_mode),uid=s.st_uid,gid=s.st_gid,mtime_ns=s.st_mtime_ns,atime_ns=s.st_atime_ns))
    selected.append(dict(bytes=len(raw),sha256=sha(raw),gzip_bytes=len(encoded),gzip_sha256=sha(encoded),aliases=rows,payload=str(len(selected))+'.gz'));payloads.append(encoded);raw_total+=len(raw);encoded_total+=len(encoded)
assert selected and usage['cache']-raw_total+encoded_total+metadata_cap<limits['cache_bytes']
staging=guarded(P/'tmp/closed-debug079-repair001');final=guarded(P/'closed-debug079-repair001');assert not final.exists();staging.mkdir(mode=0o700)
plan=dict(format='core038.closed-debug-repair079.v1',groups=selected,retained_newer_executables=newer,cutoff_utc=receipt['started_at_utc'],controller_sha256=sha(read(Path(__file__))),closure_receipt_sha256=sha(receipt_raw),closure_source_after_sha256=sha(after_raw),native_manifest=native,observed_usage=usage,observed_free=free,cache_overage_before=max(0,usage['cache']-limits['cache_bytes']),encoded_cap_bytes=encoded_cap,raw_cap_bytes=raw_cap,metadata_cap_bytes=metadata_cap,staging_directory=str(staging),final_directory=str(final),preserved_artifacts=preserved,scope='Physical custody of exact closed pre-canonical057 executable inode groups only. No validation acceptance. All executables linked at/after canonical057 start are excluded and retained. Cache remains unchanged while full transports are staged temporarily within the actual temporary/combined/free-volume caps; cache decreases on retirement and the whole stage moves to cache only after enough bytes are freed.',restoration='Read every full standard gzip payload in the final directory, or staging directory if interrupted before rename. Restore complete bytes/SHA/mode/uid/gid/all hardlink aliases/timestamps before raw consumers. The CacheGrowthLimit remains failed.',whole_product_complete=False)
plan_raw=(json.dumps(plan,indent=2)+'\n').encode();controller_raw=read(Path(__file__));assert len(plan_raw)+len(controller_raw)+4096*(len(selected)+8)<metadata_cap
(staging/'plan.json').write_bytes(plan_raw);(staging/'controller.py').write_bytes(controller_raw)
for row,encoded in zip(selected,payloads):
    path=guarded(staging/row['payload']);path.write_bytes(encoded)
    assert gzip.decompress(read(path))==read(Path(row['aliases'][0]['path']))
public=guarded(E/'closed-debug079-repair001-plan.json.gz');public_raw=gzip.compress(plan_raw,compresslevel=1,mtime=0);assert len(public_raw)+16384<64*1024;public.write_bytes(public_raw)
sync_retained([public,staging/'plan.json',staging/'controller.py',*[staging/r['payload'] for r in selected]],[staging,staging.parent,E])
for row in selected:
    for offset,alias in enumerate(row['aliases']):
        path=guarded(Path(alias['path']));s=path.lstat()
        assert (s.st_dev,s.st_ino,s.st_nlink,stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid,s.st_mtime_ns)==(alias['device'],alias['inode'],len(row['aliases'])-offset,alias['mode'],alias['uid'],alias['gid'],alias['mtime_ns'])
        assert s.st_mtime_ns<cutoff and (s.st_size,sha(read(path)))==(row['bytes'],row['sha256']);path.unlink()
sync_retained([],[root]);os.rename(staging,final);sync_retained([],[P/'tmp',P])
for row in newer:
    s=guarded(Path(row['path'])).lstat();assert (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)==(row['device'],row['inode'],row['bytes'],row['mtime_ns'])
for row in preserved:assert executable_digest(Path(row['path']))==row['sha256']
verify(R,E,native);assert not guarded(P/'active-tree.json').exists()
result=dict(format=plan['format'],groups=len(selected),net_cache_bytes_reclaimed=raw_total-encoded_total,temporary_stage_fully_moved_to_cache=True,newly_linked_executables_retained=len(newer),protected_and_current_application_artifacts_unchanged=True,complete_originals_preserved=True,failed_outcome_unchanged=True,whole_product_complete=False)
p=guarded(E/'closed-debug079-repair001-result.json');p.write_text(json.dumps(result,indent=2)+'\n');sync_retained([p],[E]);print(json.dumps(result))
