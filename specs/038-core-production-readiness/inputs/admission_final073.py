"""Final independent diagnostics archive and performance-contract checks."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
stage=guarded(P/'admission-final073001');stage.mkdir(mode=0o700,exist_ok=False)
with guarded(stage/'controller.py').open('xb') as output:
    output.write(read(Path(__file__)));output.flush();os.fsync(output.fileno())
from phase_profile_logic import require_closed
from source_manifest import verify
sha=lambda raw:hashlib.sha256(raw).hexdigest()
load=lambda path:json.loads(read(guarded(path)))
require_closed(load(F/'evidence/admission073-retain002/receipt.json'),load(F/'evidence/admission073-retain002-source-after.json'),{0})
spawn=load(F/'evidence/admission073-retain001/receipt.json');after=load(F/'evidence/admission073-retain001-source-after.json')
assert spawn['exit_code'] is None and spawn['stop_reason']=='SpawnError' and spawn['tree_empty'] and spawn['group_empty'] and not spawn['leftovers_killed'] and after['source_unchanged']
child=subprocess.run([sys.executable,'-B',str(F/'inputs/admission_result073.py'),'check'],cwd=R,capture_output=True,timeout=60)
assert child.returncode==0,child.stderr.decode()
public=guarded(F/'evidence/admission-acquisition-073');index=load(public/'index.json');manifest=load(public/'manifest.json')
archive=read(public/'diagnostics.tar.xz');assert (len(archive),sha(archive))==(index['archive_bytes'],index['archive_sha256'])
assert archive==read(P/'admission-retention073001/diagnostics.tar.xz')
expected={row['sha256']:row['bytes'] for row in manifest['entries']};seen=set()
with tarfile.open(public/'diagnostics.tar.xz','r|xz') as tar:
    for member in tar:
        assert member.isfile() and member.name.startswith('payloads/')
        key=member.name[len('payloads/'):];assert key in expected and key not in seen and member.size==expected[key]
        with tar.extractfile(member) as stream:raw=stream.read(32*1024**2+1)
        assert (len(raw),sha(raw))==(expected[key],key);seen.add(key)
assert seen==set(expected) and len(seen)==manifest['payloads']
assert not index['full_ir_payloads_public'] and index['full_ir_payloads_preserved_privately']
assert not any(row['path'].startswith('evidence/admission073-retain') for row in manifest['entries'])
performance=load(F/'inputs/performance.json')
assert performance['declared_before_new_measurements'] and len(performance['cells'])==4
assert {(row['population'],row['history']) for row in performance['cells']}=={(2,8),(2,128),(256,8),(256,128)}
assert all(row['warmup']==8 and row['samples']==128 for row in performance['cells'])
assert performance['original_products']['keys']==['invocation','bundle','commit_arguments','transition_record','before_history','after_history','post_state','original_property_outcomes']
assert performance['statistics']['p50_limit_ns']==50000000 and performance['statistics']['p95_limit_ns']==100000000
assert performance['lifecycle']['operation_counts']==[1,8,32,128]
assert performance['acceptance']==dict(workload_frozen=True,harness_complete=False,measurements_complete=False,full_eight_compared=False,latency_targets_met=False,whole_product_complete=False)
assert not performance['source_and_run_freeze']['existing_endpoint_main_is_complete_harness']
for row in performance['source_pins']:
    raw=read(R/row['path']);assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
quality=load(F/'evidence/current-native-quality-019.json');assert len(verify(R,F/'evidence',quality['files_manifest']))==1631
assert performance['native_source_manifest']==quality['files_manifest']
value=dict(format='core038.admission-final073.v1',archive=index,all_declared_public_payloads_rechecked=True,private_complete_ir_transports_redecoded=True,failed_spawn_retained=True,native_inputs_rechecked=1631,performance_contract_validated=True,complete_performance_harness=False,new_core_proof_roots=0,whole_product_complete=False)
guarded(F/'evidence/admission-final-073.json').write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(value))
