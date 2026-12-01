"""Lossless standard tar/xz retention of the recovery/candidate experiments.
Uses the existing gates40 96MiB publication budget, with a 2MiB reserve.
The no-gain cohort, private timing instrumentation and failed controls remain explicit.
"""
import hashlib,json,stat,sys,tarfile
from pathlib import Path
sys.dont_write_bytecode=True
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from invocation_hash_endpoint_compare import strict_closed

def sha(data):return hashlib.sha256(data).hexdigest()
def digest(path):
 path=guarded(path)
 limit=512*1024**2 if path.name in ['endpoint.exe','profile.exe'] else 32*1024**2
 size=path.stat().st_size
 if size>limit:raise ValueError('RecoveryRetentionFileBound')
 h=hashlib.sha256()
 with path.open('rb') as stream:
  for block in iter(lambda:stream.read(65536),b''):h.update(block)
 return size,h.hexdigest()
def walk(path):
 if any(p in ['parameters.bin','compression_prover_key.bin'] for p in path.parts):
  raise ValueError('ProtectedRetentionPath')
 path=guarded(path)
 if path.is_symlink():raise ValueError('RecoveryRetentionSymlink')
 if path.is_dir():
  for child in sorted(path.iterdir()):yield from walk(child)
 elif path.is_file():yield path
 else:raise ValueError('RecoveryRetentionSpecialFile')
def source_manifest(run):
 after_raw=read(guarded(E/(run+'-source-after.json')));after=json.loads(after_raw)
 raw=read(guarded(E/after['manifest']['path']))
 if sha(raw)!=after['manifest']['sha256'] or not after['source_unchanged']:
  raise ValueError('RecoveryRetentionSourceManifest')
 return after_raw,raw,json.loads(raw)
def qualify_sources(root,rows):
 actual={str(p.relative_to(root)) for p in walk(root)}
 if actual!={row['path'] for row in rows}:raise ValueError('RecoveryRetentionSourceInventory')
 for row in rows:
  if digest(root/row['path'])!=(row['bytes'],row['sha256']):
   raise ValueError('RecoveryRetentionSourceChanged:'+row['path'])
def capture_current(stage):
 after,raw,rows=source_manifest('candidate-endpoint033-build001')
 root=guarded(stage/'native033');root.mkdir(mode=0o700)
 guarded(root/'source-after.json').write_bytes(after)
 guarded(root/'source-inputs.json').write_bytes(raw)
 files=guarded(root/'files');files.mkdir(mode=0o700)
 for row in rows:
  relative=Path(row['path'])
  if relative.is_absolute() or '..' in relative.parts:raise ValueError('RecoveryRetentionSourceEscape')
  data=read(guarded(R/relative))
  if (len(data),sha(data))!=(row['bytes'],row['sha256']):raise ValueError('RecoveryRetentionCurrentSource')
  out=guarded(files/relative);out.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
  out.write_bytes(data);out.chmod(0o600)
 qualify_sources(files,rows)
 return root
def verify(stage,manifest):
 if digest(stage/'inputs.tar.xz')!=(manifest['archive_bytes'],manifest['archive_sha256']):
  raise ValueError('RecoveryRetentionArchiveHash')
 with tarfile.open(guarded(stage/'inputs.tar.xz'),'r:xz') as archive:
  if archive.getnames()!=[row['name'] for row in manifest['members']]:raise ValueError('RecoveryRetentionMemberInventory')
  for row in manifest['members']:
   h=hashlib.sha256();size=0
   with archive.extractfile(row['name']) as stream:
    for block in iter(lambda:stream.read(65536),b''):h.update(block);size+=len(block)
   if (size,h.hexdigest())!=(row['bytes'],row['sha256']):raise ValueError('RecoveryRetentionRoundtrip')
 for row in manifest['entries']:
  path=guarded(P/row['private_path'])
  if digest(path)!=(row['bytes'],row['sha256']) or stat.S_IMODE(path.stat().st_mode)!=row['mode']:
   raise ValueError('RecoveryRetentionPrivateChanged')
def main():
 mode=sys.argv[1];stage=guarded(P/'recovery-pilots-retention001')
 if mode=='pack':
  runs=['recovery-endpoint032'+s for s in ['-prepare','-build001','-cell-n256-h8','-restart-n256-h8','-compare002']]
  runs+=['candidate-endpoint033'+s for s in ['-prepare','-build001','-cell-n256-h8','-restart-n256-h8','-compare001']]
  runs+=['recovery-profile032'+s for s in ['-prepare','-build001','-baseline','-profiled','-compare']]
  for run in runs:strict_closed(run)
  _,_,baseline=source_manifest('recovery-endpoint032-build001')
  qualify_sources(guarded(P/'recovery-profile032/native-baseline'),baseline)
  subject=json.loads(read(guarded(P/'recovery-profile032/subject.json')))
  qualify_sources(guarded(P/'recovery-profile032/native-profiled'),subject['profiled_inputs'])
  stage.mkdir(mode=0o700,exist_ok=False)
  guarded(stage/'controller.py').write_bytes(read(guarded(Path(__file__))))
  roots=[capture_current(stage),P/'recovery-profile032',P/'recovery-compare-attempt001',
   P/'candidate-memo-compile-attempt001',P/'candidate-memo-compile-attempt002',P/'candidate-scope-fixture-attempt001',
   P/'tmp/recovery-profile032-baseline',P/'tmp/recovery-profile032-profiled']
  for project,prefix in [('032','recovery'),('033','candidate')]:
   roots.extend([P/('endpoint-projects/endpoint'+project),P/('tmp/endpoint-endpoint'+project+'-n256-h8'),P/(prefix+'-endpoint'+project+'-comparison')])
  context=guarded(stage/'context');context.mkdir(mode=0o700)
  for rel in ['inputs/performance-recovery-pilot-001.json','inputs/performance-candidate-pilot-001.json',
   'inputs/recovery-cost-profile-plan001.json','inputs/recovery_cost_profile.py',
   'inputs/recovery_endpoint_compare.py','inputs/candidate_endpoint_compare.py',
   'inputs/endpoint_baseline.py','inputs/endpoint_hash_compare.py','inputs/endpoint_retain.py',
   'inputs/performance-baseline-001.json','contracts/recovery-work-reuse.md','contracts/candidate-reuse.md']:
   out=guarded(context/rel);out.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
   out.write_bytes(read(guarded(F/rel)));out.chmod(0o600)
  roots.append(context);rows=[];unique={}
  for root in roots:
   for path in walk(root):
    size,dig=digest(path);row={'private_path':str(path.relative_to(P)),'bytes':size,'sha256':dig,
     'mode':stat.S_IMODE(path.stat().st_mode),'archive_member':dig+'.payload'}
    rows.append(row);unique.setdefault(dig,row)
  members=[]
  with tarfile.open(guarded(stage/'inputs.tar.xz'),'w:xz',preset=6) as archive:
   for dig,row in sorted(unique.items()):
    path=guarded(P/row['private_path'])
    if digest(path)!=(row['bytes'],dig):raise ValueError('RecoveryRetentionInputChanged')
    info=tarfile.TarInfo(row['archive_member']);info.size=row['bytes'];info.mode=0o600;info.mtime=0
    with path.open('rb') as stream:archive.addfile(info,stream)
    members.append({'name':info.name,'bytes':row['bytes'],'sha256':dig})
  size,dig=digest(stage/'inputs.tar.xz')
  manifest={'format':'core038.recovery-pilots-retention.v1','entries':rows,'members':members,
   'controller_sha256':sha(read(guarded(Path(__file__)))),'archive_bytes':size,'archive_sha256':dig,
   'whole_product_complete':False,'scope':'Complete032 no-gain and033 improved endpoint cohorts, independent restarts, private two-operation inclusive timing diagnosis, full distinct native sources/executables/projects, original products/comparisons and failed-control source captures. Standard tar/xz duplicate-payload deduplication; no compiled dependency cache.'}
  guarded(stage/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 elif mode=='publish':
  strict_closed('recovery-pilots-retain001');manifest=json.loads(read(guarded(stage/'manifest.json')))
  if manifest['controller_sha256']!=sha(read(guarded(Path(__file__)))):raise ValueError('RecoveryRetentionControllerChanged')
 else:raise ValueError('RecoveryRetentionMode')
 verify(stage,manifest)
 if mode=='publish':
  seen=set();size=0
  for path in walk(F):
   s=path.stat();identity=(s.st_dev,s.st_ino)
   if identity not in seen:seen.add(identity);size+=s.st_size
  needed=sum(guarded(stage/n).stat().st_size for n in ['inputs.tar.xz','manifest.json','controller.py'])
  if size+needed+2*1024**2>96*1024**2:raise ValueError('RecoveryRetentionEvidenceHeadroom')
  out=guarded(E/'recovery-pilots-001');out.mkdir(exist_ok=False)
  for name in ['inputs.tar.xz','manifest.json','controller.py']:
   data=read(guarded(stage/name));guarded(out/name).write_bytes(data)
   if read(guarded(out/name))!=data:raise ValueError('RecoveryRetentionPublication')
  verify(out,manifest)
 print(json.dumps({'mode':mode,'files':len(manifest['entries']),'members':len(manifest['members']),
  'archive_bytes':manifest['archive_bytes'],'whole_product_complete':False}))
if __name__=='__main__':main()
