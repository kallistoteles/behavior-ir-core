"""Private whole-workspace candidate: outline existing module-admission stages."""
import hashlib
import json
import os
from pathlib import Path
import re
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
from retention_io068 import sync_retained

sha = lambda raw: hashlib.sha256(raw).hexdigest()
OWNER = 'crates/behavior-core/src/admit/typecheck.rs'


def outline(source):
    begin = source.index('pub(crate) fn build_module(')
    end = source.index('\n/// Converts a value for storage', begin)
    original = source[begin:end]
    stages = [
        ('derived', '    let mut derived: BTreeMap<String, DerivedItem>', '\n    let mut invariants =',
         'w: &WModule, decls: &Decls, order: &[String], errs: &mut Vec<AdmissionError>',
         'BTreeMap<String, DerivedItem>', 'derived', 'w, &decls, &order, errs', ['decls']),
        ('invariants', '    let mut invariants =', '\n    // Module-level invariants',
         'w: &WModule, decls: &Decls, derived: &BTreeMap<String, DerivedItem>, errs: &mut Vec<AdmissionError>',
         'BTreeMap<String, InvariantItem>', 'invariants', 'w, &decls, &derived, errs', ['decls', 'derived']),
        ('globals', '    // Module-level invariants', '\n    let mut constraints =',
         'w: &WModule, decls: &Decls, derived: &BTreeMap<String, DerivedItem>, errs: &mut Vec<AdmissionError>',
         'BTreeMap<String, crate::semantic::module::GlobalInvariantItem>', 'global_invariants', 'w, &decls, &derived, errs', ['decls', 'derived']),
        ('constraints', '    let mut constraints =', '\n    // `Ref<T>` fields:',
         'w: &WModule, decls: &Decls, derived: &BTreeMap<String, DerivedItem>, errs: &mut Vec<AdmissionError>',
         'BTreeMap<String, ConstraintItem>', 'constraints', 'w, &decls, &derived, errs', ['decls', 'derived']),
        ('references', '    // `Ref<T>` fields:', '\n    let mut actions =',
         'decls: &Decls, constraints: &mut BTreeMap<String, ConstraintItem>',
         '()', '', '&decls, &mut constraints', ['decls']),
        ('actions', '    let mut actions =', '\n    // Every exact value',
         'w: &WModule, decls: &Decls, derived: &BTreeMap<String, DerivedItem>, errs: &mut Vec<AdmissionError>',
         'BTreeMap<String, ActionItem>', 'actions', 'w, &decls, &derived, errs', ['decls', 'derived']),
        ('reads', '    let mut reads: BTreeMap<String, ReadItem>', '\n    if !errs.is_empty()',
         'w: &WModule, decls: &Decls, derived: &BTreeMap<String, DerivedItem>, errs: &mut Vec<AdmissionError>',
         'BTreeMap<String, ReadItem>', 'reads', 'w, &decls, &derived, errs', ['decls', 'derived']),
    ]
    changed = original
    helpers = []
    patches = []
    for label, first, last, parameters, result, binding, arguments, borrowed in stages:
        assert original.count(first) == 1 and original.count(last) == 1
        start = original.index(first)
        stop = original.index(last, start)
        block = original[start:stop]
        body = block
        substitutions = []
        for name in borrowed:
            pattern = '&' + name + r'\b(?!\.)'
            body, count = re.subn(pattern, name, body)
            substitutions.append(dict(pattern=pattern, replacement=name, count=count))
        if label == 'derived':
            assert body.count('for name in &order {') == 1
            body = body.replace('for name in &order {', 'for name in order {')
        name = 'build_admission_' + label
        if binding:
            mutable = 'mut ' if label == 'constraints' else ''
            call = f'    let {mutable}{binding} = {name}({arguments});\n'
            tail = '\n    ' + binding + '\n'
        else:
            call = f'    {name}({arguments});\n'
            tail = '\n'
        helper = f'fn {name}({parameters}) -> {result} {{\n' + body + tail + '}\n\n'
        assert changed.count(block) == 1
        changed = changed.replace(block, call, 1)
        helpers.append(helper)
        patches.append(dict(name=name, original_block=block, outlined_body=body,
                            call=call, helper=helper, substitutions=substitutions))
    # Exact inverse frame, before formatting. This is a syntactic transformation
    # witness, not a proof of Rust semantics or the original admission relation.
    inverse = changed
    for row in reversed(patches):
        assert inverse.count(row['call']) == 1
        inverse = inverse.replace(row['call'], row['original_block'], 1)
    assert inverse == original
    candidate = source[:begin] + ''.join(helpers) + changed + source[end:]
    return candidate, patches, dict(before_lines=len(original.splitlines()), after_lines=len(changed.splitlines()))


def main():
    assert not guarded(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (240, 240))
    resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3, 8 * 1024**3))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    stage = guarded(P / 'admission-outline080-setup001')
    stage.mkdir(mode=0o700, exist_ok=False)
    controller = read(Path(__file__))
    guarded(stage / 'controller.py').write_bytes(controller)
    guarded(stage / 'source-before.json').write_text(json.dumps(dict(
        controller_sha256=sha(controller), scope='Before allocation, source/formatting or workspace setup.')) + '\n')
    allocation = select_allocation(F, 'phase56')
    allocation_check(allocation)
    profile, profile_sha = select_profile(F, 'data-reserve3824')
    gate = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
    gate.control_paths = (F,)
    usage, free = observe(gate)
    growth = dict(cache_growth=40 * 1024**2, temporary_growth=8 * 1024**2,
                  evidence_growth=16 * 1024, data_growth=16 * 1024)
    admit(gate.limits, usage, free, **growth)
    guarded(stage / 'preflight.json').write_text(json.dumps(dict(usage=usage, free=free,
        prospective_growth=growth, profile_sha256=profile_sha)) + '\n')
    quality = json.loads(read(E / 'current-native-quality-022.json'))
    refs = verify(R, E, quality['files_manifest'])
    target = guarded(P / 'source-candidates/admission080outline001')
    target.mkdir(mode=0o700, parents=True, exist_ok=False)
    bindings = []
    for row in refs:
        relative = Path(row['path'])
        assert not {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json'} & set(relative.parts)
        path = guarded(R / relative)
        raw = read(path)
        assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
        destination = guarded(target / relative)
        destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with destination.open('xb') as stream:
            stream.write(raw)
        os.chmod(destination, stat.S_IMODE(path.stat().st_mode))
        bindings.append(dict(path=row['path'], original_sha256=row['sha256'], candidate_sha256=row['sha256']))
    original = read(R / OWNER)
    guarded(stage / 'typecheck-before.rs').write_bytes(original)
    candidate, patches, shape = outline(original.decode())
    guarded(stage / 'typecheck-unformatted.rs').write_text(candidate)
    tool = guard_owned_path(Path('/nix/store/6w2dzfizkrgkjz3bgb9mm8y0fb4pmizq-rust-minimal-1.98.1/bin/rustfmt'))
    tool = guarded(tool.resolve())
    child = subprocess.run([str(tool), '--edition', '2024', '--emit', 'stdout'],
        input=candidate.encode(), capture_output=True, timeout=60)
    guarded(stage / 'rustfmt.stdout.txt').write_bytes(child.stdout)
    guarded(stage / 'rustfmt.stderr.txt').write_bytes(child.stderr)
    assert child.returncode == 0
    final = child.stdout
    guarded(target / OWNER).write_bytes(final)
    guarded(stage / 'typecheck-final.rs').write_bytes(final)
    changed = []
    for row in bindings:
        raw = read(target / row['path'])
        row['candidate_sha256'] = sha(raw)
        if row['candidate_sha256'] != row['original_sha256']:
            changed.append(row['path'])
    assert changed == [OWNER]
    subject = dict(format='core038.private-admission-outline080.v1', files=bindings,
        native_baseline=quality['files_manifest'], changed_files=changed, outlined_stages=len(patches),
        exact_inverse_before_formatting=True, frame=patches, shape=shape,
        source_root=str(target), controller_sha256=sha(controller),
        scope='Private feasibility candidate only. Seven existing stages outlined in existing order, with borrowed arguments normalized. No new public interface, library, tool fork, identity or trust/finality change. Syntactic inverse and formatting are not native/semantic proof or conformance.',
        native_conformance='not_run', source_correspondence='unestablished', whole_product_complete=False)
    guarded(target / 'candidate-subject.json').write_text(json.dumps(subject, separators=(',', ':')) + '\n')
    guarded(stage / 'subject.json').write_text(json.dumps(subject, separators=(',', ':')) + '\n')
    verify(R, E, quality['files_manifest'])
    sync_retained([stage / name for name in ['controller.py', 'source-before.json', 'preflight.json',
        'typecheck-before.rs', 'typecheck-unformatted.rs', 'typecheck-final.rs', 'rustfmt.stdout.txt',
        'rustfmt.stderr.txt', 'subject.json']] + [target / OWNER, target / 'candidate-subject.json'], [stage, target])
    print(json.dumps(dict(private_root=str(target), copied_native_inputs=len(bindings), changed_files=changed,
        stages=len(patches), shape=shape, native_source_unchanged=True, whole_product_complete=False)))


if __name__ == '__main__':
    main()
