"""Cross-check instrumented timings and the byte-exact minimized reproduction."""
from hashlib import sha256
import json
from pathlib import Path
import sys

TMP = Path('/dev/shm')
BASE = TMP / 'core038-endpoint146-baseline'
TRACE = TMP / 'core038-endpoint146-instrumented'
BUILD = TMP / 'core038-endpoint146-build'
INPUTS = TMP / 'core038-endpoint146-inputs'
TIME_EXPECT = {
    'prepare': 'prepare_ns',
    'commit': 'commit_with_recovery_ns',
    'deliver': 'delivery_ns',
}
LIMIT_NS = 50_000_000

def read(path):
    return json.loads(Path(path).read_bytes())

def verify_file(reference):
    data = Path(reference['path']).read_bytes()
    assert len(data) == reference['bytes']
    assert sha256(data).hexdigest() == reference['sha256']
    return data

def verify_commands(table):
    assert all(row['exit_code'] == 0 and row['group_empty'] and row['stop_reason'] is None
               for row in table.values())

def parse(data):
    parsed=[]
    current=None
    for line in data.decode().splitlines():
        task, verb, phase, *args = line.split()
        assert task == 'trace146'
        if verb == 'begin':
            assert current is None and phase in TIME_EXPECT and len(args) == 1
            current = {'phase': phase, 'ns': int(args[0]), 'spans': {}}
        elif verb == 'span':
            assert current is not None and len(args) == 3 and phase not in current['spans']
            count, total, peak = map(int,args)
            assert 0 < peak <= total <= current['ns'] and 0 < count and total <= peak * count
            current['spans'][phase] = {'count': count, 'ns': total, 'max_ns': peak}
        else:
            assert verb == 'end' and current is not None and phase == current['phase'] and not args
            parsed.append(current)
            current = None
    assert current is None and [row['phase'] for row in parsed] == list(TIME_EXPECT) * 2
    return parsed

def run_result(folder):
    receipt=read(folder/'result.json')
    assert receipt['status']=='passed' and receipt['whole_product_complete'] is False
    verify_commands(receipt['commands'])
    result=receipt['results']['handoff']
    assert result['forwarded']==10
    assert len(result['exact_products'])==22
    assert result['timing']['full_original_eight_observations']
    assert len(result['timing']['samples'])==2
    assert result['restart']['no_append'] and result['restart']['exact_original_response']
    assert result['restart']['history']==result['timing']['final_history']
    assert [row['action'] for row in result['timing']['samples']]==['finish','activate']
    assert all(row['exact_reply_history_record_support'] and row['file_syncs']==row['directory_syncs']==1
               for row in result['timing']['samples'])
    return receipt,result

def main():
    budget=read(INPUTS/'budget.json')
    assert sum(all(cell['meets_target'].values()) for cell in budget['cells'])==1
    baseline, old=run_result(BASE)
    assert baseline['diagnostic_median_exceeds_target']
    assert all(row['complete_ns']>LIMIT_NS for row in old['timing']['samples'])
    source=read(BUILD/'result.json')
    verify_commands(source['commands'])
    assert source['status']=='passed'
    for label, command in source['commands'].items():
        args=command['argv']
        assert any(left=='-C' and right=='opt-level=3' for left,right in zip(args,args[1:])), label
    instrumented, new=run_result(TRACE)
    assert baseline['binary']['sha256']!=instrumented['binary']['sha256']
    assert instrumented['binary']==source['artifacts']['candidate_endpoint079']
    for name in old['exact_products'].keys() | new['exact_products'].keys():
        assert verify_file(old['exact_products'][name])==verify_file(new['exact_products'][name])
    assert old['restart']['history']==new['restart']['history']
    assert old['restart']['response_sha256']==new['restart']['response_sha256']
    spans=parse(verify_file(instrumented['commands']['handoff']['stderr']))
    analyses=[]
    for index,(old_sample,new_sample) in enumerate(zip(old['timing']['samples'],new['timing']['samples'])):
        assert old_sample['all_eight_sha256']==new_sample['all_eight_sha256']
        selected=spans[index*3:index*3+3]
        for phase in selected:
            assert phase['ns']<=new_sample[TIME_EXPECT[phase['phase']]]
        preparation, commit, delivery=selected
        commit_spans=commit['spans']
        for field in ('provenance','provenance_check','journal_save_support','support','event',
                      'store_commit','event_hash','archived_bundle_hash','incremental_child','session_acceptance'):
            assert commit_spans[field]['count']==1,field
        for field in ('journal_serde','journal_canonical','journal_strict_guard','journal_file_sync','journal_directory_sync'):
            assert commit_spans[field]['count']==2,field
        for phase in selected:
            counters=phase['spans']
            assert counters['journal_refresh']['count']==counters['journal_access']['count']
            assert counters['journal_refresh']['ns']<=counters['journal_access']['ns']
        assert commit_spans['provenance_check']['ns']<=commit_spans['provenance']['ns']
        assert all(commit_spans[key]['ns']<=commit_spans['store_commit']['ns']
                   for key in ('event','rederive','event_hash','archived_bundle_hash','incremental_child'))
        assert commit_spans['support']['ns']<=commit_spans['journal_save_support']['ns']
        assert sum(commit_spans[k]['ns'] for k in ('provenance','journal_save_support','store_commit','session_acceptance'))<=commit['ns']
        assert sum(commit_spans[k]['ns'] for k in ('journal_file_sync','journal_directory_sync','journal_serde',
                    'journal_canonical','journal_strict_guard'))<=sum(commit_spans[k]['ns'] for k in ('support','event'))
        analyses.append(dict(action=old_sample['action'],baseline=old_sample,instrumented=new_sample,phases=selected))
    result=dict(format='core038.endpoint146-trace-summary.v1',whole_product_complete=False,
                latency_distribution=False,exact_files_per_route=22,analyses=analyses,
                target_missed_on_uninstrumented_diagnostic=baseline['diagnostic_median_exceeds_target'])
    json.dump(result,sys.stdout,indent=2)

if __name__=='__main__':
    main()
