"""Match every closed native input table to complete retained source bytes."""
import gzip,hashlib,io,json,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
sys.path[:0]=[str(R/'experiments/kernel037')]
from runner import read,guarded
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):
 p=guarded(p)
 if not p.exists():p=guarded(p.with_name(p.name+'.gz'))
 raw=read(p)
 if p.suffix=='.gz':
  with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:raw=stream.read(32*1024**2+1)
 if len(raw)>32*1024**2:raise ValueError('PublicationSourceDecodeBound')
 return raw,json.loads(raw)
known=set();archives=[];previous=[]
for name in ['invocation-pilots-001','recovery-pilots-001']:
 raw,m=load(E/name/'manifest.json.gz');archive=read(guarded(E/name/'inputs.tar.xz'))
 assert len(archive)==m['archive_bytes'] and sha(archive)==m['archive_sha256']
 archives.append({'manifest':'evidence/'+name+'/manifest.json.gz','decoded_manifest_sha256':sha(raw),'archive_bytes':len(archive),'archive_sha256':sha(archive)})
 known.update((v['bytes'],v['sha256']) for v in m['entries'])
for name in ['session-documents-sources-001','migration-parent-sources-001','migration-retry-sources-001','migration-response-sources-001']:
 raw,index=load(E/name/'index.json');previous.append({'path':'evidence/'+name+'/index.json','sha256':sha(raw)})
 for v in index['new_sources']:
  data=read(guarded(E/name/v['retained_path']));assert len(data)==v['bytes'] and sha(data)==v['sha256']
  known.add((len(data),sha(data)))
raw,pilot=load(E/'publication-check-pilot-001/manifest.json')
archive=read(guarded(E/'publication-check-pilot-001/inputs.tar.xz'))
assert len(archive)==pilot['archive_bytes'] and sha(archive)==pilot['archive_sha256']
assert pilot['controller_sha256']==sha(read(guarded(F/'inputs/publication_check_retain.py')))
members={v['name']:(v['bytes'],v['sha256']) for v in pilot['members']}
assert len(members)==len(pilot['members'])
for v in pilot['entries']:
 assert members[v['archive_member']]==(v['bytes'],v['sha256'])
 known.add((v['bytes'],v['sha256']))
archives.append({'manifest':'evidence/publication-check-pilot-001/manifest.json','decoded_manifest_sha256':sha(raw),'archive_bytes':len(archive),'archive_sha256':sha(archive)})
names=[]
for p in guarded(E).iterdir():
 if p.name in {'parameters.bin','compression_prover_key.bin'}:continue
 if p.name.endswith('-source-after.json'):
  n=p.name[:-len('-source-after.json')]
  if n.startswith(('publication-check-','allocation-phase19-')) or n=='canonical-031':names.append(n)
assert {'canonical-031','publication-check-red001','publication-check-api-red002'}<=set(names)
runs=[]
for name in sorted(names):
 ar,a=load(E/(name+'-source-after.json'));mr,refs=load(E/a['manifest']['path']);rr,r=load(E/name/'receipt.json')
 assert a['source_unchanged'] and len(mr)==a['manifest']['bytes'] and sha(mr)==a['manifest']['sha256']
 assert r['tree_empty'] and r['group_empty'] and not r['leftovers_killed']
 assert all(not {'parameters.bin','compression_prover_key.bin'}.intersection(Path(v['path']).parts) for v in refs)
 missing=[v for v in refs if (v['bytes'],v['sha256']) not in known]
 if missing:raise ValueError('UnretainedPublicationSource:'+str(missing))
 runs.append({'run':name,'inputs':len(refs),'source_manifest':a['manifest'],'all_source_bytes_retained':True,'receipt_sha256':sha(rr),'source_after_sha256':sha(ar),'exit_code':r['exit_code'],'stop_reason':r['stop_reason']})
result={'format':'core038.publication-check-source-retention.v1','archives':archives,'previous_source_indices':previous,
 'new_sources':[],'runs':runs,'controller_sha256':sha(read(guarded(Path(__file__)))),
 'scope':'Every complete native input table is matched to full retained bytes in the verified standard archives or previous plain payloads. Genuine work-count and API reds remain failures. Counter variants, source refactor, diagnostic cohorts and final canonical source retain their exact scope. This is source retention, not complete native/P1-P8/Safety, performance or independent release acceptance.','whole_product_complete':False}
out=guarded(E/'publication-check-sources-001');out.mkdir(exist_ok=False)
guarded(out/'index.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'runs':len(runs),'all_source_bytes_retained':True,'new_payloads_in_verified_pilot_archive':True}))
