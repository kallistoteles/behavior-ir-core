"""Trace only a new owned child; separate publication syncs from audit reads."""
import hashlib
import json
from pathlib import Path
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from source_manifest import verify
from phase_profile_logic import require_closed, parse_io_trace
from endpoint_baseline import command, executable_digest, validate_result
from endpoint_hash_compare import compare

sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(guarded(path)))
plan = load(F / 'inputs/commit-cost-trace-plan-066.json')
quality = load(E / 'current-native-quality-018.json')
verify(R, E, quality['files_manifest'])
assert load(E / 'commit-cost-restoration-066.json')['exact_production_source_restored']
for run in ['commit-cost-build001', 'commit-cost-probe-run001', 'commit-cost-probe-compare001']:
    require_closed(load(E / run / 'receipt.json'), load(E / (run + '-source-after.json')), {0})
work = guarded(P / 'commit-cost066-probe001')
frame = load(work / 'source-frame.json')
assert load(E / 'commit-cost-build001-subject.json')['files_manifest'] == frame['variant_native_source_manifest']
build = load(work / 'build-result.json'); binary = guarded(work / 'endpoint.exe')
assert executable_digest(binary) == build['binary_sha256'] == plan['binary_sha256']
tracer = guarded(plan['tracer']); assert executable_digest(tracer) == plan['tracer_sha256']
stage = guarded(P / 'commit-cost066-trace001'); stage.mkdir(mode=0o700, exist_ok=False)
guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
root = guarded(P / 'tmp/commit-cost066-trace001'); assert not root.exists()
trace = guarded(stage / 'trace.txt'); case = plan['case']
argv = [str(tracer), '-qq', '-f', '-yy', '-ttt', '-T', '-s', '4096', '-e',
        'trace=fsync,fdatasync,rename,renameat,renameat2', '-o', str(trace),
        str(binary), 'run', str(root)] + [str(case[key]) for key in ['population','history','warmup','samples']]
command(stage, 'trace', argv, 120)
native = load(root / 'result.json'); validate_result(native, case)
text = read(trace).decode()
syncs, renames, groups = parse_io_trace(text, root, case['history'])
publication_pairs = []
for offset, entry in enumerate(syncs):
    if 'published_path' not in entry or entry['role'] not in ['commit_support', 'commit_transition']:
        continue
    following = syncs[offset + 1]
    assert following['kind'] == 'directory' and following['role'] == entry['role']
    publication_pairs.append(dict(role=entry['role'], published_path=entry['published_path'],
                                 file_sync=entry, directory_sync=following,
                                 sync_wall_ns=entry['wall_ns'] + following['wall_ns']))
assert len(publication_pairs) == 4
assert sum(row['role'] == 'commit_support' for row in publication_pairs) == 2
assert sum(row['role'] == 'commit_transition' for row in publication_pairs) == 2
rows = compare(P / 'tmp/commit-cost066-baseline1', root)
assert rows == compare(P / 'tmp/commit-cost066-baseline2', root) and len(rows) == 17
result = dict(format='core038.commit-cost-sync.v1', trace_sha256=sha(read(trace)),
              tracer_sha256=plan['tracer_sha256'], binary_sha256=build['binary_sha256'],
              compiled_source_manifest=frame['variant_native_source_manifest'],
              current_runtime_source_manifest=quality['files_manifest'],
              production_source_restored=True, native_result=native,
              all_syncs=syncs, renames=renames, inclusive_role_groups=groups,
              measured_publication_pairs=publication_pairs, exact_original_files=rows,
              interpretation=plan['interpretation'], controller_sha256=sha(read(Path(__file__))),
              whole_product_complete=False)
guarded(E / 'commit-cost-sync-066.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(dict(prefix='CORE066', exact_original_files=17,
                     measured_publication_sync_ms=[dict(role=row['role'], path=row['published_path'], ms=row['sync_wall_ns']/1e6) for row in publication_pairs],
                     inclusive_role_groups=groups)))
