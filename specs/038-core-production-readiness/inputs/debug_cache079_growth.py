"""Preserve complete closed test executable caches in prospectively bounded batches."""
import gzip,hashlib,io,json,os,re,resource,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check,GateRunner37
from run import select_allocation,select_profile
from source_manifest import verify
from phase_profile_logic import require_closed
from endpoint_baseline import executable_digest
from retention_io068 import sync_retained
from guarded_storage078 import observe,admit
def main(label, *, observe_storage=observe, scan=os.scandir):
    resource.setrlimit(resource.RLIMIT_CPU,(240,240));resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2));resource.setrlimit(resource.RLIMIT_CORE,(0,0));os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    assert not guarded(P/'active-tree.json').exists();allocation_check(select_allocation(F,'phase54'))
    assert label in ['grow1','grow2','grow3','grow4','grow5','grow6','grow7','grow8','grow9','grow10','grow11'];raw_cap=192*1024**2
    receipt=read(E/'candidate079-tests-before001/receipt.json');after=read(E/'candidate079-tests-before001-source-after.json');require_closed(json.loads(receipt),json.loads(after),{0})
    require_closed(json.loads(read(E/'candidate079-candidate002/receipt.json')),json.loads(read(E/'candidate079-candidate002-source-after.json')),{0});q=json.loads(read(E/'current-native-quality-021.json'));native=json.loads(read(E/'candidate079-candidate002-subject.json'))['files_manifest'];verify(R,E,native);preserved=q['compiled_applications']+q['protected_library_after']
    for row in preserved:assert executable_digest(Path(row['path']))==row['sha256']
    profile,profile_sha=select_profile(F,'data-reserve3824');gate=GateRunner37(profile_path=profile,expected_sha=profile_sha,allocation_path=select_allocation(F,'phase54'));gate.control_paths=(F,R/'docs/production.md',R/'scripts/check-boundary.sh',R/'scripts/tests/test_check_boundary.sh',R/'crates/behavior-cli/src/lib.rs',R/'crates/behavior-cli/tests/cli_delivery.rs');usage,free=observe_storage(gate);headroom=gate.profile['limits']['cache_bytes']-usage['cache'];metadata_cap=64*1024 if headroom<4*1024**2 else 1024**2;encoded_cap=min(48*1024**2,headroom-metadata_cap-64*1024);assert encoded_cap>=462500;admit(gate.profile['limits'],usage,free,cache_growth=encoded_cap+metadata_cap,evidence_growth=32*1024,data_growth=64*1024)
    root=guarded(P/'target/debug/deps');by_inode={}
    for entry in sorted(scan(root),key=lambda e:e.name):
     if entry.name in {'parameters.bin','compression_prover_key.bin','core.mir'} or '3c84244afc5e1a4f' in entry.name:continue
     if not re.fullmatch('[A-Za-z0-9_-]+-[0-9a-f]{16}',entry.name):continue
     info=entry.stat(follow_symlinks=False)
     if stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid() and info.st_mode&0o111 and 256*1024<=info.st_size<=32*1024**2:by_inode.setdefault((info.st_dev,info.st_ino),[]).append((Path(entry.path),info))
    candidates=[rows for rows in by_inode.values() if len(rows)==rows[0][1].st_nlink];candidates.sort(key=lambda rows:(-rows[0][1].st_size,str(rows[0][0])))
    selected=[];payloads=[];raw_total=encoded_total=0;sha=lambda raw:hashlib.sha256(raw).hexdigest()
    for aliases in candidates:
     if raw_total+sum(s.st_size for p,s in aliases)>raw_cap:continue
     if {str(p) for p,s in aliases}&{r['path'] for r in preserved}:continue
     raw=read(aliases[0][0]);assert raw.startswith(b'\x7fELF');encoded=gzip.compress(raw,compresslevel=1,mtime=0)
     if encoded_total+len(encoded)>encoded_cap:continue
     assert gzip.decompress(encoded)==raw;rows=[]
     for path,s in aliases:
      assert read(path)==raw
      rows.append(dict(path=str(path),inode=s.st_ino,device=s.st_dev,mode=stat.S_IMODE(s.st_mode),uid=s.st_uid,gid=s.st_gid,mtime_ns=s.st_mtime_ns,atime_ns=s.st_atime_ns))
     selected.append(dict(bytes=len(raw),sha256=sha(raw),gzip_bytes=len(encoded),gzip_sha256=sha(encoded),aliases=rows,payload=str(len(selected))+'.gz'));payloads.append(encoded);raw_total+=len(raw)*len(aliases);encoded_total+=len(encoded)
    assert selected
    stage=guarded(P/('closed-debug-candidate079'+label));stage.mkdir(mode=0o700)
    plan=dict(format='core038.closed-debug-candidate079.v1',groups=selected,controller_sha256=sha(read(Path(__file__))),closure_receipt_sha256=sha(receipt),closure_source_after_sha256=sha(after),native_manifest=native,observed_usage=usage,encoded_cap_bytes=encoded_cap,raw_cohort_cap_bytes=raw_cap,scope='Only complete owned executable inode groups in the exclusively controlled closed debug test cache. candidate079-tests-before001 is the last debug test producer. The separate release baseline producer, candidate DataFreeFloor stop, and final candidate002 success are terminal. Current Native inputs are bound separately from historical quality021 application/library identities. Closure is physical custody, not renewed validation acceptance. Release caches, protected3c libraries, current application aliases, sources/SDKs/proofs/frozen executables and opaque indices are outside selection.',restoration='Restore every complete payload to all exact aliases, verify whole bytes/hash/mode/uid/gid, recreate recorded hardlink groups and restore timestamps before historical raw/cache-sensitive consumers.',whole_product_complete=False)
    private=guarded(stage/'plan.json');private.write_text(json.dumps(plan,indent=2)+'\n');controller=guarded(stage/'controller.py');controller.write_bytes(read(Path(__file__)))
    public=guarded(E/('closed-debug-candidate079'+label+'-plan.json.gz'));compressed_plan=gzip.compress(read(private),compresslevel=1,mtime=0);assert len(compressed_plan)+4096<=32*1024;assert len(read(private))+len(read(controller))+4096*(len(selected)+6)<=metadata_cap;v=os.statvfs(E);assert v.f_bavail*v.f_frsize-len(compressed_plan)-16384>=4009754624
    with public.open('xb') as output:output.write(compressed_plan)
    for row,encoded in zip(selected,payloads):
     target=guarded(stage/row['payload'])
     with target.open('xb') as output:output.write(encoded)
     with gzip.GzipFile(fileobj=io.BytesIO(read(target))) as stream:assert (len(value:=stream.read(32*1024**2+1)),sha(value))==(row['bytes'],row['sha256'])
    sync_retained([private,controller,Path(__file__),public,*[stage/r['payload'] for r in selected]],[stage,stage.parent,E,F/'inputs'])
    for row in selected:
     for offset,alias in enumerate(row['aliases']):
      path=guarded(Path(alias['path']));s=path.lstat();assert (s.st_dev,s.st_ino,s.st_nlink,stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid,s.st_mtime_ns)==(alias['device'],alias['inode'],len(row['aliases'])-offset,alias['mode'],alias['uid'],alias['gid'],alias['mtime_ns'])
      assert (s.st_size,sha(read(path)))==(row['bytes'],row['sha256']);path.unlink()
    sync_retained([],[root]);verify(R,E,native)
    for row in preserved:assert executable_digest(Path(row['path']))==row['sha256']
    result=dict(format=plan['format'],groups=len(selected),raw_bytes_retained=sum(r['bytes'] for r in selected),gzip_bytes=encoded_total,net_cache_bytes_reclaimed=sum(r['bytes'] for r in selected)-encoded_total,complete_originals_preserved=True,protected_baseline_apps_and_libraries_unchanged=True,whole_product_complete=False)
    target=guarded(E/('closed-debug-candidate079'+label+'-result.json'));target.write_text(json.dumps(result,indent=2)+'\n');sync_retained([target],[E]);print(json.dumps(result))

if __name__=='__main__':main(sys.argv[1])
