"""Lossless standard archive of both closed physical-check timing cohorts and sources."""
import hashlib,json,os,stat,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from endpoint_retain import walk,digest
sha=lambda b:hashlib.sha256(b).hexdigest()
closures=[]
for n in ['publication-check-once-build001','constructed-history-base-prepare001','constructed-history-base-cell001','constructed-history-base-restart001','constructed-history-candidate-build001','constructed-history-candidate-cell001','constructed-history-candidate-restart001','constructed-history-compare001','commit-syscall-diagnosis002']:
 rr=read(guarded(E/n/'receipt.json'));r=json.loads(rr);aa=read(guarded(E/(n+'-source-after.json')));a=json.loads(aa)
 assert r['exit_code']==0 and r['stop_reason'] is None and r['tree_empty'] and r['group_empty'] and not r['leftovers_killed'] and a['source_unchanged']
 closures.append({'run':n,'receipt_sha256':sha(rr),'source_after_sha256':sha(aa),'native_source_manifest':a['manifest']})
paths=[]
for project in ['endpoint037base','endpoint037memo']:
 paths+=list(walk(P/'endpoint-projects'/project))
 paths+=list(walk(P/'tmp'/('endpoint-'+project+'-n256-h8')))
for name in ['constructed-history-api-red001','constructed-history-red002','constructed-history-red003','constructed-history-green001','commit-syscall-diagnosis-red001','commit-syscall-diagnosis001']:
 paths+=list(walk(P/name))
paths += list(walk(P/'tmp/endpoint-syscall037-n256-h8'))
paths += [R/'crates/behavior-store/src/store.rs',R/'crates/behavior-store/tests/history_identity_reuse.rs']
paths=sorted(set(paths),key=str);entries=[];payloads={}
for p in paths:
 p=guarded(p);size,h=digest(p);mode=stat.S_IMODE(p.stat().st_mode);member=h+'.payload'
 if member in payloads:assert digest(payloads[member])==(size,h)
 else:payloads[member]=p
 entries.append({'path':str(p),'root_id':'private' if p.is_relative_to(P) else 'repository',
  'relative_path':str(p.relative_to(P if p.is_relative_to(P) else R)),'bytes':size,'sha256':h,'mode':mode,'archive_member':member})
out=guarded(E/'constructed-history-pilot-001');out.mkdir(mode=0o700,exist_ok=False)
archive=guarded(out/'inputs.tar.xz');members=[]
with tarfile.open(archive,'w:xz') as tar:
 for name,p in sorted(payloads.items()):
  size,h=digest(p);info=tarfile.TarInfo(name);info.size=size;info.mode=0o600;info.mtime=0
  with guarded(p).open('rb') as stream:tar.addfile(info,stream)
  members.append({'name':name,'bytes':size,'sha256':h})
with tarfile.open(archive,'r:xz') as tar:
 assert tar.getnames()==[v['name'] for v in members]
 for v in members:
  count=0;h=hashlib.sha256()
  with tar.extractfile(v['name']) as stream:
   for block in iter(lambda:stream.read(65536),b''):count+=len(block);h.update(block)
  assert count==v['bytes'] and h.hexdigest()==v['sha256']
for v in entries:
 p=guarded(Path(v['path']));assert digest(p)==(v['bytes'],v['sha256']) and stat.S_IMODE(p.stat().st_mode)==v['mode']
size,h=digest(archive)
result={'format':'core038.constructed-history-pilot-retention.v1','entries':entries,'members':members,
 'archive_bytes':size,'archive_sha256':h,'closures':closures,'controller_sha256':sha(read(guarded(Path(__file__)))),
 'scope':'Both complete frozen projects, distinct executables/build logs, all original timing/journal/support/response/restart files, and complete before/after native source versions. Standard tar/xz with exact byte/hash/mode mapping; every member and private file rechecked. The baseline build is explicitly reused from published036, while both measurement roots are fresh and the candidate is newly compiled. This also retains the small whole-cohort syscall diagnostic and the failed controller/test source versions. Quantiles remain diagnostic; no result is replaced or promoted.',
 'whole_product_complete':False}
guarded(out/'manifest.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'files':len(entries),'unique_payloads':len(members),'archive_bytes':size,'all_bytes_verified':True,'whole_product_complete':False}))
