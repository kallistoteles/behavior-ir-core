"""Re-derive quantiles and fixture coverage from the retained raw matrix records."""
from pathlib import Path
import gzip
import hashlib
import json
import math
import sys

W=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/var/tmp/behavior-ir-core036-v2/w039/tmp/replay135-matrix')
d=json.loads((W/'result.json').read_bytes())
assert not d['whole_product_complete'] and len(d['cells'])==4
assert d['hardware']['measurement_filesystem']['type']=='ext4'
assert len(d['affinity'])==1

def read_exact(ref):
    path=Path(ref['path'])
    assert path.is_relative_to(W)
    assert not set(path.parts)&{'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json','..'}
    body=path.read_bytes()
    assert len(body)==ref['bytes'] and hashlib.sha256(body).hexdigest()==ref['sha256']
    return body

rows=[]
for cell in d['cells']:
    raw=json.loads(read_exact(cell['raw_timing']))
    restart=json.loads(read_exact(cell['raw_restart']))
    ledger=json.loads(gzip.decompress(read_exact(cell['originals'])))['files']
    assert len(raw['samples'])==raw['sample_count']==128
    assert len(raw['all_samples'])==136 and raw['warmup']==8
    assert raw['samples']==raw['all_samples'][8:]
    assert raw['full_original_eight_observations'] and not raw['whole_product_complete']
    assert all(sample['exact_reply_history_record_support'] and sample['file_syncs']==sample['directory_syncs']==1
               for sample in raw['all_samples'])
    assert all(sample['product_plus_audit_ns']==sample['complete_ns']+sample['audit_ns']
               for sample in raw['all_samples'])
    assert [sample['action'] for sample in raw['all_samples']]==['finish','activate']*68
    assert len(ledger)==len({item['name'] for item in ledger})==cell['exact_file_count']
    assert sum(item['bytes'] for item in ledger)==cell['exact_bytes']
    assert restart['exact_original_response'] and restart['no_append'] and restart['history']==raw['final_history']
    assert cell['exact_restart_no_append']
    for command in ('endpoint','restart'):
        a=cell[command]
        assert a['exit_code']==0 and a['group_empty'] and a['stop_reason'] is None
        assert a['sampled_direct_process']['VmHWM']>=a['sampled_direct_process']['VmRSS']
    def q(field,p):
        times=sorted(row[field] for row in raw['samples'])
        return times[math.ceil(128*p/100)-1]
    assert q('complete_ns',50)==raw['p50_ns']==cell['complete_p50_ns']
    assert q('complete_ns',95)==raw['p95_ns']==cell['complete_p95_ns']
    assert q('product_plus_audit_ns',50)==cell['audit_included_p50_ns']
    assert q('product_plus_audit_ns',95)==cell['audit_included_p95_ns']
    assert cell['phase_median_ns']=={key:q(key,50) for key in ('decode_ns','prepare_ns','commit_with_recovery_ns','delivery_ns')}
    assert cell['amortization']==raw['amortization']
    rows.append(dict(case=cell['case'],p50_ns=q('complete_ns',50),p95_ns=q('complete_ns',95),
                     audit_p95_ns=q('product_plus_audit_ns',95),establishment_ns=raw['establishment_ns'],
                     restart_ns=restart['native_ns'],files=len(ledger),bytes=cell['exact_bytes'],
                     peak_process_memory=cell['endpoint']['sampled_direct_process']['VmHWM'],
                     peak_restart_memory=cell['restart']['sampled_direct_process']['VmHWM'],
                     sampled_disk_peak=max(cell['endpoint']['observed_disk_peak_bytes'],
                                           cell['restart']['observed_disk_peak_bytes'])))
assert {row['case'] for row in rows}=={'n2-h8','n2-h128','n256-h8','n256-h128'}
assert sum(row['files'] for row in rows)==3008
print(json.dumps(dict(measured=512,warmups=32,exact_product_sets=544,exact_restarts=4,cells=rows),indent=2))
