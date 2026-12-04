"""Compare complete new originals with retained074 bytes, independently of timing."""
import gzip
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import stat
import sys
import tarfile

R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
from candidate_endpoint079 import checked,work,executable_digest
from guarded_inventory076 import walk_regular_files
sha=lambda b:hashlib.sha256(b).hexdigest()
load=lambda p:json.loads(read(guarded(p)))
case=sys.argv[1]
assert case in ['smoke','n2-h8','n256-h8','n2-h128','n256-h128']
subject=checked();built=load(work/'build-result.json')
assert executable_digest(work/'endpoint.exe')==built['binary_sha256']
assert sha(read(work/'subject.json'))==built['subject_sha256']
closures=[]
for run in ['candidate079-cell-'+case,'candidate079-restart-'+case]:
 raw=read(E/run/'receipt.json');after=read(E/(run+'-source-after.json'));sraw=read(E/(run+'-subject.json'));rec=json.loads(raw);s=json.loads(sraw)
 require_closed(rec,json.loads(after),{0})
 assert s['files_manifest']==subject['native_source_manifest']
 assert (len(sraw),sha(sraw))==(rec['source_subject_ref']['bytes'],rec['source_subject_ref']['sha256'])
 for stream in ['stdout','stderr']:assert sha(read(E/run/(stream+'.txt')))==rec[stream+'_sha256']
 closures.append(dict(run=run,receipt_sha256=sha(raw),source_after_sha256=sha(after),subject_sha256=sha(sraw),wall_ns=rec['wall_ns']))
root=guarded(P/'tmp'/('candidate079-'+case));value=load(root/'result.json');restart=load(root/'restart-result.json')
assert value['format']=='core038.complete-endpoint.v1' and value['full_original_eight_observations']
assert restart['exact_original_response'] and restart['no_append'] and restart['history']==value['final_history']
config=load(F/'inputs/performance079.json')
baseline_config=load(F/'inputs/performance076.json')
source_keys={'source_parent','native_source_manifest','source_pins'}
assert {k:v for k,v in config.items() if k not in source_keys}=={k:v for k,v in baseline_config.items() if k not in source_keys}
baseline_result=load(E/'complete-original-endpoint-076.json')
assert sha(read(F/'inputs/performance076.json'))==baseline_result['workload_sha256']
assert config['native_source_manifest']==subject['native_source_manifest']
cell=config['preflight'] if case=='smoke' else next(c for c in config['cells'] if c['id']==case)
assert (value['population'],value['initial_history'],value['warmup'],value['sample_count'])==tuple(cell[k] for k in ['population','history','warmup','samples'])
rows=value['all_samples'];assert len(rows)==cell['warmup']+cell['samples']
assert value['samples']==rows[cell['warmup']:]
keys={'invocation','bundle','commit_arguments','transition_record','before_history','after_history','post_state','original_property_outcomes'}
for i,row in enumerate(rows):
 assert row['index']==i and row['position']==cell['history']+i+1
 originals=[]
 for role in ['actual','reference']:
  raw=read(root/'observations'/f'{role}-{i:04}.json.gz')
  with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:data=stream.read(32*1024**2+1)
  assert len(data)<=32*1024**2 and (len(data),sha(data))==(row['all_eight_bytes'],row['all_eight_sha256'])
  original=json.loads(data);assert set(original)==keys
  assert original['original_property_outcomes']=={'status':'Valid'}
  assert original['transition_record']==original['commit_arguments']['record']
  assert original['before_history']['position']==row['position']-1 and original['after_history']['position']==row['position']
  originals.append(data)
 assert originals[0]==originals[1]
 assert row['product_plus_audit_ns']==row['complete_ns']+row['audit_ns']
 assert row['total_with_reference_ns']==row['product_plus_audit_ns']+row['reference_ns']
quantile=lambda key,q:sorted(r[key] for r in value['samples'])[math.ceil(len(value['samples'])*q/100)-1]
assert value['p50_ns']==quantile('complete_ns',50) and value['p95_ns']==quantile('complete_ns',95)
oldroot=guarded(E/'complete-original-endpoint-076');index=load(oldroot/'index.json')
encoded=read(oldroot/'manifest.json.gz');assert sha(encoded)==index['manifest_gzip_sha256']
with gzip.GzipFile(fileobj=io.BytesIO(encoded)) as stream:raw=stream.read(32*1024**2+1)
assert len(raw)<=32*1024**2;manifest=json.loads(raw)
archive_path=guarded(P/'borrowed-retention076001/inputs.tar.xz')
archive=read(archive_path);assert (len(archive),sha(archive))==(index['archive_bytes'],index['archive_sha256'])==(manifest['archive_bytes'],manifest['archive_sha256'])
files={r['name']:r for r in manifest['files']};members={r['payload']:r for r in manifest['members']}
assert len(files)==len(manifest['files'])==index['files'] and len(members)==len(manifest['members'])==index['members']
prefix='roots/'+case+'/'
selected={n[len(prefix):]:r for n,r in files.items() if n.startswith(prefix) and n[len(prefix):] not in ['result.json','restart-result.json']}
actual=set()
for path in walk_regular_files(root):
 rel=str(path.relative_to(root))
 if rel not in ['result.json','restart-result.json']:actual.add(rel)
assert actual==set(selected)
aliases={}
for name,row in files.items():
 assert row['payload'] in members and row['payload']==row['payload_sha256']+'.payload'
 assert row['encoding'] in ['raw','gzip-level1-mtime0']
 aliases.setdefault(row['payload'],[]).append((name,row))
seen=set();compared=set();compared_bytes=0
with tarfile.open(archive_path,'r|xz') as tar:
 for item in tar:
  assert item.isfile() and re.fullmatch(r'[0-9a-f]{64}\.payload',item.name)
  assert item.name in members and item.name not in seen and item.size<=32*1024**2
  data=tar.extractfile(item).read(32*1024**2+1);m=members[item.name]
  assert (len(data),sha(data))==(m['bytes'],m['sha256'])
  for name,row in aliases[item.name]:
   original=gzip.compress(data,compresslevel=1,mtime=0) if row['encoding']=='gzip-level1-mtime0' else data
   assert (len(original),sha(original))==(row['original_bytes'],row['original_sha256'])
   assert (len(data),sha(data))==(row['payload_bytes'],row['payload_sha256'])
   if name.startswith(prefix):
    rel=name[len(prefix):]
    if rel in selected:
     assert read(guarded(root/rel))==original
     compared.add(rel);compared_bytes+=len(original)
  seen.add(item.name)
assert seen==set(members) and compared==set(selected)
previous=next(c for c in load(E/'complete-original-endpoint-076.json')['cohorts'] if c['case']==case)
result=dict(format='core038.complete-candidate-endpoint-comparison079.v1',case=case,
 native_source_manifest=subject['native_source_manifest'],baseline_native_source_manifest=load(E/'current-native-quality-021.json')['files_manifest'],
 binary_sha256=built['binary_sha256'],baseline_binary_sha256=load(E/'complete-original-endpoint-076.json')['binary_sha256'],
 workload_sha256=subject['workload_sha256'],model_source_commit=subject['model_source_commit'],model_source_files=len(subject['unchanged_external_model_sources']),
 closures=closures,full_original_pairs=len(rows),measured_operations=cell['samples'],warmups=cell['warmup'],
 baseline_archive_path=str(archive_path),baseline_archive_sha256=sha(archive),
 baseline_archive_members_rechecked=len(seen),full_original_files_byte_compared=len(compared),full_original_bytes_byte_compared=compared_bytes,
 source_only_workload_rebinding_verified=True,full_original_file_set_equal=True,all_eight_exact=True,original_safety_outcomes_equal=True,exact_restart_without_append=True,
 raw_result_path=str(root/'result.json'),raw_result_sha256=sha(read(root/'result.json')),restart=restart,
 product_p50_ns=value['p50_ns'],product_p95_ns=value['p95_ns'],baseline_product_p50_ns=previous['product_p50_ns'],baseline_product_p95_ns=previous['product_p95_ns'],
 product_plus_timed_audit_p50_ns=quantile('product_plus_audit_ns',50),product_plus_timed_audit_p95_ns=quantile('product_plus_audit_ns',95),
 phase_p50_ns={k:quantile(k,50) for k in ['decode_ns','prepare_ns','commit_with_recovery_ns','delivery_ns','audit_ns','reference_ns']},
 p50_target_met=value['p50_ns']<=50_000_000,p95_target_met=value['p95_ns']<=100_000_000,
 establishment_ns=value['establishment_ns'],history_acquisition_ns=value['history_acquisition_ns'],amortization=value['amortization'],
 derivation_controller_sha256=sha(read(Path(__file__))),
 scope='The retired076 checkout is read from its exact retained private transport and verified against the unchanged public index/manifest. Complete file-set and original-byte comparison against076, including both independent eight-product observations and real process restart. Only result.json and restart-result.json timing reports are excluded from cross-binary byte comparison. All declared samples retained without replacement. Separately timed runs are diagnostic observations, not a causal or population latency claim. Product plus timed audit excludes loop preamble/ledger/final retention; whole child wall is retained in closures. Full language/source proofs, other-operation/fault/invalidation lifecycle and independent release remain open.',
 whole_product_complete=False)
output=guarded(E/('candidate-endpoint-comparison-079-'+case+'.json'))
with output.open('x') as stream:stream.write(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ['case','full_original_pairs','full_original_files_byte_compared','product_p50_ns','product_p95_ns','p50_target_met','p95_target_met','whole_product_complete']}))


