"""Build a self-contained Git pack containing only explicitly owned changed blobs."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from retention_io068 import sync_retained
G='/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git'
PACK_LIMIT=768*1024

def validate_pack_size(pack_bytes,index_bytes):
 if any(type(n) is not int or n<0 for n in [pack_bytes,index_bytes]) or pack_bytes+index_bytes>PACK_LIMIT:
  raise ValueError('PublicationPackBound')

def install_owned_blobs(updates,work):
 from publication092_retry import owned,git,FLOOR
 stage=guarded(P/('publication-pack092-'+work.name));stage.mkdir(mode=0o700,exist_ok=False)
 objects=guarded(stage/'objects');objects.mkdir(mode=0o700)
 env=dict(os.environ,GIT_OBJECT_DIRECTORY=str(objects));env.pop('GIT_ALTERNATE_OBJECT_DIRECTORIES',None)
 command=[G,'-c','gc.auto=0','-c','maintenance.auto=false','-c','pack.threads=1','-c','pack.windowMemory=64m','-c','pack.deltaCacheSize=32m']
 def private_git(args,data=None,output=None):
  child=subprocess.run(command+args,cwd=R,env=env,input=data,stdout=output if output is not None else subprocess.PIPE,stderr=subprocess.PIPE,timeout=120)
  if child.returncode:raise RuntimeError(child.stderr.decode())
  return child.stdout
 blobs={};inputs={}
 for row in updates:
  assert owned(row['path'])
  if row['mode']=='0':continue
  raw=read(R/row['path']);assert (len(raw),hashlib.sha256(raw).hexdigest())==(row['bytes'],row['sha256'])
  blobs[row['blob']]=len(raw);inputs[row['blob']]=row
 missing={}
 for line in git(['cat-file','--batch-check'],('\n'.join(sorted(blobs))+'\n').encode()).decode().splitlines():
  fields=line.split()
  if fields[1]=='missing':missing[fields[0]]=blobs[fields[0]]
  else:assert fields[1]=='blob' and int(fields[2])==blobs[fields[0]]
 for oid,row in inputs.items():
  raw=read(R/row['path']);assert (len(raw),hashlib.sha256(raw).hexdigest())==(row['bytes'],row['sha256'])
  args=['hash-object']+(['-w'] if oid in missing else [])+['--stdin']
  assert private_git(args,raw).decode().strip()==oid
 if not missing:
  result=dict(objects=0,existing_objects=len(blobs),pack_bytes=0,index_bytes=0,only_explicit_owned_changed_blobs=True,unrelated_index_contents_included=False)
  target=guarded(work/'pack-result.json');target.write_text(json.dumps(result,indent=2)+'\n');sync_retained([target],[work]);return result
 pack=guarded(stage/'objects.pack');index=guarded(stage/'objects.idx')
 with pack.open('xb') as stream:
  private_git(['pack-objects','--stdout','--window=50','--depth=20'],('\n'.join(sorted(missing))+'\n').encode(),stream)
  stream.flush();os.fsync(stream.fileno())
 pack_id=private_git(['index-pack','--index-version=2','-o',str(index),str(pack)]).decode().strip()
 validate_pack_size(pack.stat().st_size,index.stat().st_size)
 assert len(pack_id)==40 and all(c in '0123456789abcdef' for c in pack_id)
 rows=private_git(['show-index'],read(index)).decode().splitlines();assert {row.split()[1] for row in rows}==missing.keys()
 directory=Path(git(['rev-parse','--git-path','objects/pack']).decode().strip())
 directory=guarded(directory if directory.is_absolute() else R/directory)
 v=os.statvfs(directory);assert v.f_bavail*v.f_frsize-sum(p.stat().st_size+4096 for p in [pack,index])-65536>=FLOOR
 files=[]
 for source,suffix in [(index,'.idx'),(pack,'.pack')]:
  destination=guarded(directory/('pack-'+pack_id+suffix));temporary=guarded(directory/('publication092-'+pack_id+suffix+'.tmp'))
  raw=read(source)
  if destination.exists():assert read(destination)==raw
  else:
   with temporary.open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
   assert read(temporary)==raw;os.replace(temporary,destination)
  files.append(destination)
 sync_retained(files,[directory]);checks=git(['cat-file','--batch-check'],('\n'.join(sorted(blobs))+'\n').encode()).decode().splitlines()
 assert len(checks)==len(blobs)
 for check in checks:
  oid,kind,size=check.split();assert kind=='blob' and int(size)==blobs[oid]
 result=dict(objects=len(missing),existing_objects=len(blobs)-len(missing),pack_id=pack_id,pack_bytes=pack.stat().st_size,index_bytes=index.stat().st_size,pack_sha256=hashlib.sha256(read(pack)).hexdigest(),only_explicit_owned_changed_blobs=True,unrelated_index_contents_included=False)
 target=guarded(work/'pack-result.json');target.write_text(json.dumps(result,indent=2)+'\n');sync_retained([target],[work])
 return result
