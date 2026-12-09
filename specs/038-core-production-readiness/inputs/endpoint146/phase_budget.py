"""Recompute the elapsed-time budget from frozen endpoint samples."""
import argparse
import hashlib
import json
from pathlib import Path

CASES = {'n2-h8', 'n2-h128', 'n256-h8', 'n256-h128'}
PHASES = ('decode_ns', 'prepare_ns', 'commit_with_recovery_ns', 'delivery_ns')

def confirmed(path, ref):
    assert path == Path(ref['path'])
    body = path.read_bytes()
    assert len(body) == ref['bytes'] and hashlib.sha256(body).hexdigest() == ref['sha256']
    return json.loads(body)

def quantile(values, percentile):
    rank = (len(values) * percentile + 99) // 100
    return sorted(values)[rank - 1]

def cap_compatible_with_target(samples, rate, target):
    """Largest uniform cap on the commit interval that meets the target in this sample."""
    pairs = [(r['complete_ns'] - r['commit_with_recovery_ns'], r['commit_with_recovery_ns'])
             for r in samples]
    if quantile([rest for rest, _ in pairs], rate) > target:
        return None
    low, high = 0, max(commit for _, commit in pairs) + 1
    while low + 1 < high:
        trial = (low + high) // 2
        if quantile([rest + min(commit, trial) for rest, commit in pairs], rate) <= target:
            low = trial
        else:
            high = trial
    return low if low < max(commit for _, commit in pairs) else None

def assess(root, workload):
    limits = json.loads(workload.read_bytes())['statistics']
    quantiles = {50: limits['p50_limit_ns'], 95: limits['p95_limit_ns']}
    assert quantiles == {50: 50_000_000, 95: 100_000_000}
    raw_index = (root / 'result.json').read_bytes()
    index = json.loads(raw_index)
    assert index['format'] == 'core038.endpoint145-ext4-diagnostic-matrix.v1'
    assert index['status'] == 'passed_diagnostic' and len(index['commands']) == 8
    assert all(v['exit_code'] == 0 and v['group_empty'] and v['stop_reason'] is None
               for v in index['commands'].values())
    assert set(row['case'] for row in index['cells']) == CASES and len(index['cells']) == 4
    results = []
    for cell in index['cells']:
        case = cell['case']
        data = confirmed(Path(cell['raw_timing']['path']), cell['raw_timing'])
        samples = data['samples']
        assert len(samples) == data['sample_count'] == 128 and samples == data['all_samples'][8:]
        assert data['full_original_eight_observations']
        assert all(r['exact_reply_history_record_support'] and sum(r[k] for k in PHASES) <= r['complete_ns']
                   for r in samples)
        stages = {k: {p: quantile([r[k] for r in samples], p) for p in quantiles}
                  for k in ('complete_ns', *PHASES)}
        assert stages['complete_ns'] == {50: cell['p50_ns'], 95: cell['p95_ns']}
        outcomes = {p: stages['complete_ns'][p] <= bound for p, bound in quantiles.items()}
        arithmetic = {k: {p: quantile([r['complete_ns'] - r[k] for r in samples], p) for p in quantiles}
                      for k in ('prepare_ns', 'commit_with_recovery_ns')}
        caps = {p: cap_compatible_with_target(samples, p, bound) if not outcomes[p] else None
                for p, bound in quantiles.items()}
        results.append(dict(case=case, sample_count=len(samples), raw_timing=cell['raw_timing'],
                            quantiles_ns=stages, meets_target=outcomes,
                            subtract_interval_ns=arithmetic, uniform_commit_cap_ns=caps))
    return dict(format='core038.endpoint145-phase-budget.v1', native_run=False,
                matrix_index_sha256=hashlib.sha256(raw_index).hexdigest(),
                binary=index['binary'], targets_ns=quantiles, cells=results)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('matrix', type=Path)
    parser.add_argument('workload', type=Path)
    parser.add_argument('--require-target', action='store_true')
    args = parser.parse_args()
    result = assess(args.matrix.absolute(), args.workload)
    print(json.dumps(result, indent=2))
    if args.require_target and not all(all(x['meets_target'].values()) for x in result['cells']):
        raise SystemExit(1)

if __name__ == '__main__':
    main()
