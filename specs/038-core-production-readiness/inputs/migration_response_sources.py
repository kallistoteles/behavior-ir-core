"""Retain complete native source versions for original migration response integration."""
import gzip,hashlib,io,json,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
sha=lambda b:hashlib.sha256(b).hexdigest()
protected={'parameters.bin','compression_prover_key.bin'}
def load(p):
 p=guarded(p)
 if not p.exists():p=guarded(p.with_name(p.name+'.gz'))
 raw=read(p)
 if p.suffix=='.gz':
  with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:raw=stream.read(32*1024**2+1)
 if len(raw)>32*1024**2:raise ValueError('MigrationResponseSourceBound')
 return raw,json.loads(raw)
known=set();previous=[];archives=[]
for name in ['invocation-pilots-001','recovery-pilots-001']:
 raw,m=load(E/name/'manifest.json.gz');archive=read(guarded(E/name/'inputs.tar.xz'))
 assert len(archive)==m['archive_bytes'] and sha(archive)==m['archive_sha256']
 archives.append({'manifest':'evidence/'+name+'/manifest.json.gz','decoded_manifest_sha256':sha(raw),'archive_bytes':len(archive),'archive_sha256':sha(archive)})
 known.update((v['bytes'],v['sha256']) for v in m['entries'])
for name in ['session-documents-sources-001','migration-parent-sources-001','migration-retry-sources-001']:
 raw,index=load(E/name/'index.json');previous.append({'path':'evidence/'+name+'/index.json','sha256':sha(raw)})
 for v in index['new_sources']:
  data=read(guarded(E/name/v['retained_path']));assert len(data)==v['bytes'] and sha(data)==v['sha256']
  known.add((len(data),sha(data)))
paths=[R/p for p in ['crates/behavior-store/src/recovery.rs','crates/behavior-store/src/journal.rs',
 'crates/behavior-store/src/store/session.rs','crates/behavior-store/src/store/session/migration.rs',
 'crates/behavior-store/tests/migration_response.rs','crates/behavior-engine/src/lib.rs',
 'consumer/tests/session.rs','api/engine-surface.txt','docs/production.md']]
for directory in guarded(P).iterdir():
 if directory.name in protected or not directory.name.startswith('migration-response-'):continue
 directory=guarded(directory)
 if not directory.is_dir():continue
 for p in directory.iterdir():
  if p.name in protected or p.suffix not in {'.rs','.txt','.md'}:continue
  p=guarded(p)
  if p.is_file():paths.append(p)
sources=[];payloads={}
for p in paths:
 if any(c in protected for c in p.parts):raise ValueError('ProtectedSourcePath')
 raw=read(guarded(p));dig=sha(raw);key=(len(raw),dig)
 if key in known:continue
 name=dig+p.suffix;payloads[name]=raw
 sources.append({'retained_path':name,'original_path':str(p),'bytes':len(raw),'sha256':dig});known.add(key)
names=[]
for p in guarded(E).iterdir():
 if p.name in protected:continue
 if p.name.endswith('-source-after.json'):
  n=p.name[:-len('-source-after.json')]
  if n.startswith(('migration-response-','evidence128-','allocation-phase18-')) or n=='canonical-030':names.append(n)
assert 'canonical-030' in names and 'migration-response-integrity-red001' in names
runs=[]
for run in sorted(names):
 araw,a=load(E/(run+'-source-after.json'));mraw,refs=load(E/a['manifest']['path']);rraw,r=load(E/run/'receipt.json')
 assert len(mraw)==a['manifest']['bytes'] and sha(mraw)==a['manifest']['sha256'] and a['source_unchanged']
 assert r['tree_empty'] and r['group_empty'] and not r['leftovers_killed']
 missing=[v for v in refs if (v['bytes'],v['sha256']) not in known]
 if missing:raise ValueError('UnretainedMigrationResponseSource:'+str(missing))
 runs.append({'run':run,'inputs':len(refs),'all_source_bytes_retained':True,'source_manifest':a['manifest'],'receipt_sha256':sha(rraw),'source_after_sha256':sha(araw),'exit_code':r['exit_code'],'stop_reason':r['stop_reason']})
out=guarded(E/'migration-response-sources-001');out.mkdir(exist_ok=False)
for name,raw in payloads.items():
 target=guarded(out/name);target.write_bytes(raw);assert read(target)==raw
result={'format':'core038.migration-response-source-retention.v1','archives':archives,'previous_source_indices':previous,'new_sources':sources,'runs':runs,'controller_sha256':sha(read(guarded(Path(__file__)))),'scope':'Every complete native input table matches full retained bytes, not hashes alone. Distinct API, original support relabeling, fixture, syntax, invalid target and profile/allocation failures remain failures. Clippy002 is compile-only and its JSON/string comparison was replaced with the exact serialized-text comparison before runtime acceptance. Original Core/Store semantics and immutable host-storage premise remain the owners. This establishes source retention, not complete native/P1-P8/Safety, performance or independent release acceptance.','whole_product_complete':False}
guarded(out/'index.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'runs':len(runs),'additional_exact_source_files':len(sources),'all_source_bytes_retained':True}))
