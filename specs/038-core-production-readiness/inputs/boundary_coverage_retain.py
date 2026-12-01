"""Retain closed boundary/protocol source versions and resource-control bootstrap evidence."""
import hashlib,json,os,stat,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from endpoint_retain import walk,digest
sha=lambda b:hashlib.sha256(b).hexdigest()
closures=[]
expected={
 'boundary-coverage-red001':(101,None),
 'boundary-coverage-green001':(0,None),
 'boundary-coverage-inventory-red001':(None,'ArtifactGrowthLimit'),
 'evidence160-red001':(1,None),'evidence160-green001':(0,None),
 'boundary-coverage-inventory-red002':(1,None),
 'boundary-coverage-inventory-collect001':(0,None),
 'session-fork-green001':(0,None),
 'boundary-coverage-inventory-collect002':(0,None),
 'boundary-coverage-inventory-green001':(0,None),
 'canonical-033':(-9,'WallLimit'),
 'allocation-phase21-green':(0,None),'canonical-034':(0,None)}
for n,(code,stop) in expected.items():
 rr=read(guarded(E/n/'receipt.json'));r=json.loads(rr);aa=read(guarded(E/(n+'-source-after.json')));v=json.loads(aa)
 assert r['exit_code']==code and r['stop_reason']==stop and r['tree_empty'] and r['group_empty'] and not r['leftovers_killed'] and v['source_unchanged']
 closures.append({'run':n,'receipt_sha256':sha(rr),'source_after_sha256':sha(aa),'native_source_manifest':v['manifest'],'exit_code':code,'stop_reason':stop})
paths=[]
for name in ['boundary-coverage-source001','evidence160-red001','allocation-phase21-red']:
 paths+=list(walk(P/name))
for name in ['boundary-coverage-source-001','session-fork-source-001']:
 paths+=list(walk(E/name))
for name in ['run.py','test_evidence160.py','profile-production-evidence160.json','resource-amendment-006.json',
 'allocation-phase21.json','allocation-phase21.md','test_allocation_phase21.py',
 'boundary-coverage-001.json','session-fork-001.json','boundary_coverage_quality.py','cleanup117.py','cleanup118.py']:
 paths.append(F/'inputs'/name)
for name in ['journal.md','session.md','recovery.md']:paths.append(F/'contracts'/name)
paths += [R/'crates/behavior-store/src/journal.rs',R/'crates/behavior-store/tests/session_protocol.rs',F/'coverage.json.gz']
paths += [E/'cleanup117-manifest.json',E/'cleanup118-manifest.json']
paths=sorted(set(paths),key=str);entries=[];payloads={}
for p in paths:
 p=guarded(p);size,h=digest(p);mode=stat.S_IMODE(p.stat().st_mode);member=h+'.payload'
 if member in payloads:assert digest(payloads[member])==(size,h)
 else:payloads[member]=p
 entries.append({'path':str(p),'root_id':'private' if p.is_relative_to(P) else 'repository',
  'relative_path':str(p.relative_to(P if p.is_relative_to(P) else R)),'bytes':size,'sha256':h,'mode':mode,'archive_member':member})
out=guarded(E/'boundary-coverage-pilot-001');out.mkdir(mode=0o700,exist_ok=False)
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
result={'format':'core038.boundary-coverage-retention.v1','entries':entries,'members':members,
 'archive_bytes':size,'archive_sha256':h,'closures':closures,'controller_sha256':sha(read(guarded(Path(__file__)))),
 'scope':'Full original/red/green journal and original/final Session source, complete catalog versions, executed old controller variants, prospective resource/allocation inputs and tests, lightweight phase21 bootstrap probe and its exact old target driver, final two native test files and current controller/contracts. All thirteen supervised run input tables/closure outcomes are bound, with quota no-start, genuine coverage red, stale inventory red, missing selectors and incomplete canonical033 kept distinct. Every original byte/hash/mode and archive member is verified. Full native/Safety/P1-P8/performance/release readiness is not implied.',
 'whole_product_complete':False}
guarded(out/'manifest.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'files':len(entries),'unique_payloads':len(members),'archive_bytes':size,'all_bytes_verified':True,'whole_product_complete':False}))

