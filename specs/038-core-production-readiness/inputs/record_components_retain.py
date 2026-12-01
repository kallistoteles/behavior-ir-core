"""Retain complete closed record-component inputs, binaries and observations."""
import hashlib,json,os,stat,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from endpoint_retain import walk,digest
sha=lambda b:hashlib.sha256(b).hexdigest()
closures=[]
for n in ['record-components-red001','record-components-complete001']:
 rr=read(guarded(E/n/'receipt.json'));r=json.loads(rr);aa=read(guarded(E/(n+'-source-after.json')));a=json.loads(aa)
 assert r['exit_code']==(1 if n=='record-components-red001' else 0) and r['stop_reason'] is None and r['tree_empty'] and r['group_empty'] and not r['leftovers_killed'] and a['source_unchanged']
 closures.append({'run':n,'receipt_sha256':sha(rr),'source_after_sha256':sha(aa),'native_source_manifest':a['manifest']})
paths=[]
for name in ['record-components-red001','record-components-complete001']:
 paths+=list(walk(P/name))
for name in ['record-components-001.json','record_components.py','record_component_subject.rs','record_component_tests.rs','record_component_bench.rs','cleanup116.py']:
 paths.append(F/'inputs'/name)
paths.append(E/'cleanup116-manifest.json')
paths=sorted(set(paths),key=str);entries=[];payloads={}
for p in paths:
 p=guarded(p);size,h=digest(p);mode=stat.S_IMODE(p.stat().st_mode);member=h+'.payload'
 if member in payloads:assert digest(payloads[member])==(size,h)
 else:payloads[member]=p
 entries.append({'path':str(p),'root_id':'private' if p.is_relative_to(P) else 'repository',
  'relative_path':str(p.relative_to(P if p.is_relative_to(P) else R)),'bytes':size,'sha256':h,'mode':mode,'archive_member':member})
out=guarded(E/'record-components-pilot-001');out.mkdir(mode=0o700,exist_ok=False)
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
result={'format':'core038.record-components-retention.v1','entries':entries,'members':members,
 'archive_bytes':size,'archive_sha256':h,'closures':closures,'controller_sha256':sha(read(guarded(Path(__file__)))),
 'scope':'Full auxiliary sources/plan/controller, actual tests-first API failure, five passing discrimination checks, both auxiliary binaries, raw duration arrays, complete49-rlib identity superset, exact immutable root inventory and closed command logs. Native libraries bind the retained temporary038 build explicitly; product source is unchanged. Direct document hashing runs outside the private Store candidate memo and must not be attributed to an established Session. No endpoint/SLO/native-proof/release acceptance.',
 'whole_product_complete':False}
guarded(out/'manifest.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'files':len(entries),'unique_payloads':len(members),'archive_bytes':size,'all_bytes_verified':True,'whole_product_complete':False}))
