"""Losslessly re-encode closed binary transports, leaving all live build outputs intact."""
import gzip,hashlib,io,json,lzma,os,resource,stat,sys,tarfile,zlib
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check,GateRunner37
from run import select_profile,select_allocation
from source_manifest import verify
from phase_profile_logic import require_closed
from endpoint_baseline import executable_digest
from retention_io068 import sync_retained
from guarded_storage078 import observe
sha=lambda raw:hashlib.sha256(raw).hexdigest()

def main(label):
    assert label in ['001','002','003','004','005','006','007','008']
    resource.setrlimit(resource.RLIMIT_CPU,(360,360));resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3));resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_FSIZE,(128*1024**2,128*1024**2));os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    assert not guarded(P/'active-tree.json').exists();allocation_check(select_allocation(F,'phase54'))
    receipt=json.loads(read(E/'canonical-058/receipt.json'));after=json.loads(read(E/'canonical-058-source-after.json'))
    assert receipt['exit_code']==-9 and receipt['stop_reason']=='CacheGrowthLimit' and receipt['tree_empty'] and receipt['group_empty'] and not receipt['leftovers_killed'] and after['source_unchanged']
    native=json.loads(read(E/'canonical-058-subject.json'))['files_manifest'];verify(R,E,native)
    skipped=set()
    for previous in ['001','002','003','004','005','006','007']:
        if previous>=label:continue
        result=json.loads(read(E/('solid-test-cache079-'+previous+'-result.json')));assert result['complete_original_gzip_bytes_reconstructed'] is True
        oldplan=json.loads(read(P/('solid-test-cache079-'+previous)/'plan.json'));skipped.update(row['gzip_path'] for row in oldplan['rows'])
    stage_names=['test-executable-preservation-'+name for name in ['eval052002','workspace075001','eval053001','consumerold075001','admission072cache001','admission073cache001','completion070cache002','completion070cache003','dispatch071cache001','eval052003','eval053002','projection075001','completion070cache001']]
    rows=[];total_raw=0;plans={}
    for name in stage_names:
        parent=guarded(P/name);plan_raw=read(parent/'plan.json');plan=json.loads(plan_raw);result_raw=read(parent/'result.json');old_result=json.loads(result_raw)
        assert plan['format']=='core038.closed-test-executable-preservation.v1' and old_result['format']=='core038.closed-test-executable-preservation-result.v1' and old_result['all_original_bytes_preserved'] is True
        assert sha(read(parent/'controller.py'))==plan['controller_sha256']
        plans[str(parent/'plan.json')]=sha(plan_raw);plans[str(parent/'result.json')]=sha(result_raw)
        outputs={row['path']:row for row in old_result['rows']};assert len(outputs)==len(old_result['rows'])==len(plan['rows'])
        for original in plan['rows']:
            output=outputs[original['path']];item={**original,'gzip_bytes':output['gzip_bytes'],'gzip_sha256':output['gzip_sha256']}
            path=Path(item['gzip_path']);assert path.parent==parent and path.name.removesuffix('.gz').isdigit() and path.suffix=='.gz'
            assert not {'parameters.bin','compression_prover_key.bin','core.mir'}&set(path.parts)
            if str(path) in skipped:continue
            if total_raw+item['bytes']>512*1024**2:continue
            path=guarded(path);s=path.lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1
            encoded=read(path);assert (len(encoded),sha(encoded))==(item['gzip_bytes'],item['gzip_sha256'])
            with gzip.GzipFile(fileobj=io.BytesIO(encoded)) as source:raw=source.read(32*1024**2+1)
            assert (len(raw),sha(raw))==(item['bytes'],item['sha256']) and gzip.compress(raw,compresslevel=1,mtime=0)==encoded
            rows.append(dict(gzip_path=str(path),gzip_bytes=len(encoded),gzip_sha256=sha(encoded),raw_bytes=len(raw),raw_sha256=sha(raw),member=sha(raw)+'.elf',inode=s.st_ino,device=s.st_dev,mode=stat.S_IMODE(s.st_mode),uid=s.st_uid,gid=s.st_gid,mtime_ns=s.st_mtime_ns,atime_ns=s.st_atime_ns,parent_plan=str(parent/'plan.json')));total_raw+=len(raw)
    assert rows
    profile,digest=select_profile(F,'data-reserve3824');gate=GateRunner37(profile_path=profile,expected_sha=digest,allocation_path=select_allocation(F,'phase54'));gate.control_paths=(F,);usage,free=observe(gate);limits=gate.profile['limits'];encoded_cap=128*1024**2;metadata_cap=1024**2
    assert usage['temporary']+encoded_cap+metadata_cap<=limits['temporary_bytes'] and usage['artifacts']+64*1024<=limits['evidence_bytes']
    assert sum(usage.values())+encoded_cap+metadata_cap+64*1024<=limits['combined_bytes']
    assert free['root']-encoded_cap-metadata_cap>=limits['root_admission_bytes'] and free['data']-64*1024>=limits['data_admission_bytes']
    staging=guarded(P/'tmp'/('solid-test-cache079-'+label));final=guarded(P/('solid-test-cache079-'+label));assert not final.exists();staging.mkdir(mode=0o700)
    plan=dict(format='core038.solid-test-cache079.v1',rows=rows,parent_plans=plans,controller_sha256=sha(read(Path(__file__))),native_manifest=native,usage=usage,free=free,staging_directory=str(staging),final_directory=str(final),limits=dict(encoded_bytes=encoded_cap,raw_bytes=512*1024**2,metadata_bytes=metadata_cap,cpu_seconds=360,address_space_bytes=2*1024**3),codec=dict(python=sys.executable,zlib_compile=zlib.ZLIB_VERSION,zlib_runtime=zlib.ZLIB_RUNTIME_VERSION,original='gzip.compress(raw,compresslevel=1,mtime=0)',transport='standard tar.xz; LZMA2 preset1 with64MiB dictionary'),restoration='Read the complete raw ELF member, verify its full length/SHA, recreate gzip with the pinned original codec, and verify complete original gzip bytes/SHA before restoring to every original path/mode/uid/gid/timestamp. If interruption precedes final rename, the complete archive and plan are in staging_directory. All original binary alias maps remain in unchanged parent plans. No build, proof or release acceptance follows.',whole_product_complete=False)
    plan_raw=(json.dumps(plan,indent=2)+'\n').encode();controller=read(Path(__file__));assert len(plan_raw)+len(controller)+65536<metadata_cap
    (staging/'plan.json').write_bytes(plan_raw);(staging/'controller.py').write_bytes(controller);sync_retained([staging/'plan.json',staging/'controller.py'],[staging,staging.parent])
    unique={}
    for row in rows:unique.setdefault(row['member'],row)
    archive_path=guarded(staging/'inputs.tar.xz')
    with archive_path.open('xb') as output:
        with lzma.LZMAFile(output,'w',filters=[{'id':lzma.FILTER_LZMA2,'preset':1,'dict_size':64*1024**2}]) as encoded_stream:
            with tarfile.open(fileobj=encoded_stream,mode='w|') as archive:
                for name,row in sorted(unique.items()):
                    encoded=read(Path(row['gzip_path']));raw=gzip.decompress(encoded);assert (len(raw),sha(raw))==(row['raw_bytes'],row['raw_sha256']) and raw.startswith(b'\x7fELF')
                    info=tarfile.TarInfo(name);info.size=len(raw);info.mode=0o644;info.mtime=0;archive.addfile(info,io.BytesIO(raw))
    sync_retained([archive_path],[staging]);archive_bytes=archive_path.stat().st_size;assert archive_bytes<encoded_cap
    aliases={}
    for row in rows:aliases.setdefault(row['member'],[]).append(row)
    seen=set()
    with tarfile.open(archive_path,'r|xz') as archive:
        for info in archive:
            assert info.isfile() and info.name in aliases and info.name not in seen and info.size<=32*1024**2
            raw=archive.extractfile(info).read(32*1024**2+1)
            for row in aliases[info.name]:
                assert (len(raw),sha(raw))==(row['raw_bytes'],row['raw_sha256']);encoded=gzip.compress(raw,compresslevel=1,mtime=0)
                assert (len(encoded),sha(encoded))==(row['gzip_bytes'],row['gzip_sha256']) and encoded==read(Path(row['gzip_path']))
            seen.add(info.name)
    assert seen==set(aliases)
    archive_sha=executable_digest(archive_path);result=dict(format=plan['format'],files=len(rows),members=len(unique),raw_bytes=total_raw,old_gzip_bytes=sum(r['gzip_bytes'] for r in rows),archive_bytes=archive_bytes,archive_sha256=archive_sha,transport_bytes_saved=sum(r['gzip_bytes'] for r in rows)-archive_bytes,complete_original_gzip_bytes_reconstructed=True,new_canonical_build_outputs_untouched=True,whole_product_complete=False)
    assert result['transport_bytes_saved']>0 and usage['cache']-sum(r['gzip_bytes'] for r in rows)+archive_bytes+metadata_cap<=limits['cache_bytes']
    (staging/'verified-index.json').write_text(json.dumps(result,indent=2)+'\n');metadata={name:len(read(staging/name)) for name in ['plan.json','controller.py','verified-index.json']};result['retained_cache_metadata_bytes']=metadata;result['actual_net_cache_bytes_reclaimed']=result['transport_bytes_saved']-sum(metadata.values());public=guarded(E/('solid-test-cache079-'+label+'-plan.json.gz'));compressed=gzip.compress(plan_raw,compresslevel=1,mtime=0);assert len(compressed)+16384<64*1024;public.write_bytes(compressed)
    sync_retained([public,staging/'verified-index.json',staging/'plan.json',archive_path],[E,staging,staging.parent])
    # Only complete old private gzip transports retire, after archive roundtrip.
    for row in rows:
        path=guarded(Path(row['gzip_path']));s=path.lstat();assert (s.st_dev,s.st_ino,s.st_nlink,stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid,s.st_mtime_ns)==(row['device'],row['inode'],1,row['mode'],row['uid'],row['gid'],row['mtime_ns'])
        encoded=read(path);assert (len(encoded),sha(encoded))==(row['gzip_bytes'],row['gzip_sha256']);fresh=path.lstat();assert (fresh.st_dev,fresh.st_ino,fresh.st_nlink,fresh.st_mtime_ns,fresh.st_mode,fresh.st_uid,fresh.st_gid)==(s.st_dev,s.st_ino,s.st_nlink,s.st_mtime_ns,s.st_mode,s.st_uid,s.st_gid);path.unlink()
    sync_retained([],[Path(r['gzip_path']).parent for r in rows]);os.rename(staging,final);sync_retained([],[P/'tmp',P]);verify(R,E,native)
    output=guarded(E/('solid-test-cache079-'+label+'-result.json'));output.write_text(json.dumps(result,indent=2)+'\n');sync_retained([output],[E]);print(json.dumps(result))

if __name__=='__main__':main(sys.argv[1])
