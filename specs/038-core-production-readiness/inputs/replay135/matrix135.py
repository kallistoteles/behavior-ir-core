"""Run all four frozen resident cells with the cumulative recovery candidate."""
from collections import defaultdict
import gzip
import hashlib
import json
from math import ceil
import os
from pathlib import Path
import platform
import re
import resource
import signal
import stat
import subprocess
import sys
import tarfile
import time

R=Path('/data/repos/behavior-ir-core-033')
F=R/'specs/038-core-production-readiness'
E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'), str(F/'inputs')]
from runner import read,guarded,allocation_check,GateRunner37
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit,footprints
from guarded_inventory076 import walk_regular_files
from admission_native081 import checked_file
from retention_io068 import sync_retained
from source_manifest import verify

MIB=1024**2
FORBIDDEN={'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'}
W=guarded(P/'tmp/replay135-matrix')
A=guarded(P/'borrowed-retention076001')
endpoint_receipt=E/'recovery133/result.json'
retired_manifest=A/'manifest.json'
archive=A/'inputs.tar.xz'


def load(path):
    return json.loads(read(guarded(path)))


def sha(body):
    return hashlib.sha256(body).hexdigest()


def safe_child(root,name):
    path=Path(name)
    assert not path.is_absolute() and not (set(path.parts)&(FORBIDDEN|{'..'}))
    return guarded(root/path)


def hardware():
    cpu=next(row.split(':',1)[1].strip() for row in Path('/proc/cpuinfo').read_text().splitlines() if row.startswith('model name'))
    mount=next(row for row in Path('/proc/self/mountinfo').read_text().splitlines() if row.split()[4]=='/')
    prefix,details=mount.split(' - ',1)
    filesystem,device,*_=details.split()
    return dict(kernel=platform.release(),machine=platform.machine(),cpu_model=cpu,
                available_affinity=sorted(os.sched_getaffinity(0)),
                measurement_filesystem=dict(mount='/',type=filesystem,source=device,options=prefix.split()[5]))


def baseline():
    index=load(E/'complete-original-endpoint-076/index.json')
    body=read(retired_manifest)
    assert sha(gzip.compress(body,compresslevel=1,mtime=0))==index['manifest_gzip_sha256']
    manifest=json.loads(body)
    expected=checked_file(archive,4*MIB)
    assert (expected['bytes'],expected['sha256'])==(index['archive_bytes'],index['archive_sha256'])
    assert (manifest['archive_bytes'],manifest['archive_sha256'])==(index['archive_bytes'],index['archive_sha256'])
    assert len(manifest['files'])==index['files'] and len(manifest['members'])==index['members']
    return manifest,expected


def products(manifest,case):
    prefix='roots/'+case+'/'
    return {entry['name'][len(prefix):]:entry for entry in manifest['files']
            if entry['name'].startswith(prefix)
            and entry['name'][len(prefix):] not in {'result.json','restart-result.json'}}


def original_bytes(manifest,selection):
    members={entry['payload']:entry for entry in manifest['members']}
    assert len(members)==len(manifest['members'])
    selected=defaultdict(list)
    for name,row in selection.items():
        assert row['payload'] in members
        selected[row['payload']].append((name,row))
    seen=set()
    with tarfile.open(archive,mode='r|xz') as bundle:
        for entry in bundle:
            assert entry.isfile() and re.fullmatch(r'[0-9a-f]{64}\.payload',entry.name)
            assert entry.name in members and entry.name not in seen and entry.size<=32*MIB
            seen.add(entry.name)
            if entry.name not in selected:
                continue
            stream=bundle.extractfile(entry)
            assert stream is not None
            body=stream.read(32*MIB+1)
            assert len(body)==members[entry.name]['bytes'] and sha(body)==members[entry.name]['sha256']
            for name,row in selected[entry.name]:
                assert len(body)==row['payload_bytes'] and sha(body)==row['payload_sha256']
                encoder=row['encoding']
                assert encoder in {'raw','gzip-level1-mtime0'}
                value=gzip.compress(body,compresslevel=1,mtime=0) if encoder=='gzip-level1-mtime0' else body
                assert len(value)==row['original_bytes'] and sha(value)==row['original_sha256']
                yield name,row,value
    assert seen==set(members)


def persist(path,value):
    raw=(json.dumps(value,indent=2)+'\n').encode()
    if path.suffix=='.gz':
        raw=gzip.compress(raw,compresslevel=1,mtime=0)
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    sync_retained([path],[path.parent])
    return checked_file(path,4*MIB)


def footprint(root):
    report=footprints({'local':root})
    return report['local']


def compare_payloads(root,manifest,selection):
    pathset={str(path.relative_to(root)) for path in walk_regular_files(root)
             if path.name not in {'result.json','restart-result.json'}}
    assert pathset==set(selection)
    ledgers={}
    for name,row,value in original_bytes(manifest,selection):
        path=safe_child(root,name)
        assert read(path)==value
        meta=path.lstat()
        assert stat.S_ISREG(meta.st_mode) and meta.st_nlink==1 and meta.st_uid==os.getuid()
        ledgers[name]=dict(name=name,bytes=row['original_bytes'],sha256=row['original_sha256'],
                           inode=meta.st_ino,dev=meta.st_dev,mode=stat.S_IMODE(meta.st_mode),
                           uid=meta.st_uid,gid=meta.st_gid,mtime_ns=meta.st_mtime_ns,atime_ns=meta.st_atime_ns,
                           payload=row['payload'],encoding=row['encoding'])
    assert set(ledgers)==set(selection)
    return list(ledgers.values())


def retain_equivalent_and_retire(root,archive_ref,manifest,selection,ledgers,case):
    # All products already match before this function. Preserve their exact paths
    # and metadata before retiring any of these verified duplicates.
    map_path=W/f'{case}-originals.json.gz'
    retained=persist(map_path,dict(archive=archive_ref,root=str(root),case=case,files=ledgers,
                                   restore='Run this controller with restore and the case id.'))
    assert checked_file(archive,4*MIB)==archive_ref
    by_name={r['name']:r for r in ledgers}
    directories=set()
    for name,row,value in original_bytes(manifest,selection):
        old=by_name[name]
        path=safe_child(root,name)
        s=path.lstat()
        assert (s.st_dev,s.st_ino,s.st_mtime_ns)==(old['dev'],old['inode'],old['mtime_ns'])
        assert s.st_nlink==1 and read(path)==value
        path.unlink()
        directories.add(path.parent)
    sync_retained([],directories)
    assert all(not safe_child(root,name).exists() for name in selection)
    return retained


def noatime_contents(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME)
    with os.fdopen(fd,'rb') as stream:
        return stream.read(32*MIB+1)


def metadata_matches(info,expected):
    return stat.S_ISREG(info.st_mode) and info.st_nlink==1 and (
        stat.S_IMODE(info.st_mode),info.st_uid,info.st_gid,info.st_mtime_ns,info.st_atime_ns
    )==tuple(expected[key] for key in ('mode','uid','gid','mtime_ns','atime_ns'))


def restore(case,g,manifest,archive_ref):
    root=W/case
    map_path=W/f'{case}-originals.json.gz'
    m=load_gzip(map_path)
    assert m['archive']==archive_ref and m['root']==str(root) and m['case']==case
    selected=products(manifest,case)
    meta={row['name']:row for row in m['files']}
    assert set(meta)==set(selected)
    pending=sum(row['bytes'] for name,row in meta.items() if not safe_child(root,name).exists())
    usage,free=observe(g)
    matrix=load(W/'result.json')
    admit(g.limits,{**usage,'temporary':usage['temporary']+owned_ram()},free,
          temporary_growth=pending+2*MIB)
    named=[]
    new_files=0
    for name,row,value in original_bytes(manifest,selected):
        doc=meta[name]
        path=safe_child(root,name)
        if not path.exists():
            tmp=safe_child(root,name+f'.restore130-{os.getpid()}')
            with tmp.open('xb') as stream:
                stream.write(value)
                stream.flush()
            try:
                assert noatime_contents(tmp)==value
                tmp.chmod(doc['mode'])
                os.chown(tmp,doc['uid'],doc['gid'])
                os.utime(tmp,ns=(doc['atime_ns'],doc['mtime_ns']))
                with os.fdopen(os.open(tmp,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME),'rb') as stream:
                    os.fsync(stream.fileno())
                os.link(tmp,path,follow_symlinks=False)
            finally:
                tmp.unlink()
            new_files+=1
        assert metadata_matches(path.lstat(),doc)
        assert noatime_contents(path)==value
        assert metadata_matches(path.lstat(),doc)
        with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME),'rb') as stream:
            os.fsync(stream.fileno())
        named.append(path)
    assert len(named)==len(selected)
    sync_retained([], {path.parent for path in named})
    assert checked_file(archive,4*MIB)==archive_ref
    receipt=dict(case=case,restored_files=new_files,verified_files=len(named),
                 bytes=sum(row['bytes'] for row in meta.values()),originals=checked_file(map_path,4*MIB),
                 exact_mode_uid_gid_mtime_atime_verified=True,archive=archive_ref)
    persist(W/f'{case}-restoration-{new_files}.json',receipt)
    print(json.dumps(receipt),flush=True)


def load_gzip(path):
    return json.loads(gzip.decompress(read(path)))


def owned_ram():
    roots={f'tmpfs{i}':Path('/dev/shm')/f'behavior-core{suffix}-{os.getuid()}' for i,suffix in enumerate(
         ('134-journal-fault','133-recovery','132-content-retry','132-content','131-commit','130-replay','129-typed','129-typed-checked','129-typed-resumed','129-endpoint-checked'))}
    return sum(footprints({k:v for k,v in roots.items() if v.exists()}).values())


def child_sample(pid):
    process=Path('/proc')/str(pid)
    sample={}
    try:
        for line in (process/'status').read_text().splitlines():
            if line.startswith(('VmRSS:','VmHWM:')):
                k,v=line.split(':',1)
                sample[k]=int(v.split()[0])*1024
        for line in (process/'io').read_text().splitlines():
            k,v=line.split(':',1)
            if k in ('read_bytes','write_bytes','cancelled_write_bytes'):
                sample[k]=int(v)
    except (ProcessLookupError,FileNotFoundError):
        pass
    return sample


def resource_delta(old,new):
    return {key:round((getattr(new,key)-getattr(old,key))*(10**9 if key in ('ru_utime','ru_stime') else 1))
            for key in ('ru_utime','ru_stime','ru_inblock','ru_oublock','ru_nvcsw','ru_nivcsw')}


def main():
    assert not guarded(P/'active-tree.json').exists()
    allocation=select_allocation(F,'phase84')
    allocation_check(allocation)
    profile,profile_sha=select_profile(F,'core-work10g75-root6g-data3792-active')
    g=GateRunner37(profile_path=profile,expected_sha=profile_sha,allocation_path=allocation)
    host=hardware()
    os.sched_setaffinity(0,{min(host['available_affinity'])})
    resource.setrlimit(resource.RLIMIT_AS,(8*1024**3,)*2)
    resource.setrlimit(resource.RLIMIT_CPU,(500,500))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    manifest,archive_ref=baseline()
    cfg=load(F/'inputs/performance079.json')
    for key in ('kernel','machine','cpu_model'):
        assert host[key]==cfg['hardware'][key]
    for key in ('source','type','mount'):
        assert host['measurement_filesystem'][key]==cfg['hardware']['measurement_filesystem'][key]
    configurations={info['id']:info for info in cfg['cells']}
    if sys.argv[1:]:
        assert len(sys.argv)==3 and sys.argv[1]=='restore' and sys.argv[2] in configurations
        restore(sys.argv[2],g,manifest,archive_ref)
        return
    endpoint=load(endpoint_receipt)
    assert endpoint['source_unchanged'] and endpoint['exact_unchanged_products']==22
    assert all(c['exit_code']==0 and c['group_empty'] and c['stop_reason'] is None for c in endpoint['commands'].values())
    native=endpoint['native_source_manifest']
    assert native==cfg['native_source_manifest']
    exact_source=verify(R,E,native)
    assert len(exact_source)==1631
    binary=endpoint['built_artifacts']['candidate_endpoint079']
    for ref in endpoint['staged'].values():
        assert checked_file(Path(ref['path']),4*MIB)==ref
    assert checked_file(Path(binary['path']),32*MIB)==binary
    custody=P/'tmp/custody-journal134-release-fault/result.json'
    stored=load(custody)
    assert stored['exact_payloads_verified'] and stored['receipts']['133']==checked_file(endpoint_receipt,MIB)
    binary_archive=checked_file(Path(stored['archive']['path']),26*MIB)
    assert binary_archive==stored['archive']
    with tarfile.open(binary_archive['path'],mode='r:xz') as pack:
        for name,expected in endpoint['built_artifacts'].items():
            key='133/'+name
            assert stored['members'][key]['ref']==expected
            member=pack.getmember(key)
            assert member.isfile() and member.size==expected['bytes']
            stream=pack.extractfile(member)
            assert stream is not None
            dig=hashlib.sha256()
            for chunk in iter(lambda:stream.read(65536),b''):
                dig.update(chunk)
            assert dig.hexdigest()==expected['sha256']
    retiring=P/'tmp/replay135-retired-archives/result.json'
    retirement=load(retiring)
    assert retirement['same_bytes_verified'] and retirement['retained_endpoint']==binary
    for row in endpoint['model_inputs']:
        ref=checked_file(R/row['path'],4*MIB)
        assert all(ref[k]==row[k] for k in ('bytes','sha256'))
    assert len(endpoint['model_inputs'])==120
    W.mkdir(mode=0o700)
    env={**os.environ,'TZ':'UTC','TMPDIR':str(W),'PYTHONDONTWRITEBYTECODE':'1'}
    ram=owned_ram()
    report=dict(format='core038.replay-matrix135.v1',endpoint=checked_file(endpoint_receipt,4*MIB),
                binary=binary,binary_archive=binary_archive,custody=checked_file(custody,MIB),
                prior_retirement=checked_file(retiring,MIB),
                controller=checked_file(Path(__file__),MIB),
                native=native,hardware=host,affinity=sorted(os.sched_getaffinity(0)),
                workload=checked_file(F/'inputs/performance079.json',4*MIB),archive=archive_ref,
                profile_sha256=profile_sha,ram_temporary_bytes=ram,cells=[],
                whole_product_complete=False)

    def usage_check():
        allocation_check(allocation)
        for root,key in ((P,'root_stop_bytes'),(R,'data_stop_bytes')):
            fs=os.statvfs(root)
            if fs.f_bavail*fs.f_frsize<g.limits[key]:
                raise ValueError('PhysicalFreeFloor')
        line=next(row for row in Path('/proc/meminfo').read_text().splitlines() if row.startswith('MemAvailable:'))
        if int(line.split()[1])*1024<g.limits['host_available_stop_bytes']:
            raise ValueError('AvailableMemoryFloor')

    def run(root,label,argv,limit):
        stdout=W/(label+'.stdout')
        stderr=W/(label+'.stderr')
        start=time.monotonic()
        peak=0
        direct={}
        own_start=resource.getrusage(resource.RUSAGE_SELF)
        children_start=resource.getrusage(resource.RUSAGE_CHILDREN)
        stop=None

        def limits():
            resource.setrlimit(resource.RLIMIT_FSIZE,(16*MIB,)*2)
            resource.setrlimit(resource.RLIMIT_CPU,(400,400))

        with stdout.open('xb') as out,stderr.open('xb') as err:
            proc=subprocess.Popen(argv,cwd=W,env=env,stdin=subprocess.DEVNULL,
                                  stdout=out,stderr=err,start_new_session=True,preexec_fn=limits)
            while proc.poll() is None:
                try:
                    usage_check()
                    for name,v in child_sample(proc.pid).items():
                        direct[name]=max(direct.get(name,0),v)
                    if root.exists():
                        peak=max(peak,footprint(root))
                    if peak>=limit:
                        raise ValueError('LocalCellCap')
                    if time.monotonic()-start>600:
                        raise ValueError('CellDeadline')
                except BaseException as exc:
                    stop=f'{type(exc).__name__}:{exc}'
                    try:
                        os.killpg(proc.pid,signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    break
                time.sleep(.65)
            code=proc.wait(timeout=10)
        try:
            os.killpg(proc.pid,0)
        except ProcessLookupError:
            empty=True
        else:
            os.killpg(proc.pid,signal.SIGKILL)
            empty=False
        value=dict(argv=argv,exit_code=code,group_empty=empty,stop_reason=stop,
                   elapsed_seconds=time.monotonic()-start,observed_disk_peak_bytes=peak,
                   stdout=checked_file(stdout,MIB),stderr=checked_file(stderr,MIB),
                   sampled_direct_process=direct,
                   supervising_process=resource_delta(own_start,resource.getrusage(resource.RUSAGE_SELF)),
                   waited_children=resource_delta(children_start,resource.getrusage(resource.RUSAGE_CHILDREN)))
        persist(W/(label+'.json'),value)
        print(label,code,stop,peak,flush=True)
        assert code==0 and empty and stop is None
        usage_check()
        assert footprint(root)<limit
        return value

    for case,cell in configurations.items():
        root=W/case
        assert not root.exists()
        selected=products(manifest,case)
        size=sum(row['original_bytes'] for row in selected.values())
        limit=size+4*MIB
        use,free=observe(g)
        admit(g.limits,{**use,'temporary':use['temporary']+ram},free,
              temporary_growth=size+6*MIB,evidence_growth=128*1024,data_growth=128*1024)
        print(case,'start',flush=True)
        native_run=run(root,case+'-run',[binary['path'],'run',str(root),
                          *(str(cell[k]) for k in ('population','history','warmup','samples'))],limit)
        restarted=run(root,case+'-restart',[binary['path'],'restart',str(root)],limit)
        result=load(root/'result.json')
        recovery=load(root/'restart-result.json')
        assert result['full_original_eight_observations'] and not result['whole_product_complete']
        assert (result['population'],result['initial_history'],result['warmup'],result['sample_count'])==(
            cell['population'],cell['history'],cell['warmup'],cell['samples'])
        assert recovery['exact_original_response'] and recovery['no_append']
        assert recovery['history']==result['final_history']
        samples=result['samples']
        assert result['all_samples'][cell['warmup']:]==samples
        assert len(samples)==128 and len(result['all_samples'])==136
        def percentile(key,p):
            return sorted(row[key] for row in samples)[ceil(len(samples)*p/100)-1]
        assert result['p50_ns']==percentile('complete_ns',50) and result['p95_ns']==percentile('complete_ns',95)
        for row in result['all_samples']:
            assert row['exact_reply_history_record_support'] and row['file_syncs']==row['directory_syncs']==1
            assert row['product_plus_audit_ns']==row['complete_ns']+row['audit_ns']
        ledger=compare_payloads(root,manifest,selected)
        assert checked_file(Path(binary['path']),32*MIB)==binary
        assert verify(R,E,native)==exact_source
        ref=retain_equivalent_and_retire(root,archive_ref,manifest,selected,ledger,case)
        summary=dict(case=case,configuration=cell,endpoint=native_run,restart=restarted,raw_timing=checked_file(root/'result.json',MIB),
                     raw_restart=checked_file(root/'restart-result.json',MIB),exact_file_count=len(ledger),exact_bytes=size,
                     originals=ref,complete_p50_ns=result['p50_ns'],complete_p95_ns=result['p95_ns'],
                     audit_included_p50_ns=percentile('product_plus_audit_ns',50),
                     audit_included_p95_ns=percentile('product_plus_audit_ns',95),
                     phase_median_ns={k:percentile(k,50) for k in ('decode_ns','prepare_ns','commit_with_recovery_ns','delivery_ns')},
                     exact_restart_no_append=True,amortization=result['amortization'])
        report['cells'].append(summary)
        persist(W/f'{case}-outcome.json',summary)
        print(case,json.dumps({k:summary[k] for k in ('complete_p50_ns','complete_p95_ns','exact_file_count')}),flush=True)
    assert sum(row['configuration']['samples'] for row in report['cells'])==512
    assert checked_file(archive,4*MIB)==archive_ref
    assert checked_file(endpoint_receipt,4*MIB)==report['endpoint']
    assert checked_file(custody,MIB)==report['custody']
    assert checked_file(Path(binary_archive['path']),26*MIB)==binary_archive
    assert checked_file(Path(__file__),MIB)==report['controller']
    persist(W/'result.json',report)


if __name__=='__main__':
    main()
