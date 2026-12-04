"""Public-only verification of the full retained diagnosis, independent of private paths."""
import gzip,hashlib,io,json,math,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from trace_parse077 import parse_io_trace
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def decoded(raw):
 with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:value=stream.read(32*1024**2+1)
 assert len(value)<=32*1024**2
 return value

def load_package(root):
 root=guarded(root);index=json.loads(read(root/'index.json'));encoded=read(root/'manifest.json.gz');assert sha(encoded)==index['manifest_gzip_sha256'];manifest=json.loads(decoded(encoded));archive=read(root/'inputs.tar.xz')
 assert (len(archive),sha(archive))==(index['archive_bytes'],index['archive_sha256'])==(manifest['archive_bytes'],manifest['archive_sha256'])
 rows=manifest['files'];assert len(rows)==index['files'] and len({r['name'] for r in rows})==len(rows)
 expected={r['payload'] for r in rows};payloads={}
 with tarfile.open(fileobj=io.BytesIO(archive),mode='r|xz') as tar:
  for item in tar:
   assert item.isfile() and item.name in expected and item.name not in payloads and item.size<=32*1024**2
   payloads[item.name]=tar.extractfile(item).read(32*1024**2+1)
 assert payloads.keys()==expected and len(payloads)==index['members']==manifest['members']
 files={}
 for row in rows:
  assert not Path(row['name']).is_absolute() and '..' not in Path(row['name']).parts
  payload=payloads[row['payload']];assert (len(payload),sha(payload))==(row['payload_bytes'],row['payload_sha256']) and row['payload']==sha(payload)+'.payload'
  assert row['encoding'] in ['raw','gzip-level1-mtime0']
  raw=gzip.compress(payload,compresslevel=1,mtime=0) if row['encoding']=='gzip-level1-mtime0' else payload
  assert (len(raw),sha(raw))==(row['bytes'],row['sha256']);files[row['name']]=raw
 return files,index

def validate(files):
 value=lambda name:json.loads(files[name]);base=value('work/baseline-result.json');analysis=value('work/corrected-result.json');pairs=0;native_results={}
 assert analysis['whole_product_complete'] is False
 quality=value('source/current-native-quality-021.json');reference=quality['files_manifest'];source=files['source/'+reference['path']]
 assert (len(source),sha(source))==(reference['bytes'],reference['sha256']) and base['native_source_manifest']==analysis['native_source_manifest']==reference
 assert files['controllers/trace_parse077.py']==read(F/'inputs/trace_parse077.py')
 for case,population in [('baseline2',2),('baseline256',256),('trace256',256)]:
  prefix='roots/'+case+'/';native=value(prefix+'result.json');restart=value(prefix+'restart-result.json');native_results[case]=native
  assert all(type(native[k]) is int for k in ['population','initial_history','sample_count','warmup'])
  assert (native['population'],native['initial_history'],native['sample_count'],native['warmup'])==(population,8,2,0)
  assert native['whole_product_complete'] is False and native['full_original_eight_observations'] is True
  assert native['samples']==native['all_samples'] and len(native['samples'])==2
  for i,row in enumerate(native['samples']):
   assert type(row['index']) is int and type(row['position']) is int and row['index']==i and row['position']==9+i
   assert all(type(row[k]) is int and row[k]>0 for k in ['complete_ns','prepare_ns','commit_with_recovery_ns','delivery_ns','audit_ns','reference_ns'])
   assert row['product_plus_audit_ns']==row['complete_ns']+row['audit_ns'] and row['total_with_reference_ns']==row['product_plus_audit_ns']+row['reference_ns']
   a,b=[decoded(files[prefix+'observations/'+role+'-'+str(i).zfill(4)+'.json.gz']) for role in ['actual','reference']]
   assert a==b and (len(a),sha(a))==(row['all_eight_bytes'],row['all_eight_sha256']);original=json.loads(a)
   assert set(original)=={'invocation','bundle','commit_arguments','transition_record','before_history','after_history','post_state','original_property_outcomes'}
   assert original['original_property_outcomes']=={'status':'Valid'} and original['transition_record']==original['commit_arguments']['record']
   assert original['before_history']['position']==8+i and original['after_history']['position']==9+i
   assert json.loads(files[prefix+'responses/response-'+str(i).zfill(4)+'.json'])==original['invocation'];pairs+=1
  samples=sorted(row['complete_ns'] for row in native['samples'])
  for percentile in [50,95]:assert native['p'+str(percentile)+'_ns']==samples[math.ceil(2*percentile/100)-1]
  assert restart['exact_original_response'] is True and restart['no_append'] is True and restart['history']==native['final_history']
  for suffix in ['', '-original-check','-restart']:
   code=value('work/'+case+suffix+'.command.json')['exit_code'];assert type(code) is int and code==0
 for output in base['outputs']:
  native=native_results[output['label']];assert output['native_result']==native
  assert output['diagnostic_target_met']==(native['p50_ns']<=50_000_000 and native['p95_ns']<=100_000_000)
 a={name.removeprefix('roots/baseline256/'):raw for name,raw in files.items() if name.startswith('roots/baseline256/') and Path(name).name not in ['result.json','restart-result.json']}
 b={name.removeprefix('roots/trace256/'):raw for name,raw in files.items() if name.startswith('roots/trace256/') and Path(name).name not in ['result.json','restart-result.json']}
 assert a==b
 command=value('work/trace256.command.json');root=Path(command['argv'][-5]);syncs,renames,groups=parse_io_trace(files['work/syscalls.txt'].decode(),root,8)
 assert (syncs,renames,groups)==(analysis['syncs'],analysis['renames'],analysis['sync_groups'])
 assert json.dumps(analysis['trace_native_result'],sort_keys=True)==json.dumps(native_results['trace256'],sort_keys=True)
 by={row['role']:row for row in groups};trace=native_results['trace256'];commits=sum(r['commit_with_recovery_ns'] for r in trace['samples']);barriers=by['commit_support']['reported_wall_ns']+by['commit_transition']['reported_wall_ns'];delivery=sum(r['delivery_ns'] for r in trace['samples'])
 expected=dict(commit_recovery_ns=commits,support_and_transition_sync_ns=barriers,sync_fraction=barriers/commits,delivery_ns=delivery,delivery_sync_ns=by['delivery']['reported_wall_ns'])
 assert json.dumps(analysis['measured_sums'],sort_keys=True)==json.dumps(expected,sort_keys=True)
 for run in ['latency077-feedback001','latency077-trace001']:
  receipt=value('runs/'+run+'/receipt.json');after=value('runs/'+run+'-source-after.json');subject=value('runs/'+run+'-subject.json')
  assert type(receipt['exit_code']) is int and receipt['exit_code']==1 and receipt['stop_reason'] is None and receipt['tree_empty'] is True and receipt['group_empty'] is True and receipt['leftovers_killed'] is False and after['source_unchanged'] is True
  assert subject['files_manifest']==base['native_source_manifest']
 assert b'FAILED (failures=1, errors=1)' in files['work/parser-red.stderr'] and b'Ran 2 tests' in files['work/parser-green.stderr'] and b'OK' in files['work/parser-green.stderr']
 return dict(format='core038.current-feedback-public-validation077.v1',complete_original_pairs=pairs,cross_trace_files=len(a),actual_restarts=3,original_failed_receipts_preserved=True,public_only_reconstruction=True,whole_product_complete=False)

if __name__=='__main__':
 files,index=load_package(E/'commit-diagnosis-077');print(json.dumps(validate(files)))
