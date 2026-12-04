"""Run the tested finite admission boundary against frozen actual native libraries."""
import hashlib
import json
import os
from pathlib import Path
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
OLD = P / 'admission-native081003'
WORK = P / 'admission082-validation003'
OUT = P / 'tmp/admission082-validation003'
NAMES = ['admission_probe082.rs', 'admission_probe082_tests.rs', 'admission_probe082_main.rs',
         'admission-probe082-cases.json', 'admission_batch082.py', 'test_admission_batch082.py',
         'native_command082.py', 'test_native_command082.py', 'native_validate082.py']
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded, GateRunner37, allocation_check
from run import select_profile, select_allocation
from guarded_storage079 import observe, admit
from phase_profile_logic import require_closed
from source_manifest import verify
from admission_native081 import checked_file, checked_tool, checked_subject, checked_corpus, dependency_artifacts, compare
from admission_batch082 import run_cases, run_guarded
from native_command082 import capture
from retention_io068 import sync_retained


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    mode = sys.argv[1]
    if mode == 'prepare':
        assert not guarded(P / 'active-tree.json').exists()
        WORK.mkdir(mode=0o700, exist_ok=False)
        OUT.mkdir(mode=0o700, exist_ok=False)
        for name in NAMES:
            guarded(WORK / name).write_bytes(read(F / 'inputs' / name))
        allocation = select_allocation(F, 'phase58')
        allocation_check(allocation)
        p, h = select_profile(F, 'data-reserve3824')
        gate = GateRunner37(profile_path=p, expected_sha=h, allocation_path=allocation)
        gate.control_paths = (F,)
        usage, free = observe(gate)
        projection = dict(cache_growth=48 * 1024**2, temporary_growth=64 * 1024**2,
                          evidence_growth=384 * 1024, data_growth=384 * 1024)
        admit(gate.limits, usage, free, **projection)
        guarded(WORK / 'preflight.json').write_text(json.dumps(dict(usage=usage, free=free, projection=projection)) + '\n')
        quality = json.loads(read(E / 'current-native-quality-022.json'))
        verify(R, E, quality['files_manifest'])
        for run, code in [('admission082-probe-red001', 1), ('admission082-cli-red002', 1),
                          ('admission081-native003', 0)]:
            require_closed(json.loads(read(E / run / 'receipt.json')),
                json.loads(read(E / (run + '-source-after.json'))), {code})
        old_plan_raw = read(OLD / 'plan.json')
        old_plan = json.loads(old_plan_raw)
        old_binding = json.loads(read(F / 'inputs/admission-native081-binding003.json'))
        assert sha(old_plan_raw) == old_binding['plan_sha256']
        corpus_raw = read(OLD / 'corpus.json')
        assert sha(corpus_raw) == old_binding['corpus_sha256']
        checked_corpus(corpus_raw, old_plan['corpus'])
        assert old_plan['native_baseline'] == quality['files_manifest']
        dependencies = dependency_artifacts([json.loads(line) for line in
            read(OLD / 'cargo-artifacts.stdout.txt').splitlines()], {'behavior_core', 'serde_json'})
        old_refs = {row['path']: row for row in json.loads(read(OLD / 'dependencies.json'))}
        for path in dependencies.values():
            assert checked_file(Path(path)) == old_refs[path]
        old_result = json.loads(read(OLD / 'result.json'))
        libraries = dict(baseline=old_refs[dependencies['behavior_core']])
        for label in ['candidate', 'mutant']:
            path = str(OLD / ('libbehavior_core_' + label + '081.rlib'))
            libraries[label] = next(row for row in old_result['binaries'] if row['path'] == path)
            assert checked_file(Path(path)) == libraries[label]
        guarded(WORK / 'corpus.json').write_bytes(corpus_raw)
        subject_raw = read(OLD / 'candidate-subject.json')
        guarded(WORK / 'candidate-subject.json').write_bytes(subject_raw)
        plan = dict(format='core038.native-validation082-plan.v1', native_baseline=quality['files_manifest'],
            corpus_sha256=sha(corpus_raw), corpus=old_plan['corpus'],
            candidate_subject_sha256=sha(subject_raw), candidate_root=str(P / 'source-candidates/admission080combined001'),
            libraries=libraries, serde_json=old_refs[dependencies['serde_json']],
            sources={name: sha(read(WORK / name)) for name in NAMES},
            protected_libraries=old_plan['protected_libraries'], whole_product_complete=False)
        guarded(WORK / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')
        binding = dict(plan_sha256=sha(read(WORK / 'plan.json')))
        guarded(F / 'inputs/native-validation082-binding003.json').write_text(json.dumps(binding) + '\n')
        sync_retained([WORK / 'plan.json', WORK / 'corpus.json', WORK / 'candidate-subject.json',
            WORK / 'preflight.json', *[WORK / name for name in NAMES]], [WORK, OUT])
        print('Native082 preparation complete; no proof/product authority.')
        return
    if mode != 'run':
        raise ValueError('NativeValidationMode')
    binding = json.loads(read(F / 'inputs/native-validation082-binding003.json'))
    assert sha(read(WORK / 'plan.json')) == binding['plan_sha256']
    plan = json.loads(read(WORK / 'plan.json'))
    tools = json.loads(read(F / 'inputs/tools.json'))['native']
    for key in ['rustc', 'cc']:
        checked_tool(tools[key])
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1',
        PYTHONPATH=str(R / 'experiments/kernel037') + ':' + str(F / 'inputs'))
    flags = ['--edition=2024', '-Copt-level=1', '-Cdebuginfo=0', '-Cdebug-assertions=true',
        '-Coverflow-checks=true', '-Ccodegen-units=17', '-Ctarget-cpu=x86-64',
        '-Clinker=' + tools['cc']['path'], '-Ldependency=' + str(P / 'target/debug/deps')]

    def sources():
        assert sha(read(WORK / 'plan.json')) == binding['plan_sha256']
        for name, digest in plan['sources'].items():
            assert sha(read(WORK / name)) == sha(read(F / 'inputs' / name)) == digest
        raw = read(WORK / 'corpus.json')
        assert sha(raw) == plan['corpus_sha256']
        checked_corpus(raw, plan['corpus'])
        subject = checked_subject(read(WORK / 'candidate-subject.json'),
            read(Path(plan['candidate_root']) / 'candidate-subject.json'), plan['candidate_subject_sha256'])
        for row in subject['files']:
            assert sha(read(Path(plan['candidate_root']) / row['path'])) == row['candidate_sha256']
        for row in [*plan['libraries'].values(), plan['serde_json'], *plan['protected_libraries']]:
            assert checked_file(Path(row['path'])) == row
        verify(R, E, plan['native_baseline'])

    def validate_all():
        for test in ['test_admission_batch082.py', 'test_native_command082.py']:
            capture(WORK, test.split('.')[0], [sys.executable, '-B', str(WORK / test)],
                    env, expected={0}, timeout=60)
    
        def compile_probe(label, root, library, *, test=False):
            binary = guarded(WORK / (label + '.exe'))
            source = root / ('admission_probe082_tests.rs' if test else 'admission_probe082_main.rs')
            argv = [tools['rustc']['path'], *(['--test'] if test else []), str(source), *flags,
                '--extern', 'behavior_core=' + library,
                '--extern', 'serde_json=' + plan['serde_json']['path'], '-o', str(binary)]
            capture(WORK, label + '-build', argv, env, expected={0}, timeout=180)
            return binary
    
        unit = compile_probe('positive-tests', WORK, plan['libraries']['baseline']['path'], test=True)
        result = capture(WORK, 'positive-tests', [str(unit)], env, expected={0}, timeout=120)
        assert b'5 passed; 0 failed' in result[1]
        altered = guarded(WORK / 'body-omission')
        altered.mkdir()
        for name in ['admission_probe082_tests.rs', 'admission-probe082-cases.json', 'admission_probe082.rs']:
            raw = read(WORK / name)
            if name == 'admission_probe082.rs':
                assert raw.count(b'format!("{module:#?}")') == 1
                raw = raw.replace(b'format!("{module:#?}")', b'"omitted typed body"', 1)
            guarded(altered / name).write_bytes(raw)
        mutant_unit = compile_probe('body-omission-tests', altered, plan['libraries']['baseline']['path'], test=True)
        rejected = capture(WORK, 'body-omission-tests', [str(mutant_unit)], env, expected={101}, timeout=120)
        assert b'2 failed' in rejected[1] and b'test result: FAILED' in rejected[1]
        binaries = {}
        def execute(label):
            binary = compile_probe(label, WORK, plan['libraries'][label]['path'])
            binaries[label] = checked_file(binary)
            return capture(OUT, label, [str(binary), str(WORK / 'corpus.json')], env, expected={0}, timeout=180)
        summary = run_cases(execute, sources, [row['path'] for row in plan['corpus']],
                            'tests/fixtures/wire/invalid/unknown_param.json')
        # Preserve the complete original probe contract independently of the new
        # probe unit expectations, not merely equality between new binaries.
        compare((0, read(OLD / 'baseline-probe.stdout.txt'), b''),
                (0, read(OUT / 'baseline.stdout.txt'), read(OUT / 'baseline.stderr.txt')))
        sources()
        result = dict(format='core038.native-validation082-result.v1', **summary,
            rust_unit_tests=5, python_batch_tests=7, python_capture_tests=6,
            typed_body_source_mutation_rejected=True, original081_complete_stream_equal=True,
            frozen_actual_core_error_mutation_rejected=True, binaries=binaries,
            complete_outputs=str(OUT), complete_source_and_commands=str(WORK),
            plan_sha256=binding['plan_sha256'], native_source_correspondence='unestablished',
            whole_product_complete=False)
        guarded(WORK / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
        sync_retained([WORK / 'result.json'], [WORK, OUT])
        print(json.dumps(result))
    run_guarded(sources, validate_all)


if __name__ == '__main__':
    main()
