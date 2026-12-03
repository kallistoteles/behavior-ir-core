"""Preserve explicitly scoped closed test executables one at a time."""
import gzip,hashlib,io,json,os,re,resource,stat,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guard_owned_path
from phase_profile_logic import require_closed
from retention_io068 import sync_retained
from source_manifest import verify
quality=json.loads(read(F/'evidence/current-native-quality-019.json'))
assert len(verify(R,F/'evidence',quality['files_manifest']))==1631
resource.setrlimit(resource.RLIMIT_CPU, (60, 60))
resource.setrlimit(resource.RLIMIT_AS, (512 * 1024**2, 512 * 1024**2))
label=sys.argv[1];count=int(sys.argv[2]);assert re.fullmatch('[a-z0-9-]+',label) and 1<=count<=50
assert not guard_owned_path(P/'active-tree.json').exists()
r=json.loads(read(guard_owned_path(E/'canonical-046/receipt.json')));a=json.loads(read(guard_owned_path(E/'canonical-046-source-after.json')))
require_closed(r,a,{0})
paths=subprocess.check_output(['/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git','ls-files','-z','--','crates/*/tests/*.rs'],cwd=R).decode().split('\0');stems={Path(x).stem.replace('-','_') for x in paths if x};selected=[]
for p in guard_owned_path(P/'target/debug/deps').iterdir():
 match=re.fullmatch('([A-Za-z0-9_]+)-([a-f0-9]{16})',p.name)
 if not match or match[1] not in stems:continue
 p=guard_owned_path(p);s=p.lstat()
 if stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1 and s.st_mode&0o111 and 1024**2<=s.st_size<=32*1024**2:selected.append((s.st_size,p,s))
selected=sorted(selected,key=lambda x:(-x[0],str(x[1])))[:count];assert len(selected)==count
stage=guard_owned_path(P/('test-executable-preservation-'+label));stage.mkdir(mode=0o700,exist_ok=False);(stage/'controller.py').write_bytes(read(guard_owned_path(Path(__file__))))
rows=[]
for i,(size,p,s) in enumerate(selected):
 raw=read(p);rows.append({'path':str(p.relative_to(P)),'bytes':size,'sha256':hashlib.sha256(raw).hexdigest(),'gzip_path':str(stage/(str(i)+'.gz')),'mode':stat.S_IMODE(s.st_mode),'uid':s.st_uid,'gid':s.st_gid,'mtime_ns':s.st_mtime_ns,'atime_ns':s.st_atime_ns,'inode':s.st_ino,'device':s.st_dev})
plan={'format':'core038.closed-test-executable-preservation.v1','rows':rows,'controller_sha256':hashlib.sha256(read(guard_owned_path(Path(__file__)))).hexdigest(),'scope':'Only explicit tracked integration-test stems, closed single-link owned executable caches. Complete standard gzip is flushed, directory-synced and roundtrip-verified before each unlink. Main CLI/consumer/endpoint binaries, libraries/probes, sources/proofs/SDKs and protected files are excluded. Restore exact bytes/mode/owner/mtime/atime before old cache-sensitive consumers.'};(stage/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');saved=[]
for row in rows:
 p=guard_owned_path(P/row['path']);raw=read(p);assert hashlib.sha256(raw).hexdigest()==row['sha256'];encoded=gzip.compress(raw,compresslevel=1,mtime=0);target=guard_owned_path(Path(row['gzip_path']))
 with target.open('xb') as stream:stream.write(encoded);stream.flush();os.fsync(stream.fileno())
 sync_retained([target,stage/'plan.json',stage/'controller.py'],[stage,stage.parent])
 with gzip.GzipFile(fileobj=io.BytesIO(read(target))) as stream:assert stream.read(32*1024**2+1)==raw
 s=p.lstat();assert (s.st_ino,s.st_dev,s.st_nlink)==(row['inode'],row['device'],1);assert hashlib.sha256(read(p)).hexdigest()==row['sha256'];p.unlink();directory=os.open(p.parent,os.O_DIRECTORY);os.fsync(directory);os.close(directory);saved.append({'path':row['path'],'gzip_bytes':len(encoded),'gzip_sha256':hashlib.sha256(encoded).hexdigest()})
result={'format':'core038.closed-test-executable-preservation-result.v1','files':len(rows),'bytes_reclaimed':sum(x['bytes'] for x in rows)-sum(x['gzip_bytes'] for x in saved),'all_original_bytes_preserved':True,'validation_acceptance':False,'rows':saved};(stage/'result.json').write_text(json.dumps(result,indent=2)+'\n');guard_owned_path(E/('test-executable-preservation-'+label+'-plan.json')).write_bytes(read(stage/'plan.json'));guard_owned_path(E/('test-executable-preservation-'+label+'-result.json')).write_bytes(read(stage/'result.json'));print(json.dumps({k:result[k] for k in ['files','bytes_reclaimed','all_original_bytes_preserved','validation_acceptance']}))
