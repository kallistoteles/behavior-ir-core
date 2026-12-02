"""Re-derive the exact 055 source/proof/control result; no whole-Core claim."""
import hashlib
import json
from pathlib import Path
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from phase_profile_logic import require_closed
from wire_variant_bridge import verify_variant
from wire_generated_identity import verify_generated_sources

RUNS = {
    'phase33-red001': 1, 'phase33-green001': 0,
    'wire-primitive-extract001': 1, 'wire-primitive-translate002': 0,
    'wire-generated-fence001': 0, 'wire-primitive-proof001': 1,
    'wire-primitive-smoke002': 1, 'wire-primitive-proof002': 0,
    'wire-source-mutant-prepare001': 0, 'wire-source-mutant-extract001': 0,
    'wire-source-mutant-bridge001': 1, 'wire-source-mutant-bridge002': 0,
    'wire-source-mutant-proof001': 1, 'wire-source-benign-prepare001': 0,
    'wire-source-benign-extract001': 0, 'wire-source-benign-bridge001': 0,
    'wire-source-benign-proof001': 0, 'wire-native-control001': 1,
    'wire-native-control002': 1, 'wire-native-control003': 1,
    'wire-native-control004': 0, 'wire-proof-weak001': 1,
    'wire-proof-axiom001': 1, 'wire-generated-control001': 0,
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(read(guarded(path)))


def closure(run, code):
    receipt_raw = read(F / 'evidence' / run / 'receipt.json')
    after_raw = read(F / 'evidence' / (run + '-source-after.json'))
    receipt, after = json.loads(receipt_raw), json.loads(after_raw)
    require_closed(receipt, after, {code})
    subject_raw = read(F / 'evidence' / (run + '-subject.json'))
    assert sha(subject_raw) == receipt['source_subject_ref']['sha256']
    for channel in ['stdout', 'stderr']:
        assert sha(read(F / 'evidence' / run / (channel + '.txt'))) == receipt[channel + '_sha256']
    return dict(run=run, exit_code=code, receipt_sha256=sha(receipt_raw),
                source_after_sha256=sha(after_raw), subject_sha256=sha(subject_raw))


def derive():
    closed = [closure(run, code) for run, code in RUNS.items()]
    roots = load(F / 'inputs/wire-primitive-roots.json')
    assert len(roots) == 9
    positive = []
    for run, name, translation in [('wire-primitive-proof002', 'wire055proof002', 'wire055002'),
                                   ('wire-source-benign-proof001', 'wire055benignproof001', 'wire055benign002')]:
        work = guarded(P / 'wire-primitive-proofs' / name)
        result = load(work / 'check/result.json')
        subject = load(work / 'subject.json')
        assert result['status'] == 'proved_for_declared_subject' and len(result['audit']) == 9
        assert result['export_policy']['declaration_count'] == 731
        assert result['literal_replay_control']['rejection_exit_code'] == 1
        assert result['all_imported_constants_rechecked'] is False
        assert load(work / 'roots.json') == roots
        assert b'fresh default kernel accepts' in read(work / 'check/fresh-kernel/stdout.txt')
        for row in subject['sources']:
            path = work / 'project' / (row['module'].replace('.', '/') + '.lean')
            raw = read(path)
            assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
            if row['module'].startswith('Core038.'):
                assert raw == read(F / 'model' / (row['module'].replace('.', '/') + '.lean'))
            else:
                filename = row['module'].split('.')[-1] + '.lean'
                assert raw == read(P / 'typing-translations' / translation / 'generated' / filename)
        positive.append(dict(run=run, work=name, result_sha256=sha(read(work / 'check/result.json')),
                             roots=9, selected_declarations=731, invalid_proof_rejected=True))
    production = guarded(P / 'typing-translations/wire055002')
    ps = load(production / 'subject.json')
    assert ps['source_mode'] == 'production' and ps['no_added_opacity_or_exclusion']
    assert read(production / 'owner.rs') == read(R / ps['source_owner']['path'])
    assert sha(read(production / 'behavior_core.llbc')) == ps['llbc_sha256']
    assert read(production / 'behavior_core.llbc') == read(P / 'typing-extractions/wire055001/behavior_core.llbc')
    fence = load(F / 'evidence/wire-generated-fence-001.json')
    verify_generated_sources(production / 'generated', fence)
    for name in ['Types.lean', 'Funs.lean', 'BehaviorCore.lean']:
        assert read(production / 'generated' / name) == read(P / 'wire-generated-fence001/generated' / name)
    for case, name, translated in [('mutant', 'wire055mut001', 'wire055mut002'),
                                    ('benign', 'wire055benign001', 'wire055benign002')]:
        root, _ = verify_variant(name, case)
        work = P / 'typing-translations' / translated
        sub = load(work / 'subject.json')
        assert read(work / 'owner.rs') == read(root / sub['source_owner']['path'])
        assert sha(read(work / 'behavior_core.llbc')) == sub['llbc_sha256']
        assert load(work / 'body-closure.json')['complete']
        verify_generated_sources(work / 'generated', load(work / 'generated-fence.json'))
    mutant = P / 'wire-primitive-proofs/wire055mutproof001'
    assert load(mutant / 'BehaviorCore.Funs.command.json')['exit_code'] == 0
    assert load(mutant / 'Core038.WirePrimitive.command.json')['exit_code'] == 1
    error = read(mutant / 'Core038.WirePrimitive.stdout.txt')
    assert b'Tactic `rfl` failed' in error and b'case Bool' in error
    assert read(mutant / 'project/Core038/WirePrimitive.lean') == read(F / 'model/Core038/WirePrimitive.lean')
    for name, message in [('wire055weak001', b'Wrong expected theorem type'),
                           ('wire055axiom001', b'Unexpected transitive axiom')]:
        work = P / 'wire-primitive-proofs' / name
        assert load(work / 'Core038.WirePrimitive.command.json')['exit_code'] == 0
        assert load(work / 'Audit.command.json')['exit_code'] == 1
        assert message in read(work / 'Audit.stdout.txt')
    native = load(P / 'wire-native-control004/result.json')
    assert native['baseline_rejects'] and native['actual_rust_mutant_incorrectly_accepts']
    assert native['production_applications_unchanged']
    tamper = load(P / 'wire-generated-control001/result.json')
    assert tamper['original_passes'] and len(tamper['controls']) == 3
    reclaimed = sum(load(F / 'evidence' / ('checker-dedup-' + label + '-result.json'))['unique_apparent_bytes_reclaimed']
                    for label in ['eval055001', 'eval055002', 'eval055003'])
    return dict(format='core038.actual-wire-primitive-result.v1', closed_runs=closed, positive=positive,
                actual_source_mutation_rejected_at='classification_exact/Bool', benign_actual_source_rechecked=True,
                native_mutation_changes_admission=True, native_control='wire-native-control004',
                weakened_type_rejected=True, injected_axiom_rejected=True, generated_source_controls=tamper,
                checker_unique_apparent_bytes_reclaimed=reclaimed,
                current_native_quality='017', native_source_changed=False,
                scope='Nine universal value-level laws for the production-generated prim_of classifier and complete lossless wire-type bridge. Actual private Rust body mutation rejects at the semantic equation and changes public native admission; benign actual Rust comment rechecks. Native heap/compiler/cfg, complete admission/evaluation, P1-P8/Safety, original observations, full performance/lifecycle and independent release remain open. No task checkbox closed.',
                failed_attempts=dict(extract001='Optional unknown-external diagnostic crashes after complete Charon body extraction; unchanged LLBC translates separately.',
                    proof001_smoke002='Lean pattern binder syntax errors; failed modules are retained.',
                    mutant_bridge001='Controller incorrectly required no nonlocal preset declarations; corrected to require exactly one complete local body. Not a source/proof success.',
                    native001='Pinned executable symlink rejected before compilation.', native002='Completed Cargo build; controller rejected actual top-level rlib location.',
                    native003='Missing mandatory fixture locations; both implementations rejected at decoding. Not a semantic control success.'),
                whole_product_complete=False)


if __name__ == '__main__':
    mode = sys.argv[1]
    assert mode in ['write', 'check']
    value = derive()
    path = guarded(F / 'evidence/wire-primitive-001.json')
    if mode == 'write':
        assert not path.exists()
        path.write_text(json.dumps(value, indent=2) + '\n')
    else:
        assert load(path) == value
    print(json.dumps(dict(positive_subjects=len(value['positive']), roots_each=9, closed_precursors=len(value['closed_runs']),
                          actual_source_control=True, native_control=True, whole_product_complete=False)))
