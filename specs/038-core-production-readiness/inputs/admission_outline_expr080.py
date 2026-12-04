"""Private complete-source candidate: outline expression cases after the failed assembly candidate."""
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
from runner import read, guarded, guard_owned_path, allocation_check, GateRunner37
from run import select_profile, select_allocation
from guarded_storage079 import observe, admit
from source_manifest import verify
from phase_profile_logic import require_closed
from retention_io068 import sync_retained

OWNER = 'crates/behavior-core/src/admit/typecheck.rs'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def outline(source):
    begin = source.index('    fn expr(&mut self, w: &WExpr) -> Option<Expr> {')
    end = source.index('\n    /// Reports `QUERY_NOT_ALLOWED`', begin)
    original = source[begin:end]
    stages = [
        ('literal', '            WExprKind::Lit { ty, value } => {\n', '            WExprKind::Field {',
         'ty: &crate::wire::WType, value: &serde_json::Value', 'ty, value'),
        ('field', '            WExprKind::Field { param, field } => {\n', '            WExprKind::Param(',
         'param: &String, field: &String', 'param, field'),
        ('param', '            WExprKind::Param(name) => {\n', '            WExprKind::Derived {',
         'name: &String', 'name'),
        ('derived', '            WExprKind::Derived { name, args } => {\n', '            WExprKind::Select {',
         'name: &String, args: &Vec<String>', 'name, args'),
        ('membership', '            WExprKind::In { arg, values } => {\n', '            WExprKind::Wrap {',
         'arg: &WExpr, values: &Vec<serde_json::Value>', 'arg, values'),
        ('wrap', '            WExprKind::Wrap { nominal, arg } => {\n', '            WExprKind::Rescale {',
         'nominal: &String, arg: &WExpr', 'nominal, arg'),
        ('rescale', '            WExprKind::Rescale {\n                nominal,\n                rounding,\n                arg,\n            } => {\n',
         '            WExprKind::StrictUnwrap(', 'nominal: &String, rounding: &String, arg: &WExpr', 'nominal, rounding, arg'),
        ('strict_unwrap', '            WExprKind::StrictUnwrap(arg) => {\n', '            WExprKind::EnumMap {',
         'arg: &WExpr', 'arg'),
        ('operator', '            WExprKind::Op { op, args } => {\n', None,
         'op: &OpName, args: &Vec<WExpr>', 'op, args'),
    ]
    changed = original
    helpers, patches = [], []
    for label, first, last, parameters, arguments in stages:
        assert original.count(first) == 1
        start = original.index(first)
        stop = original.index(last, start) if last else original.rindex('        }\n    }')
        block = original[start:stop]
        assert block.endswith('            }\n')
        body = block[len(first):-len('            }\n')]
        method = 'admission_expr_' + label
        assert ('fn ' + method + '(') not in source
        pattern = first[:-len(' => {\n')]
        call = pattern + ' => self.' + method + '(' + arguments + ', loc),\n'
        # Copy body bytes exactly; formatting happens only after the inverse
        # check. References retain their original String/Vec carrier types.
        helper = '    fn ' + method + '(&mut self, ' + parameters + ', loc: &Loc) -> Option<Expr> {\n' + body + '    }\n\n'
        assert changed.count(block) == 1
        changed = changed.replace(block, call, 1)
        helpers.append(helper)
        patches.append(dict(name=method, original_block=block, helper=helper, call=call))
    inverse = changed
    for patch in reversed(patches):
        assert inverse.count(patch['call']) == 1
        inverse = inverse.replace(patch['call'], patch['original_block'], 1)
    assert inverse == original
    return source[:begin] + ''.join(helpers) + changed + source[end:], patches, dict(
        before_lines=len(original.splitlines()), after_lines=len(changed.splitlines()))


def main():
    assert not guarded(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (240, 240))
    resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3, 8 * 1024**3))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    stage = guarded(P / 'admission080-combined-setup001')
    stage.mkdir(mode=0o700, exist_ok=False)
    controller = read(Path(__file__))
    guarded(stage / 'controller.py').write_bytes(controller)
    allocation = select_allocation(F, 'phase57')
    allocation_check(allocation)
    profile, profile_sha = select_profile(F, 'data-reserve3824')
    gate = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
    gate.control_paths = (F,)
    usage, free = observe(gate)
    growth = dict(cache_growth=40 * 1024**2, temporary_growth=8 * 1024**2,
                  evidence_growth=16 * 1024, data_growth=16 * 1024)
    admit(gate.limits, usage, free, **growth)
    guarded(stage / 'preflight.json').write_text(json.dumps(dict(usage=usage,
        free=free, prospective_growth=growth, controller_sha256=sha(controller))) + '\n')
    quality = json.loads(read(E / 'current-native-quality-022.json'))
    native = verify(R, E, quality['files_manifest'])
    for name in ['admission080-outline001', 'admission080-expr002']:
        require_closed(json.loads(read(E / name / 'receipt.json')),
            json.loads(read(E / (name + '-source-after.json'))), {1})
    parent_root = guarded(P / 'source-candidates/admission080outline001')
    parent_raw = read(parent_root / 'candidate-subject.json')
    parent = json.loads(parent_raw)
    assert parent['native_baseline'] == quality['files_manifest']
    by_name = {row['path']: row for row in parent['files']}
    assert len(by_name) == len(native) and set(by_name) == {row['path'] for row in native}
    for row in native:
        previous = by_name[row['path']]
        assert previous['original_sha256'] == row['sha256']
        if row['path'] != OWNER:
            assert previous['candidate_sha256'] == row['sha256']
    before = read(parent_root / OWNER)
    assert sha(before) == by_name[OWNER]['candidate_sha256']
    guarded(stage / 'parent-subject.json').write_bytes(parent_raw)
    guarded(stage / 'typecheck-before.rs').write_bytes(before)
    candidate, patches, shape = outline(before.decode())
    guarded(stage / 'typecheck-unformatted.rs').write_text(candidate)
    target = guarded(P / 'source-candidates/admission080combined001')
    target.mkdir(mode=0o700, parents=True, exist_ok=False)
    bindings = []
    for row in native:
        relative = Path(row['path'])
        assert not {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json'} & set(relative.parts)
        path = guarded(R / relative)
        raw = read(path)
        assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
        destination = guarded(target / relative)
        destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with destination.open('xb') as out:
            out.write(raw)
        os.chmod(destination, stat.S_IMODE(path.stat().st_mode))
        bindings.append(dict(path=row['path'], original_sha256=row['sha256'], candidate_sha256=row['sha256']))
    tool = json.loads(read(F / 'inputs/tools.json'))['native']['rustfmt']
    path = guarded(guard_owned_path(Path(tool['path'])).resolve())
    assert path.stat().st_size <= 512 * 1024**2
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(65536), b''):
            digest.update(block)
    assert digest.hexdigest() == tool['sha256']
    child = subprocess.run([str(path), '--edition', '2024', '--emit', 'stdout'],
        input=candidate.encode(), capture_output=True, timeout=60)
    guarded(stage / 'rustfmt.stdout.txt').write_bytes(child.stdout)
    guarded(stage / 'rustfmt.stderr.txt').write_bytes(child.stderr)
    assert child.returncode == 0
    final = child.stdout
    guarded(target / OWNER).write_bytes(final)
    guarded(stage / 'typecheck-final.rs').write_bytes(final)
    for row in bindings:
        row['candidate_sha256'] = sha(read(target / row['path']))
    changed = [row['path'] for row in bindings if row['original_sha256'] != row['candidate_sha256']]
    assert changed == [OWNER]
    subject = dict(format='core038.private-combined-admission080.v1', files=bindings,
        native_baseline=quality['files_manifest'], changed_files=changed, frame=patches,
        parent_subject_sha256=sha(parent_raw), parent_typecheck_sha256=sha(before),
        parent_stages=7, expression_stages=len(patches), shape=shape,
        exact_inverse_before_formatting=True, source_root=str(target), controller_sha256=sha(controller),
        native_conformance='not_run', source_correspondence='unestablished',
        scope='Private whole-source candidate,7 existing assembly helpers plus9 copied expression-case helpers. Dispatch order, original body bytes and borrowed String/Vec carriers preserved before formatting. Syntactic inverse/formatting do not establish native semantics, heap/depth behavior or proof correspondence. Full admit_wire extraction and exact native compatibility remain required; no production integration.',
        whole_product_complete=False)
    raw = (json.dumps(subject, separators=(',', ':')) + '\n').encode()
    guarded(target / 'candidate-subject.json').write_bytes(raw)
    guarded(stage / 'subject.json').write_bytes(raw)
    verify(R, E, quality['files_manifest'])
    sync_retained([stage / name for name in ['controller.py', 'preflight.json', 'parent-subject.json',
        'typecheck-before.rs', 'typecheck-unformatted.rs', 'typecheck-final.rs', 'rustfmt.stdout.txt',
        'rustfmt.stderr.txt', 'subject.json']] + [target / OWNER, target / 'candidate-subject.json'], [stage, target])
    print(json.dumps(dict(private_root=str(target), copied_native_inputs=len(bindings),
        expression_stages=len(patches), shape=shape, native_source_unchanged=True, whole_product_complete=False)))


if __name__ == '__main__':
    main()
