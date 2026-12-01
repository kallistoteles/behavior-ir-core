"""Complete source retention for exact original migration acceptance controls."""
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
 if len(raw)>32*1024**2:raise ValueError('RetrySourceDecodeBound')
 return raw,json.loads(raw)
known=set();previous=[];archives=[]
for name in ['invocation-pilots-001','recovery-pilots-001']:
 raw,m=load(E/name/'manifest.json.gz');archive=read(guarded(E/name/'inputs.tar.xz'))
 assert len(archive)==m['archive_bytes'] and sha(archive)==m['archive_sha256']
 archives.append({'manifest':'evidence/'+name+'/manifest.json.gz','decoded_manifest_sha256':sha(raw),
 'archive_bytes':len(archive),'archive_sha256':sha(archive)})
 known.update((v['bytes'],v['sha256']) for v in m['entries'])
for name in ['session-documents-sources-001','migration-parent-sources-001']:
 raw,index=load(E/name/'index.json');previous.append({'path':'evidence/'+name+'/index.json','sha256':sha(raw)})
 for v in index['new_sources']:
  data=read(guarded(E/name/v['retained_path']));assert len(data)==v['bytes'] and sha(data)==v['sha256']
  known.add((len(data),sha(data)))
out=guarded(E/'migration-retry-sources-001');out.mkdir(exist_ok=False)
paths=[R/p for p in ['crates/behavior-store/src/store.rs','crates/behavior-store/tests/prepared_migration_parent.rs',
 'crates/behavior-store/tests/trusted_governance.rs']]
paths += [P/p for p in ['migration-retry-red001/store.rs','migration-retry-red001/prepared_migration_parent.rs',
 'migration-retry-red003/store.rs','migration-retry-red003/prepared_migration_parent.rs',
 'migration-retry-green001/store.rs','migration-retry-green001/prepared_migration_parent.rs']]
sources=[]
for p in paths:
 raw=read(guarded(p));dig=sha(raw);key=(len(raw),dig)
 if key in known:continue
 target=guarded(out/(dig+'.rs'));target.write_bytes(raw);assert read(target)==raw
 sources.append({'retained_path':target.name,'original_path':str(p),'bytes':len(raw),'sha256':dig});known.add(key)
old=read(guarded(P/'migration-retry-red003/store.rs'));new=read(guarded(R/'crates/behavior-store/src/store.rs'))
a=old.index(b'        let parent = head.state_ref.clone();',old.index(b'    fn commit_migration_outcome('));b=old.index(b'        match self\n            .backend\n            .commit(',a)
c=new.index(b'        let parent = head.state_ref.clone();',new.index(b'    fn migration_products('));d=new.index(b'        Ok((record, new_head))',c)
assert old[a:b]==new[c:d] and len(old[a:b])==5703 and (len(old),sha(old)) in known
body={'bytes':len(old[a:b]),'sha256':sha(old[a:b]),'old_store_sha256':sha(old),'new_store_sha256':sha(new),
 'exact_source_body_equal':True,'scope':'Product construction body only; not a native/compiler/P5 proof.'}
runs=[]
for run in ['migration-retry-red001','migration-retry-red002','migration-retry-red003',
 'migration-retry-green001','migration-retry-green002','migration-retry-scoped001',
 'allocation-phase17-red','allocation-phase17-green','migration-retry-clippy001',
 'migration-retry-inventory001','migration-retry-inventory-controls001',
 'migration-retry-workspace-prepare001','migration-retry-consumer-prepare001','canonical-029']:
 araw,a=load(E/(run+'-source-after.json'));mraw,refs=load(E/a['manifest']['path']);rraw,r=load(E/run/'receipt.json')
 assert len(mraw)==a['manifest']['bytes'] and sha(mraw)==a['manifest']['sha256'] and a['source_unchanged']
 assert r['tree_empty'] and r['group_empty'] and not r['leftovers_killed']
 missing=[v for v in refs if (v['bytes'],v['sha256']) not in known]
 if missing:raise ValueError('UnretainedRetrySource:'+str(missing))
 runs.append({'run':run,'inputs':len(refs),'all_source_bytes_retained':True,'source_manifest':a['manifest'],
 'receipt_sha256':sha(rraw),'source_after_sha256':sha(araw),'exit_code':r['exit_code'],'stop_reason':r['stop_reason']})
x={'format':'core038.migration-retry-source-retention.v1','archives':archives,'previous_source_indices':previous,
 'new_sources':sources,'runs':runs,'constructor_body':body,'controller_sha256':sha(read(guarded(Path(__file__)))),
 'scope':'Each entire native input table matches complete retained bytes, not hashes alone. Distinct genuine wrong-time/lost-ack reds, resource pre-start red002 and successful source variants remain retained. Archive bytes and prior plain payloads are rechecked. This establishes source retention and one exact-body move, not whole native semantics or product completion.',
 'whole_product_complete':False}
guarded(out/'index.json').write_text(json.dumps(x,indent=2)+'\n')
print(json.dumps({'runs':len(runs),'additional_exact_source_files':len(sources),'all_source_bytes_retained':True,'constructor_body':body}))
