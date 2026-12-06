"""Recompute the bounded endpoint trace without using the runner's classifiers."""

import hashlib
import json
import re
from decimal import Decimal
from pathlib import Path
import sys

P = Path('/var/tmp/behavior-ir-core036-v2/w039')
ROOT = Path('/data/repos/behavior-ir-core-033')
sys.path.insert(0, str(ROOT/'experiments/kernel037'))
from runner import guarded, read

FORBIDDEN = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json'}

TIME = re.compile(r' = 0\s+<([0-9.]+)>$')
SYNC = re.compile(r'\bfsync\([0-9]+<([^>]+)>\)')
RENAME = re.compile(r'\brename\("([^"]+)", "([^"]+)"\)')


def load(path):
    return json.loads(read(safe(path)))


def safe(path):
    assert path.is_absolute() and not (set(path.parts) & FORBIDDEN)
    assert path.is_relative_to(P/'tmp') or path.is_relative_to(Path(__file__).absolute().parent)
    return guarded(path)


def identity(path):
    body = read(safe(path))
    return dict(path=str(path), bytes=len(body), sha256=hashlib.sha256(body).hexdigest())


def only(iterable):
    items = list(iterable)
    if len(items) != 1:
        raise ValueError(f'expected one matching trace row, found {len(items)}')
    return items[0]


def elapsed(line):
    m = TIME.search(line)
    if m is None:
        raise ValueError('persistence call did not report success')
    return int(Decimal(m[1]) * 10**9)


def attribution(raw, root, samples):
    lines = read(safe(raw)).decode().splitlines()
    completed_syncs = [(i, Path(m[1]), elapsed(line))
                       for i, line in enumerate(lines) if (m := SYNC.search(line))]
    parsed_renames = [(i, Path(m[1]), Path(m[2]))
                      for i, line in enumerate(lines) if (m := RENAME.search(line))]
    assert len({i for i, _, _ in completed_syncs}) == len(completed_syncs)
    syncs_by_index = {i: (path, wall) for i, path, wall in completed_syncs}

    def pair(file_index, directory_index, path):
        directory_path, directory_ns = syncs_by_index[directory_index]
        assert directory_path == path.parent
        _, file_ns = syncs_by_index[file_index]
        return dict(file_ns=file_ns, directory_ns=directory_ns,
                    reported_wall_ns=file_ns + directory_ns)

    def publication(target):
        index, staging, _ = only(rec for rec in parsed_renames if rec[2] == target)
        assert staging.parent == target.parent and staging.name.startswith('journal-stage-')
        assert syncs_by_index[index - 1][0] == staging
        return index, pair(index - 1, index + 1, target)

    def direct(target):
        index, _, _ = only(rec for rec in completed_syncs if rec[1] == target)
        return index, pair(index, index + 1, target)

    summaries = []
    for sample in samples:
        index = sample['index']
        support = root/'journal'/f'operation-operation-{index:04d}.json'
        journal = root/'journal'/f'journal-{sample["position"]:020d}.json'
        response = root/'responses'/f'response-{index:04d}.json'
        support_line, support_spans = publication(support)
        publication_line, publication_spans = publication(journal)
        response_line, response_spans = direct(response)
        read_line, read_spans = direct(journal)
        assert support_line < publication_line < response_line < read_line
        barriers = dict(recovery_support=support_spans, transition_publication=publication_spans,
                        response_delivery=response_spans, post_delivery_journal_read=read_spans)
        commit_barriers = support_spans['reported_wall_ns'] + publication_spans['reported_wall_ns']
        response_barriers = response_spans['reported_wall_ns']
        assert commit_barriers <= sample['commit_with_recovery_ns']
        assert response_barriers <= sample['delivery_ns']
        remainder = sample['complete_ns'] - commit_barriers - response_barriers
        summaries.append(dict(index=index, position=sample['position'], action=sample['action'],
                              barriers=barriers, commit_barriers_ns=commit_barriers,
                              response_barriers_ns=response_barriers, complete_ns=sample['complete_ns'],
                              complete_minus_traced_product_barriers_ns=remainder))
    return summaries


def check_run(name):
    work = P/'tmp'/f'endpoint127-{name}'
    result_path = work/'result.json'
    result = load(result_path)
    assert result['source_unchanged'] and result['diagnostic_target_met'] is False
    assert len(result['commands']) == 2
    assert result['controller'] == identity(Path(result['controller']['path']))
    assert all(row['exit_code']==0 and row['group_empty'] and row['stop_reason'] is None
               for row in result['commands'].values())
    root = work/'products'
    assert result['recovery']['no_append'] and result['recovery']['exact_original_response']
    files = result['non_timing_products']
    assert len(files) == 22 and len({row['name'] for row in files}) == 22
    for row in files:
        name = Path(row['name'])
        assert not name.is_absolute() and '..' not in name.parts
        assert name.name not in {'parameters.bin','compression_prover_key.bin'}
        found = identity(root/name)
        assert found['bytes']==row['bytes'] and found['sha256']==row['sha256']
    return result_path, result, root


def main():
    before_path, before, _ = check_run('baseline')
    stopped_path, stopped, stopped_root = check_run('trace')
    confirmed_path, confirmed, confirmed_root = check_run('trace-confirmed')
    assert before['non_timing_products']==stopped['non_timing_products']==confirmed['non_timing_products']
    rows = []
    for label, result, root in [('first-trace', stopped, stopped_root),
                                ('confirmed-trace', confirmed, confirmed_root)]:
        raw = root.parent/'syscalls.txt'
        measured = attribution(raw,root,result['workload']['samples'])
        assert read(safe(raw)).endswith(b'\n')
        rows.append(dict(label=label, trace=identity(raw), sample_results=measured))
    assert rows[-1]['trace']==confirmed['trace_raw']
    assert rows[-1]['sample_results']==confirmed['trace_partition']
    print(json.dumps(dict(receipts=[identity(p) for p in (before_path,stopped_path,confirmed_path)],
                          identical_non_timing_products=22, traced=rows,
                          native=before['native'], binary=before['binary'],
                          baseline_samples=before['workload']['samples'],
                          trace_partition_controls=confirmed['trace_partition_controls'],
                          full_slo_acceptance=False, whole_product_complete=False), indent=2))


if __name__ == '__main__':
    main()
