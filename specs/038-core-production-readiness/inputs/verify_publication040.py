"""Read-only current normal-source and catalog publication fence."""
import gzip,hashlib,io,json,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');G='/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from source_manifest import verify
from endpoint_baseline import executable_digest
mode=sys.argv[1];assert mode in ['before','after']
quality=json.loads(read(guarded(E/'current-native-quality-015.json')));verify(R,E,quality['files_manifest'])
refs=json.loads(read(guarded(E/quality['files_manifest']['path'])))
tree=subprocess.check_output([G,'ls-tree','-r','-z','HEAD','--','crates','scripts','consumer','tests','schema','.github','api','.cargo','ARCHITECTURE.md','README.md','rustfmt.toml','.rustfmt.toml','rust-toolchain.toml','Cargo.toml','Cargo.lock','docs/production.md'],cwd=R)
blobs={}
for row in tree.split(b'\0'):
 if row:
  header,path=row.split(b'\t',1);blobs[path.decode()]=header.split()[2].decode()
for row in refs:
 raw=read(guarded(R/row['path']))
 if mode=='before' and row['path']=='crates/behavior-store/src/journal.rs':
  old=read(guarded(E/'boundary-coverage-source-001/before.rs'));assert raw==read(guarded(E/'boundary-coverage-source-001/green.rs')) and raw.split(b'\nmod tests {')[0]==old.split(b'\nmod tests {')[0];raw=old
 elif mode=='before' and row['path']=='crates/behavior-store/tests/session_protocol.rs':
  old=read(guarded(E/'session-fork-source-001/before.rs'));assert raw==read(guarded(E/'session-fork-source-001/after.rs')) and raw.startswith(old);raw=old
 assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blobs[row['path']]
with gzip.GzipFile(fileobj=io.BytesIO(read(guarded(F/'coverage.json.gz')))) as stream:raw=stream.read(32*1024**2+1)
assert len(raw)<=32*1024**2
count=0
def check(value):
 global count
 if isinstance(value,dict):
  if {'path','bytes','sha256'}<=value.keys():
   p=Path(value['path']);assert not p.is_absolute() and '..' not in p.parts
   raw=read(guarded(R/p));assert len(raw)==value['bytes'] and hashlib.sha256(raw).hexdigest()==value['sha256'];count+=1
  for v in value.values():check(v)
 elif isinstance(value,list):
  for v in value:check(v)
check(json.loads(raw));assert count==181
for app in quality['compiled_applications']:assert executable_digest(Path(app['path']))==app['sha256']
assert executable_digest(P/'endpoint-projects/endpoint037memo/endpoint.exe')=='b84cfa05c0aae892cf10231da277319c81744183ab48e4027bb7e5d2bd629878'
print(json.dumps({'mode':mode,'native_hashes_and_HEAD_blobs':len(refs),'catalog_refs':count,'normal_applications_unchanged':True,'normal_benchmark_unchanged':True}))
