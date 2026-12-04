"""Short actual production-path latency signal with complete original comparisons."""
import json
from pathlib import Path
import sys
import time

R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from complete_endpoint074 import checked,work as project
from endpoint_baseline import command,executable_digest

label=sys.argv[1];population=int(sys.argv[2]);assert label.isalnum() and population in [2,256]
subject=checked();build=json.loads(read(project/'build-result.json'));binary=guarded(project/'endpoint.exe')
assert executable_digest(binary)==build['binary_sha256']
assert subject['native_source_manifest']==json.loads(read(F/'evidence/current-native-quality-019.json'))['files_manifest']
work=guarded(P/('latency-probe075-'+label));work.mkdir(mode=0o700,exist_ok=False)
guarded(work/'controller.py').write_bytes(read(Path(__file__)))
root=guarded(P/'tmp'/('latency-probe075-'+label));assert not root.exists()
started=time.monotonic_ns()
argv=[str(binary),'run',str(root),str(population),'8','0','2']
command(work,'native',argv,120)
value=json.loads(read(root/'result.json'));assert value['full_original_eight_observations']
assert len(value['all_samples'])==value['sample_count']==2 and value['warmup']==0
python='/nix/store/15120b86w96z11g40jksih7vmr49pqzb-python3-3.13.15-env/bin/python3'
command(work,'independent-original-check',[python,'-B',str(F/'inputs/test_complete_endpoint074.py'),'result',str(root)],30)
checked()
passed=value['p50_ns']<=50_000_000 and value['p95_ns']<=100_000_000
result=dict(format='core038.short-latency-probe.v1',label=label,population=population,history=8,samples=2,
    actual_command=argv,binary_sha256=build['binary_sha256'],native_source_manifest=subject['native_source_manifest'],
    exact_full_original_pairs=True,native_result=value,process_wall_ns=time.monotonic_ns()-started,
    p50_limit_ns=50_000_000,p95_limit_ns=100_000_000,diagnostic_target_met=passed,
    prospective_growth=dict(cache_bytes=1024**2,temporary_bytes=12*1024**2,evidence_bytes=2*1024**2),
    scope='Two-operation diagnosis only; not a128-sample target acceptance or complete workload harness.',whole_product_complete=False)
guarded(work/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(label=label,population=population,p50_ns=value['p50_ns'],p95_ns=value['p95_ns'],originals_exact=True,diagnostic_target_met=passed)),flush=True)
if not passed:raise SystemExit(1)
