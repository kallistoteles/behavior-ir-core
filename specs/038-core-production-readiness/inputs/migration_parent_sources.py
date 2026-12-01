"""Retain complete native source versions for the migration and delivery checks."""
import gzip,hashlib,io,json,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):
 p=guarded(p)
 if not p.exists():p=guarded(p.with_name(p.name+'.gz'))
 raw=read(p)
 if p.suffix=='.gz':
  with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:raw=stream.read(32*1024**2+1)
 if len(raw)>32*1024**2:raise ValueError('MigrationSourceDecodeBound')
 return raw,json.loads(raw)
previous_raw,previous=load(E/'session-documents-sources-001/index.json')
known=set();archives=[]
for base in previous['archives']:
 raw,m=load(F/base['manifest']);assert sha(raw)==base['decoded_manifest_sha256']
 archive=guarded((F/base['manifest']).parent/'inputs.tar.xz');encoded=read(archive)
 assert len(encoded)==m['archive_bytes']==base['archive_bytes'] and sha(encoded)==m['archive_sha256']==base['archive_sha256']
 known.update((v['bytes'],v['sha256']) for v in m['entries']);archives.append(base)
for v in previous['new_sources']:
 raw=read(guarded(E/'session-documents-sources-001'/v['retained_path']))
 assert len(raw)==v['bytes'] and sha(raw)==v['sha256'];known.add((len(raw),sha(raw)))
out=guarded(E/'migration-parent-sources-001');out.mkdir(exist_ok=False)
paths=[R/p for p in ['crates/behavior-store/src/store.rs','crates/behavior-store/tests/prepared_migration_parent.rs',
 'crates/behavior-cli/tests/cli_delivery.rs','consumer/tests/session.rs']]
paths += [P/p for p in ['migration-parent-fixture001/prepared_migration_parent.rs',
 'migration-parent-fixture002/prepared_migration_parent.rs','migration-parent-red003/store.rs',
 'migration-parent-red003/prepared_migration_parent.rs','migration-parent-green001/prepared_migration_parent.rs',
 'public-delivery-cli001/cli_delivery.rs']]
sources=[]
for p in paths:
 raw=read(guarded(p));dig=sha(raw);key=(len(raw),dig)
 if key in known:continue
 target=guarded(out/(dig+'.rs'));target.write_bytes(raw);assert read(target)==raw
 sources.append({'retained_path':target.name,'original_path':str(p),'bytes':len(raw),'sha256':dig});known.add(key)
runs=[]
for run in ['migration-parent-red001','migration-parent-red002','migration-parent-red003',
 'migration-parent-green001','migration-parent-green002','migration-parent-scoped001',
 'migration-parent-clippy001','migration-parent-clippy002','migration-parent-inventory001',
 'migration-parent-inventory-controls001','migration-parent-workspace-prepare001',
 'public-delivery-cli001','migration-parent-consumer-prepare001','public-delivery-consumer001',
 'migration-parent-inventory002','migration-parent-inventory-controls002','canonical-028']:
 araw,a=load(E/(run+'-source-after.json'));mraw,refs=load(E/a['manifest']['path']);rraw,r=load(E/run/'receipt.json')
 assert sha(mraw)==a['manifest']['sha256'] and len(mraw)==a['manifest']['bytes'] and a['source_unchanged']
 assert r['tree_empty'] and r['group_empty'] and not r['leftovers_killed']
 missing=[v for v in refs if (v['bytes'],v['sha256']) not in known]
 if missing:raise ValueError('UnretainedMigrationSource:'+str(missing))
 runs.append({'run':run,'inputs':len(refs),'all_source_bytes_retained':True,'source_manifest':a['manifest'],
 'receipt_sha256':sha(rraw),'source_after_sha256':sha(araw),'exit_code':r['exit_code'],'stop_reason':r['stop_reason']})
result={'format':'core038.migration-delivery-source-retention.v1','archives':archives,
 'previous_source_index':{'path':'evidence/session-documents-sources-001/index.json','sha256':sha(previous_raw)},
 'new_sources':sources,'runs':runs,'controller_sha256':sha(read(guarded(Path(__file__)))),
 'scope':'All complete native input lists match exact retained complete bytes, not source hashes alone. Historical standard archives and their manifests are checked; prior plain source payloads are rehashed. Fixture reds, genuine silent-rebase red, successful variants and the Clippy pre-start ArtifactGrowthLimit remain distinct. The earlier CLI test variant remains retained; the final variant establishes its temporary-root cleanup guard only after exclusive creation. Native source retention is not P1-P8 or whole-product adequacy.',
 'whole_product_complete':False}
guarded(out/'index.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'runs':len(runs),'additional_exact_source_files':len(sources),'all_source_bytes_retained':True}))
