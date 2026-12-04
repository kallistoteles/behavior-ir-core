"""Retain complete current diagnosis inputs and originals with bounded standard transports."""
import gzip,hashlib,io,json,lzma,os,resource,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from run import select_allocation
from source_manifest import verify
from guarded_inventory076 import walk_regular_files
from retention_io068 import sync_retained
from publication076 import git
resource.setrlimit(resource.RLIMIT_CPU,(240,240));resource.setrlimit(resource.RLIMIT_AS,(8*1024**3,8*1024**3));resource.setrlimit(resource.RLIMIT_CORE,(0,0));os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
assert not guarded(P/'active-tree.json').exists();allocation_check(select_allocation(F,'phase52'))
q=json.loads(read(E/'current-native-quality-021.json'));native=verify(R,E,q['files_manifest']);head=git(['rev-parse','HEAD']).decode().strip();assert head=='69477c371f01c26fb270249b267bf6403d982f2f'
stage=guarded(P/'feedback-retention077001');stage.mkdir(mode=0o700,exist_ok=False)
sha=lambda raw:hashlib.sha256(raw).hexdigest();files=[];payloads={}
def add(path,name):
 path=guarded(path);raw=read(path);payload=raw;encoding='raw'
 if path.suffix=='.gz':
  with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:decoded=stream.read(32*1024**2+1)
  assert len(decoded)<=32*1024**2
  if gzip.compress(decoded,compresslevel=1,mtime=0)==raw:payload=decoded;encoding='gzip-level1-mtime0'
 key=sha(payload)+'.payload';payloads.setdefault(key,payload)
 files.append(dict(name=name,source=str(path),mode=path.stat().st_mode&0o777,bytes=len(raw),sha256=sha(raw),encoding=encoding,payload=key,payload_bytes=len(payload),payload_sha256=sha(payload)))
for path in walk_regular_files(P/'feedback077001'):add(path,'work/'+str(path.relative_to(P/'feedback077001')))
for case in ['baseline2','baseline256','trace256']:
 root=P/'tmp'/('feedback077-'+case)
 for path in walk_regular_files(root):add(path,'roots/'+case+'/'+str(path.relative_to(root)))
for name in ['feedback077.py','trace_parse077.py','test_trace_parse077.py',Path(__file__).name]:add(F/'inputs'/name,'controllers/'+name)
for run in ['latency077-feedback001','latency077-trace001']:
 for name in ['receipt.json','stdout.txt','stderr.txt']:add(E/run/name,'runs/'+run+'/'+name)
 for suffix in ['-subject.json','-source-after.json']:add(E/(run+suffix),'runs/'+run+suffix)
for name in ['current-native-quality-021.json',q['files_manifest']['path']]:add(E/name,'source/'+name)
assert len(files)<=512 and sum(len(v) for v in payloads.values())<=32*1024**2
archive=guarded(stage/'inputs.tar.xz')
with tarfile.open(archive,'w:xz') as tar:
 for name,raw in sorted(payloads.items()):
  item=tarfile.TarInfo(name);item.size=len(raw);item.mode=0o600;item.mtime=0;tar.addfile(item,io.BytesIO(raw))
seen=set()
with tarfile.open(archive,'r|xz') as tar:
 for item in tar:
  assert item.name in payloads and item.name not in seen and item.isfile();raw=tar.extractfile(item).read(32*1024**2+1);assert raw==payloads[item.name];seen.add(item.name)
assert seen==payloads.keys()
for row in files:
 payload=payloads[row['payload']];raw=gzip.compress(payload,compresslevel=1,mtime=0) if row['encoding']=='gzip-level1-mtime0' else payload
 assert (len(raw),sha(raw))==(row['bytes'],row['sha256']) and raw==read(Path(row['source']))
result=json.loads(read(P/'feedback077001/corrected-result.json'));manifest=dict(format='core038.current-feedback-retention077.v1',files=files,members=len(payloads),archive_bytes=archive.stat().st_size,archive_sha256=sha(read(archive)),source_git_parent=head,native_source_manifest=q['files_manifest'],whole_product_complete=False)
raw_manifest=(json.dumps(manifest,separators=(',',':'))+'\n').encode();encoded_manifest=gzip.compress(raw_manifest,compresslevel=1,mtime=0)
(stage/'manifest.json').write_bytes(raw_manifest);(stage/'manifest.json.gz').write_bytes(encoded_manifest);(stage/'controller.py').write_bytes(read(Path(__file__)))
index=dict(format=manifest['format'],files=len(files),members=len(payloads),archive_bytes=manifest['archive_bytes'],archive_sha256=manifest['archive_sha256'],manifest_gzip_sha256=sha(encoded_manifest),whole_product_complete=False)
(stage/'index.json').write_text(json.dumps(index,indent=2)+'\n')
sync_retained([archive,stage/'manifest.json',stage/'manifest.json.gz',stage/'index.json',stage/'controller.py'],[stage,stage.parent])
target=guarded(E/'commit-diagnosis-077');prospective=sum(((p.stat().st_size+4095)//4096)*4096 for p in [archive,stage/'manifest.json.gz',stage/'index.json'])+24576
v=os.statvfs(E);assert v.f_bavail*v.f_frsize-prospective>=4009754624
target.mkdir(mode=0o755)
for name in ['inputs.tar.xz','manifest.json.gz','index.json']:
 with guarded(target/name).open('xb') as output:output.write(read(stage/name))
sync_retained([target/name for name in ['inputs.tar.xz','manifest.json.gz','index.json']],[target,E]);verify(R,E,q['files_manifest'])
print(json.dumps(index))
