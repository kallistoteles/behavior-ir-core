"""Rederive actual-source command classifier evidence without a Core claim."""
import hashlib
import json
from pathlib import Path
import re
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from phase_profile_logic import require_closed
from command_variant_bridge import verify_variant
from wire_generated_identity import verify_generated_sources
from endpoint_baseline import executable_digest

RUNS = {
    'command-scalar-extract001': 0, 'command-generated-fence001': 0,
    'command-scalar-smoke001': 1, 'command-scalar-smoke002': 0,
    'command-scalar-proof002': 0, 'command-source-mutant-prepare001': 0,
    'command-source-mutant-extract001': 0, 'command-source-mutant-bridge001': 1,
    'command-source-mutant-bridge002': 0, 'command-source-mutant-proof001': 1,
    'command-source-benign-prepare001': 0, 'command-source-benign-extract001': 0,
    'command-source-benign-bridge001': 0, 'command-source-benign-proof001': 0,
    'command-scalar-audits001': 0, 'command-native-control001': 0,
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(read(guarded(path)))


def closure(run, code):
    raw, after_raw = read(F / 'evidence' / run / 'receipt.json'), read(F / 'evidence' / (run + '-source-after.json'))
    receipt, after = json.loads(raw), json.loads(after_raw)
    require_closed(receipt, after, {code})
    assert sha(read(F / 'evidence' / (run + '-subject.json'))) == receipt['source_subject_ref']['sha256']
    for channel in ['stdout', 'stderr']:
        assert sha(read(F / 'evidence' / run / (channel + '.txt'))) == receipt[channel + '_sha256']
    return dict(run=run, exit_code=code, receipt_sha256=sha(raw), source_after_sha256=sha(after_raw))


def derive():
    closed = [closure(run, code) for run, code in RUNS.items()]
    original = P / 'typing-extractions/command058001'
    subject, outcome, body = [load(original / name) for name in ['subject.json', 'result.json', 'body-closure.json']]
    assert subject['source_mode'] == 'production' and subject['projection'] is None
    assert outcome['charon_succeeded'] and outcome['aeneas_succeeded']
    assert subject['config']['roots'] == ['crate::commands::supported_scalar']
    owner = subject['config']['owner']
    assert owner['path'] == 'crates/behavior-core/src/commands.rs'
    assert read(original / 'types.rs') == read(R / owner['path'])
    assert sha(read(R / owner['path'])) == owner['sha256'] == body['owner_sha256']
    assert body['complete'] and len(body['methods']) == 1 and body['methods'][0]['name'] == 'supported_scalar'
    assert sha(read(original / 'behavior_core.llbc')) == body['llbc_sha256']
    ir = load(original / 'behavior_core.llbc')
    assert not ir['has_errors']
    declarations = [row for row in ir['translated']['fun_decls'] if row]
    functions = [row for row in declarations if row['item_meta']['is_local']]
    assert len(functions) == 1 and 'Structured' in functions[0]['body']
    assert all(row['body'] == 'Opaque' for row in declarations if not row['item_meta']['is_local'])
    calls = []
    def inspect_calls(value):
        if isinstance(value, dict):
            for key, child in value.items():
                if key == 'Call':
                    calls.append(child['call']['func'])
                inspect_calls(child)
        elif isinstance(value, list):
            for child in value:
                inspect_calls(child)
    inspect_calls(functions[0]['body'])
    assert len(calls) == 1 and calls[0]['Regular']['kind'] == {'Fun': functions[0]['def_id']}
    fence = load(F / 'evidence/command-generated-fence-001.json')
    assert fence['reproduction_equal'] and fence['llbc_sha256'] == body['llbc_sha256']
    verify_generated_sources(original / 'generated', fence)
    for name in ['Types.lean', 'Funs.lean', 'BehaviorCore.lean', 'TypesExternal_Template.lean']:
        assert read(original / 'generated' / name) == read(P / 'command-generated-fence001/generated' / name)
    variants = []
    for name, case, extraction_name, translation_name in [
            ('command058mut001', 'mutant', 'command058mut001', 'command058mut003'),
            ('command058benign001', 'benign', 'command058benign001', 'command058benign002')]:
        root, projection = verify_variant(name, case)
        extraction, translation = P / 'typing-extractions' / extraction_name, P / 'typing-translations' / translation_name
        translated = load(translation / 'subject.json')
        assert translated['source_mode'] == 'isolated_candidate_not_production' and translated['no_added_opacity_or_exclusion']
        assert translated['variant']['projection_sha256'] == sha(read(root / 'candidate-subject.json'))
        assert load(extraction / 'subject.json')['projection'] == projection
        assert read(translation / 'owner.rs') == read(root / owner['path'])
        assert read(extraction / 'behavior_core.llbc') == read(translation / 'behavior_core.llbc')
        assert sha(read(translation / 'behavior_core.llbc')) == translated['llbc_sha256']
        variant_fence = load(translation / 'generated-fence.json')
        verify_generated_sources(translation / 'generated', variant_fence)
        for filename in ['Types.lean', 'Funs.lean', 'BehaviorCore.lean', 'TypesExternal_Template.lean']:
            assert read(translation / 'generated' / filename) == read(extraction / 'generated' / filename)
        template = read(translation / 'generated/TypesExternal_Template.lean')
        assert (len(template), sha(template)) == (variant_fence['external_template']['bytes'], variant_fence['external_template']['sha256'])
        variants.append(dict(case=case, native_source_files=len(projection['files']), changed=[owner['path']],
                             source_subject_sha256=sha(read(root / 'candidate-subject.json')),
                             llbc_sha256=translated['llbc_sha256']))
    roots = load(F / 'inputs/command-scalar-roots.json')
    assert len(roots) == 4
    proofs = []
    for run, name, producer_name in [
            ('command-scalar-proof002', 'command058proof002', 'typing-extractions/command058001'),
            ('command-source-benign-proof001', 'command058benignproof001', 'typing-translations/command058benign002')]:
        work, producer = P / 'command-scalar-proofs' / name, P / producer_name
        result, declared = load(work / 'check/result.json'), load(work / 'subject.json')
        assert result['status'] == 'proved_for_declared_subject' and result['expected_roots'] == roots
        assert len(result['audit']) == 4 and result['export_policy']['declaration_count'] == 2730
        assert result['all_imported_constants_rechecked'] is False
        assert result['literal_replay_control']['rejection_exit_code'] == 1
        for row in declared['sources']:
            relative = row['module'].replace('.', '/') + '.lean'
            raw = read(work / 'project' / relative)
            assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
            assert result['source_sha256'][row['module']] == row['sha256']
            if row['module'] == 'BehaviorCore.TypesExternal':
                expected = read(F / 'model/TypingPrimitives/TypesExternal.lean')
            elif row['module'].startswith('BehaviorCore.'):
                expected = read(producer / 'generated' / (row['module'].split('.')[-1] + '.lean'))
            else:
                expected = read(F / 'model' / relative)
            assert raw == expected
        proofs.append(dict(run=run, work=name, roots=4, selected_declarations=2730,
                           result_sha256=sha(read(work / 'check/result.json')), invalid_proof_rejected=True))
    mutant = P / 'command-scalar-proofs/command058mutproof001'
    assert load(mutant / 'BehaviorCore.Funs.command.json')['exit_code'] == 0
    assert load(mutant / 'Core038.CommandScalar.command.json')['exit_code'] == 1
    assert read(mutant / 'project/Core038/CommandScalar.lean') == read(F / 'model/Core038/CommandScalar.lean')
    output = read(mutant / 'Core038.CommandScalar.stdout.txt').decode()
    assert all(text in output for text in ['unsolved goals', 'case Exact', 'case Entity', '⊢ False'])
    source = read(mutant / 'project/Core038/CommandScalar.lean').decode().splitlines()
    start = next(i + 1 for i, line in enumerate(source) if line.startswith('theorem native_classification '))
    end = next(i + 1 for i, line in enumerate(source) if line.startswith('theorem option_shape '))
    assert all(start <= int(n) < end for n in re.findall(r'\.lean:(\d+):\d+: error', output))
    audits = load(P / 'command-scalar-audits001/result.json')
    assert audits['complete'] and len(audits['controls']) == 2
    for row in audits['controls']:
        work = P / 'command-scalar-proofs' / row['work']
        assert row['exit_code'] == 1
        assert load(work / 'Core038.CommandScalar.command.json')['exit_code'] == 0
        assert load(work / 'Audit.command.json')['exit_code'] == 1
        assert row['required_rejection'] in read(work / 'Audit.stdout.txt').decode()
        assert load(work / 'roots.json') == roots
    native_work = P / 'command-native-control001'
    native = load(native_work / 'result.json')
    assert native['baseline_rejects'] and native['actual_rust_mutant_incorrectly_accepts'] and native['production_applications_unchanged']
    assert executable_digest(native_work / 'probe.exe') == native['private_binary_sha256']
    assert load(native_work / 'baseline.command.json')['exit_code'] == 2
    assert load(native_work / 'mutant.command.json')['exit_code'] == 0
    before, after = load(native_work / 'baseline.stdout.txt'), load(native_work / 'mutant.stdout.txt')
    assert before['ok'] is False and before['errors'][0]['code'] == 'TYPE_MISMATCH'
    assert after['ok'] is True and after['errors'] == [] and 'command:C' in after['items']
    quality = load(F / 'evidence/current-native-quality-017.json')
    for app in quality['compiled_applications']:
        assert executable_digest(Path(app['path'])) == app['sha256']
    failed, after_failed = load(F / 'evidence/command-scalar-proof001/receipt.json'), load(F / 'evidence/command-scalar-proof001-source-after.json')
    assert failed['exit_code'] == 0 and failed['stop_reason'] == 'CacheGrowthLimit'
    assert failed['tree_empty'] and failed['group_empty'] and after_failed['source_unchanged']
    return dict(format='core038.actual-command-scalar-result.v1', proofs=proofs, variants=variants,
        closed_runs=closed, audits=audits['controls'], actual_rust_mutant_rejected_at='native_classification: Exact and Entity',
        native_counterexample=dict(run='command-native-control001', original_rejects=True, mutant_incorrectly_accepts=True,
            private_binary_sha256=native['private_binary_sha256'], production_applications_unchanged=True,
            library_cache_is_private_mutant_not_production_attestation=native['libraries']),
        retained_failures=dict(smoke001='Aeneas reserves the binder token name; renamed only local relation binders.',
            proof001=dict(exit_code=0, stop_reason='CacheGrowthLimit', acceptance=False, leftovers_killed=failed['leftovers_killed']),
            mutant_bridge001='Expected generated file set omitted the explicit Arc external-type template; all files retained and complete bridge rerun.',
            result001='Validation wrongly counted the default opaque external declaration catalogue as executable local bodies; corrected validation requires one actual local body, unchanged opaque catalogue and its sole direct recursive self-call.'),
        extraction_call_boundary=dict(actual_local_bodies=1, direct_calls=1, all_calls_recursive_self=True,
                                      opaque_external_catalogue_declarations=len(declarations) - 1),
        model_sha256=sha(read(F / 'model/Core038/CommandScalar.lean')), source_owner=owner,
        scope='Four universal equations relate the complete production-generated command payload classifier to independent logical types through a full metadata relation. Actual changed Rust body fails the unchanged theorem and incorrectly accepts the finite public admission case; benign actual Rust source passes. Arc/value abstractions and native memory/compiler/library/cfg correspondence remain explicit unestablished boundaries. Complete command/behavior construction, evaluation safety, whole P1-P8/Safety, original observations, performance/lifecycle and independent release remain required.',
        native_runtime_source_changed=False, whole_product_complete=False)


if __name__ == '__main__':
    mode = sys.argv[1]
    assert mode in ['write', 'check']
    result = derive()
    path = guarded(F / 'evidence/command-scalar-001.json')
    if mode == 'write':
        assert not path.exists()
        path.write_text(json.dumps(result, indent=2) + '\n')
    else:
        assert load(path) == result
    print(json.dumps(dict(roots=4, fresh_actual_rust_subjects=2, actual_rust_mutant_rejected=True,
                          native_counterexample=True, audit_controls=2, whole_product_complete=False)))
