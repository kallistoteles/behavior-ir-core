"""Fresh complete private source candidate, with exact reviewed source frames."""
import hashlib
import json
import os
from pathlib import Path
import resource
import stat
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded, GateRunner37, allocation_check
from run import select_profile, select_allocation
from guarded_storage079 import observe, admit
from source_manifest import verify
from phase_profile_logic import require_closed
from admission_native081 import checked_tool
from callback_shapes089 import reshape
from retention_io068 import sync_retained
from shared_source084 import share


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    assert not guarded(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (240, 240))
    resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3, 8 * 1024**3))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    stage = guarded(P / 'callback089-source001')
    stage.mkdir(mode=0o700, exist_ok=False)
    for name in ['prepare_admission_callbacks089.py', 'callback_shapes089.py', 'test_callback_shapes089.py', 'shared_source084.py', 'test_shared_source084.py']:
        guarded(stage / name).write_bytes(read(F / 'inputs' / name))
    allocation = select_allocation(F, 'phase61')
    allocation_check(allocation)
    profile, digest = select_profile(F, 'data-reserve3824')
    gate = GateRunner37(profile_path=profile, expected_sha=digest, allocation_path=allocation)
    gate.control_paths = (F,)
    usage, free = observe(gate)
    growth = dict(cache_growth=4 * 1024**2, temporary_growth=0,
                  evidence_growth=16 * 1024, data_growth=16 * 1024)
    admit(gate.limits, usage, free, **growth)
    guarded(stage / 'preflight.json').write_text(json.dumps(dict(usage=usage, free=free, projection=growth)) + '\n')
    quality = json.loads(read(E / 'current-native-quality-022.json'))
    native = verify(R, E, quality['files_manifest'])
    require_closed(json.loads(read(E / 'admission088-stream001/receipt.json')),
                   json.loads(read(E / 'admission088-stream001-source-after.json')), {1})
    parent_root = guarded(P / 'source-candidates/admission088adapter001')
    parent_raw = read(parent_root / 'candidate-subject.json')
    parent = json.loads(parent_raw)
    assert parent['native_baseline'] == quality['files_manifest']
    parent_rows = {row['path']: row for row in parent['files']}
    assert set(parent_rows) == {row['path'] for row in native}
    names = ['crates/behavior-core/src/admit/mod.rs', 'crates/behavior-core/src/admit/bounds.rs', 'crates/behavior-core/src/decimal.rs']
    before = {name: read(parent_root / name).decode() for name in names}
    after, patches = reshape(before)
    guarded(stage / 'parent-subject.json').write_bytes(parent_raw)
    tools = json.loads(read(F / 'inputs/tools.json'))['native']
    checked_tool(tools['rustfmt'])
    final = {}
    for name in names:
        label = Path(name).stem
        guarded(stage / (label + '-before.rs')).write_text(before[name])
        guarded(stage / (label + '-unformatted.rs')).write_text(after[name])
        child = subprocess.run([tools['rustfmt']['path'], '--edition', '2024', '--emit', 'stdout'],
                               input=after[name].encode(), capture_output=True, timeout=60)
        guarded(stage / (label + '-rustfmt.stdout.txt')).write_bytes(child.stdout)
        guarded(stage / (label + '-rustfmt.stderr.txt')).write_bytes(child.stderr)
        assert child.returncode == 0
        final[name] = child.stdout
    target = guarded(P / 'source-candidates/admission089callbacks001')
    target.mkdir(mode=0o700, parents=True, exist_ok=False)
    bindings = []
    for row in native:
        relative = Path(row['path'])
        assert not {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json'} & set(relative.parts)
        source = guarded(parent_root / relative)
        raw = read(source)
        assert parent_rows[row['path']]['original_sha256'] == row['sha256']
        assert sha(raw) == parent_rows[row['path']]['candidate_sha256']
        data = final.get(row['path'], raw)
        destination = guarded(target / relative)
        destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if row['path'] in final:
            with destination.open('xb') as output:
                output.write(data)
            destination.chmod(stat.S_IMODE(source.stat().st_mode))
        else:
            share(source, destination, parent_rows[row['path']]['candidate_sha256'])
        bindings.append(dict(path=row['path'], original_sha256=row['sha256'],
                             parent_sha256=sha(raw), candidate_sha256=sha(data),
                             shared_immutable_inode=row['path'] not in final))
    changed_parent = [row['path'] for row in bindings if row['parent_sha256'] != row['candidate_sha256']]
    assert set(changed_parent) == set(names)
    subject = dict(format='core038.private-admission-callbacks089.v1', native_baseline=quality['files_manifest'],
        files=bindings, source_root=str(target), parent_source_root=str(parent_root),
        parent_subject_sha256=sha(parent_raw), changed_from_parent=changed_parent,
        patches=patches, inverse_exact_before_formatting=True, named_function_callbacks_replaced=3, inherited_string_function_adapters_replaced=2, inherited_source_parentheses_warnings_removed=4, inherited_first_match_loops=8, inherited_json_workers=32, inherited_clone_types=6, immutable_shared_source_files=sum(row['shared_immutable_inode'] for row in bindings),
        native_conformance='not_run', source_correspondence='unestablished',
        scope='Private source only. Replace three named callbacks in actual root bodies (checked-length error mapping, numeric bounds, decimal parsing) with closures calling the same function/constructor on the same input. Preserve invocation order, Option/Result short-circuiting, values/borrows, diagnostics, metadata, checks and public interfaces. Other source callback sites stay unchanged. Unchanged files use checked immutable inodes; copy before mutation. Source-frame inversion and finite comparisons establish no generic Rust/Lean/compiler/library/heap theorem or whole orchestration qualification.',
        whole_product_complete=False)
    body = (json.dumps(subject, separators=(',', ':')) + '\n').encode()
    guarded(target / 'candidate-subject.json').write_bytes(body)
    guarded(stage / 'subject.json').write_bytes(body)
    for row in bindings:
        assert sha(read(parent_root / row['path'])) == row['parent_sha256']
        assert sha(read(target / row['path'])) == row['candidate_sha256']
    verify(R, E, quality['files_manifest'])
    sync_retained([target / 'candidate-subject.json', stage / 'subject.json', stage / 'parent-subject.json',
        stage / 'preflight.json', *[stage / name for name in ['prepare_admission_callbacks089.py', 'callback_shapes089.py',
        'test_callback_shapes089.py']]], [stage, target])
    print(json.dumps(dict(private_candidate=str(target), files=len(bindings), changed_parent=changed_parent,
                         source_proof='unestablished', whole_product_complete=False)))


if __name__ == '__main__':
    main()
