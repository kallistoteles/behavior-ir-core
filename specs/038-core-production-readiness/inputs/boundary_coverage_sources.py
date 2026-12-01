"""Match every closed boundary/protocol native input to complete retained source bytes."""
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
 assert len(raw)<=32*1024**2
 return raw,json.loads(raw)
known=set();archives=[];previous=[]
for name,filename in [('invocation-pilots-001','manifest.json.gz'),('recovery-pilots-001','manifest.json.gz'),('publication-check-pilot-001','manifest.json'),('constructed-history-pilot-001','manifest.json'),('phase-profile-pilot-001','manifest.json'),('boundary-coverage-pilot-001','manifest.json')]:
 raw,m=load(E/name/filename);archive=read(guarded(E/name/'inputs.tar.xz'))
 assert len(archive)==m['archive_bytes'] and sha(archive)==m['archive_sha256']
 if name in ['publication-check-pilot-001','constructed-history-pilot-001','phase-profile-pilot-001','boundary-coverage-pilot-001']:
  members={v['name']:(v['bytes'],v['sha256']) for v in m['members']}
  assert len(members)==len(m['members'])
  for v in m['entries']:assert members[v['archive_member']]==(v['bytes'],v['sha256'])
 if name=='phase-profile-pilot-001':
  assert m['controller_sha256']==sha(read(guarded(F/'inputs/phase_profile_retain.py')))
 known.update((v['bytes'],v['sha256']) for v in m['entries'])
 archives.append({'manifest':'evidence/'+name+'/'+filename,'decoded_manifest_sha256':sha(raw),'archive_bytes':len(archive),'archive_sha256':sha(archive)})
for name in ['session-documents-sources-001','migration-parent-sources-001','migration-retry-sources-001','migration-response-sources-001','publication-check-sources-001','constructed-history-sources-001','phase-profile-sources-001']:
 raw,index=load(E/name/'index.json');previous.append({'path':'evidence/'+name+'/index.json','sha256':sha(raw)})
 for v in index['new_sources']:
  b=read(guarded(E/name/v['retained_path']));assert len(b)==v['bytes'] and sha(b)==v['sha256']
  known.add((len(b),sha(b)))
names=['boundary-coverage-red001','boundary-coverage-green001','boundary-coverage-inventory-red001',
 'evidence160-red001','evidence160-green001','boundary-coverage-inventory-red002',
 'boundary-coverage-inventory-collect001','session-fork-green001',
 'boundary-coverage-inventory-collect002','boundary-coverage-inventory-green001',
 'canonical-033','allocation-phase21-green','canonical-034','boundary-coverage-retain001']
assert len(names)==14
runs=[]
for name in sorted(names):
 ar,a=load(E/(name+'-source-after.json'));mr,refs=load(E/a['manifest']['path']);rr,r=load(E/name/'receipt.json')
 assert a['source_unchanged'] and len(mr)==a['manifest']['bytes'] and sha(mr)==a['manifest']['sha256']
 assert r['tree_empty'] and r['group_empty'] and not r['leftovers_killed']
 assert all(not {'parameters.bin','compression_prover_key.bin'}.intersection(Path(v['path']).parts) for v in refs)
 missing=[v for v in refs if (v['bytes'],v['sha256']) not in known]
 if missing:raise ValueError('UnretainedBoundaryCoverageSource:'+str(missing))
 runs.append({'run':name,'inputs':len(refs),'source_manifest':a['manifest'],'all_source_bytes_retained':True,'receipt_sha256':sha(rr),'source_after_sha256':sha(ar),'exit_code':r['exit_code'],'stop_reason':r['stop_reason']})
result={'format':'core038.boundary-coverage-source-retention.v1','archives':archives,'previous_source_indices':previous,
 'new_sources':[],'runs':runs,'controller_sha256':sha(read(guarded(Path(__file__)))),
 'scope':'Every actual native source file in fourteen closed boundary/protocol/control/canonical subjects, including failed and incomplete attempts, matches complete retained standard-archive or prior plain-source bytes. The separately recorded phase21 lightweight bootstrap probe is not presented as a supervised native run. Full source retention is not mathematical correspondence or release acceptance.','whole_product_complete':False}
out=guarded(E/'boundary-coverage-sources-001');out.mkdir(exist_ok=False)
guarded(out/'index.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'runs':len(runs),'all_source_bytes_retained':True,'new_payloads_in_verified_pilot_archive':True}))

