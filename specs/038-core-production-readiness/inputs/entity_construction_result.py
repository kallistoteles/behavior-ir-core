"""Derive scoped entity construction evidence from complete current subjects."""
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
from entity_construction_controls import CASES

STRICT = {
    'entity-construction-smoke001': 1, 'entity-construction-smoke002': 1,
    'entity-construction-proof001': 1, 'entity-construction-audit001': 1,
    'entity-type-diagnostic001': 1, 'entity-construction-proof003': 0,
    'entity-construction-native001': 1, 'entity-construction-native002': 0,
    'entity-construction-benign001': 0, 'entity-construction-controls002g1': 0,
    'entity-construction-controls002g2': 0, 'entity-construction-controls002g3': 0,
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
    closed = [closure(run, code) for run, code in STRICT.items()]
    roots = load(F / 'inputs/entity-construction-roots.json')
    assert len(roots) == 18
    proofs = []
    for run, name, benign in [('entity-construction-proof003', 'entity056proof003', False),
                               ('entity-construction-benign001', 'entity056benign001', True)]:
        work = guarded(P / 'entity-construction-checks' / name)
        result = load(work / 'check/result.json')
        assert result['status'] == 'proved_for_declared_subject' and result['expected_roots'] == roots
        assert len(result['audit']) == 18 and result['export_policy']['declaration_count'] == 2922
        assert result['all_imported_constants_rechecked'] is False
        assert result['literal_replay_control']['rejection_exit_code'] == 1
        for module, digest in result['source_sha256'].items():
            path = module.replace('.', '/') + '.lean'
            raw, expected = read(work / 'project' / path), read(F / 'model' / path)
            if benign and module == 'Core038.EntityConstruction':
                expected += b'\n-- Benign constructor source change; recheck every original expected root.\n'
            assert raw == expected and sha(raw) == digest
        proofs.append(dict(run=run, work=name, roots=18, selected_declarations=2922,
                           result_sha256=sha(read(work / 'check/result.json')), invalid_proof_rejected=True))
    controls = []
    for group, stage in [(1, 'entity056controls002a'), (2, 'entity056controls002b'), (3, 'entity056controls002c')]:
        result = load(P / stage / 'result.json')
        assert result['complete'] and result['group'] == group
        selected = CASES[(group - 1) * 4:group * 4]
        assert len(result['controls']) == len(selected)
        for row, (case, base, expected) in zip(result['controls'], selected, strict=True):
            assert row['case'] == case and row['work'] == base[:-3] + '002'
            assert row['exit_code'] == 1 and row['required_rejection'] == expected
            work = P / 'entity-construction-checks' / row['work']
            subject = load(work / 'subject.json')
            assert subject['case'] == case and subject['controller_sha256'] == sha(read(work / 'controller.py'))
            for source in subject['sources']:
                path = source['module'].replace('.', '/') + '.lean'
                raw = read(work / 'project' / path)
                assert (len(raw), sha(raw)) == (source['bytes'], source['sha256'])
                if source['module'] != 'Core038.EntityConstruction':
                    assert raw == read(F / 'model' / path)
                else:
                    assert raw != read(F / 'model' / path)
            if case in ['weak-root', 'axiom-root']:
                assert load(work / 'Core038.EntityConstruction.command.json')['exit_code'] == 0
                assert load(work / 'Audit.command.json')['exit_code'] == 1
                assert expected in read(work / 'Audit.stdout.txt').decode()
                assert load(work / 'roots.json') == roots
            else:
                assert load(work / 'Core038.EntityConstruction.command.json')['exit_code'] == 1
                assert row['rejection'] == 'failed semantic theorem at its declared source range'
            controls.append(dict(case=case, work=row['work'], rejection=row['rejection'], required=expected,
                                 completed_group_run='entity-construction-controls002g' + str(group)))
    assert len({row['case'] for row in controls}) == 10
    native = load(P / 'entity-construction-native/entity056native002/result.json')
    assert native['cases'] == 78 and native['accepted'] == 46 and len(native['rows']) == 78
    assert native['complete_admission_bytes_match'] and native['accepted_item_and_module_hashes_independently_derived']
    for number, row in enumerate(native['rows']):
        work = P / 'entity-construction-native/entity056native002' / f'{number:04d}'
        assert read(work / 'stdout.txt') == read(work / 'expected.json')
        assert sha(read(work / 'stdout.txt')) == row['stdout_sha256'] == row['expected_sha256']
    limits = []
    for run in ['entity-construction-proof002', 'entity-construction-controls001']:
        receipt, after = load(F / 'evidence' / run / 'receipt.json'), load(F / 'evidence' / (run + '-source-after.json'))
        assert receipt['exit_code'] == -9 and receipt['stop_reason'] == 'CacheGrowthLimit'
        assert receipt['tree_empty'] and receipt['group_empty'] and after['source_unchanged']
        limits.append(dict(run=run, exit_code=-9, stop_reason='CacheGrowthLimit', proof_or_control_acceptance=False,
                           leftovers_killed=receipt['leftovers_killed']))
    partial = load(P / 'entity-construction-controls001/result.json')
    assert partial['complete'] is False and len(partial['controls']) == 9
    return dict(format='core038.entity-construction-result.v1', proofs=proofs, controls=controls, closed_runs=closed,
                native=dict(run='entity-construction-native002', cases=78, accepted=46, rejected=32,
                            complete_admission_bytes=True, accepted_item_and_module_hashes_independently_derived=True,
                            result_sha256=sha(read(P / 'entity-construction-native/entity056native002/result.json'))),
                retained_limit_failures=limits,
                retained_setup_failures=dict(smoke001='Record syntax and dependent proof elaboration errors.',
                    smoke002='Four deprecated tactic-lemma names rejected as errors; semantic module was not accepted.',
                    proof001_audit001='Independent expected type EC18 retained an unresolved projection metavariable; fixed with explicit typed projections, without changing the claim.',
                    diagnostic001='Reused closed compiled inputs only to print rejected types; no proof acceptance.',
                    native001='All first-case hashes matched but expected output wrongly added a newline; complete output comparison failed.',
                    cache_share_prepare='Negative axiom audit anchor was incorrectly required to exit0; failed before cache mutation.'),
                model_sha256=sha(read(F / 'model/Core038/EntityConstruction.lean')),
                scope='Eighteen universal independent entity-field construction laws against a supplied declaration registry; exact source/error/reference/implicit-identity behaviour and successful-entity duplicate handling. Finite native comparisons include full accepted/rejected AdmissionResult bytes and independent item/module hash derivation under IR0.7/0.8. Complete registry/digest/command/behaviour construction, evaluation safety, actual-source P1-P8/Safety, original observations, full performance/lifecycle and independent release remain open. No task checkbox closed.',
                native_source_changed=False, whole_product_complete=False)


if __name__ == '__main__':
    mode = sys.argv[1]
    assert mode in ['write', 'check']
    result = derive()
    path = guarded(F / 'evidence/entity-construction-001.json')
    if mode == 'write':
        assert not path.exists()
        path.write_text(json.dumps(result, indent=2) + '\n')
    else:
        assert load(path) == result
    print(json.dumps(dict(roots=18, fresh_subjects=2, controls=10, native_cases=78,
                          independently_derived_accepted_hashes=True, whole_product_complete=False)))
