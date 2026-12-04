"""Retain complete diagnostic products, source frames and all failed attempts."""
import gzip,hashlib,io,json,lzma,os,resource,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from run import select_allocation
from retention_io068 import sync_retained
from guarded_inventory076 import walk_regular_files
import profile_complete078 as profile
from phase_profile_logic import require_closed
sha=lambda raw:hashlib.sha256(raw).hexdigest()


def main():
    resource.setrlimit(resource.RLIMIT_CPU,(240,240));resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3));resource.setrlimit(resource.RLIMIT_CORE,(0,0));os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    allocation_check(select_allocation(F,'phase52'));assert not guarded(P/'active-tree.json').exists();profile.frozen()
    report=json.loads(read(E/'actual-timing-078.json'));assert report['full_original_products_exact'] and len(report['files'])==22
    sources={};add=lambda name,path:sources.__setitem__(name,guarded(path))
    for path in walk_regular_files(profile.ROOT):add('root/'+str(path.relative_to(profile.ROOT)),path)
    for name in ['subject.json','embedded-subject.json','frame.json','controller.py','embedded-controller.py','build-result.json','result.json']:
        add('work/'+name,profile.W/name)
    for path in walk_regular_files(profile.PROJECT):add('project/'+str(path.relative_to(profile.PROJECT)),path)
    assert 'project/profile.exe' in sources;sources.pop('project/profile.exe')
    frame=json.loads(read(profile.W/'frame.json'))
    for row in frame['files']:
        add('native-before/'+row['path'],profile.W/'originals'/row['path']);add('native-after/'+row['path'],profile.original.N/row['path'])
    subject=json.loads(read(profile.W/'subject.json'));embedded=json.loads(read(profile.W/'embedded-subject.json'))
    for row in subject['private_model_inputs']+embedded['extra_model_inputs']:add('models/'+row['path'],profile.W/'models'/row['path'])
    add('models-original-Cargo.toml',profile.models_root/'Cargo.toml')
    for stage in ['failed-build001']:
        for path in walk_regular_files(profile.W/stage):add(stage+'/'+str(path.relative_to(profile.W/stage)),path)
    failed=P/'isolated-profile078001'
    for name in ['controller.py','frame.json','project/Cargo.toml','project/Cargo.lock','project/metadata.command.json','project/metadata.stdout.txt','project/metadata.stderr.txt']:
        add('failed-prepare001/'+name,failed/name)
    runs={'latency078-profile-prepare001':1,'latency078-profile-prepare002':0,'latency078-profile-build001':1,'latency078-embedded-prepare001':0,'latency078-profile-build002':0,'latency078-profile-run001':0,'latency078-profile-finish001':0}
    for name,code in runs.items():
        require_closed(json.loads(read(E/name/'receipt.json')),json.loads(read(E/(name+'-source-after.json'))),{code})
        for path in walk_regular_files(E/name):add('runs/'+name+'/'+str(path.relative_to(E/name)),path)
        for suffix in ['-subject.json','-source-after.json']:add('runs/'+name+suffix,E/(name+suffix))
    for path in walk_regular_files(P/'guarded-storage078001'):add('storage-controls/'+path.name,path)
    for name in ['profile_isolated078.py','profile_complete078.py','guarded_storage078.py','test_guarded_storage078.py','run_guarded078.py','phase_profile_probe.rs','retain_timing078.py']:
        add('controllers/'+name,F/'inputs'/name)
    for name in ['actual-timing-078.json','timing-source-binding-078.json','current-native-quality-021.json',report['source']['path']]:add('source/'+name,E/name)
    payloads={};rows=[]
    for name,path in sorted(sources.items()):
        raw=read(path);payload=raw;encoding='raw'
        if path.suffix=='.gz':
            with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:decoded=stream.read(32*1024**2+1)
            assert len(decoded)<=32*1024**2
            if gzip.compress(decoded,compresslevel=1,mtime=0)==raw:payload=decoded;encoding='gzip-level1-mtime0'
        key=sha(payload)+'.payload';payloads.setdefault(key,payload);assert payloads[key]==payload
        rows.append(dict(name=name,bytes=len(raw),sha256=sha(raw),encoding=encoding,payload=key,payload_bytes=len(payload),payload_sha256=sha(payload)))
    archive=io.BytesIO()
    with tarfile.open(fileobj=archive,mode='w:xz',preset=1) as tar:
        for name,payload in sorted(payloads.items()):
            item=tarfile.TarInfo(name);item.size=len(payload);item.mode=0o600;item.mtime=0;tar.addfile(item,io.BytesIO(payload))
    encoded=archive.getvalue();assert len(encoded)<=1024**2
    manifest=dict(format='core038.complete-products078.v1',files=rows,members=len(payloads),archive_bytes=len(encoded),archive_sha256=sha(encoded),whole_product_complete=False)
    manifest_gzip=gzip.compress((json.dumps(manifest,separators=(',',':'))+'\n').encode(),compresslevel=1,mtime=0)
    index=dict(format=manifest['format'],files=len(rows),members=len(payloads),archive_bytes=len(encoded),archive_sha256=sha(encoded),manifest_gzip_sha256=sha(manifest_gzip),whole_product_complete=False)
    private=guarded(P/'timing-retention078001');private.mkdir(mode=0o700)
    public=guarded(E/'complete-timing-078')
    v=os.statvfs(E);assert v.f_bavail*v.f_frsize-len(encoded)-len(manifest_gzip)-16384>=4009754624
    public.mkdir(mode=0o700)
    for root in [private,public]:
        for name,raw in [('inputs.tar.xz',encoded),('manifest.json.gz',manifest_gzip),('index.json',(json.dumps(index,indent=2)+'\n').encode())]:
            with guarded(root/name).open('xb') as stream:stream.write(raw)
    from check_feedback077 import load_package
    restored,_=load_package(public)
    for name,path in sources.items():assert restored[name]==read(path),name
    assert read(private/'inputs.tar.xz')==read(public/'inputs.tar.xz')
    sync_retained([*list(private.iterdir()),*list(public.iterdir())],[private,private.parent,public,E])
    print(json.dumps(index))


if __name__=='__main__':main()
