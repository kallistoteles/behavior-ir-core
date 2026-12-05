"""Finite native/source checks of a private closure-shape candidate; not P1."""
import hashlib
import json
import os
from pathlib import Path
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
CANDIDATE = P / 'source-candidates/admission086json001'
WORK = P / 'json086-native001'
OUT = P / 'tmp/json086-native001'
REFERENCE = P / 'tmp/admission082-validation003'
NAMES = ['native_admission_json086.py', 'admission_probe082_main.rs', 'admission_probe082.rs', 'admission_batch082.py', 'native_command082.py', 'native-closures083-profile.json', 'admission_native081.py', 'admission_json_unit086.py', 'admission_json_checks086.rs', 'json086-unit-green-binding001.json', 'json086-unit-mutant-binding001.json']
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded, GateRunner37, allocation_check
from run import select_profile, select_allocation
from guarded_storage079 import observe, admit
from source_manifest import verify
from phase_profile_logic import require_closed
from admission_native081 import checked_file, checked_tool, checked_subject, checked_corpus, dependency_artifacts
from admission_batch082 import run_guarded, run_cases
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
        allocation = select_allocation(F, 'phase60')
        allocation_check(allocation)
        profile, digest = select_profile(F, 'data-reserve3824')
        gate = GateRunner37(profile_path=profile, expected_sha=digest, allocation_path=allocation)
        gate.control_paths = (F,)
        usage, free = observe(gate)
        growth = dict(cache_growth=96 * 1024**2, temporary_growth=48 * 1024**2,
                      evidence_growth=384 * 1024, data_growth=384 * 1024)
        admit(gate.limits, usage, free, **growth)
        guarded(WORK / 'preflight.json').write_text(json.dumps(dict(usage=usage, free=free, projection=growth)) + '\n')
        require_closed(json.loads(read(E / 'admission082-validation002/receipt.json')),
                       json.loads(read(E / 'admission082-validation002-source-after.json')), {0})
        quality = json.loads(read(E / 'current-native-quality-022.json'))
        verify(R, E, quality['files_manifest'])
        previous = json.loads(read(P / 'admission082-validation003/plan.json'))
        assert previous['native_baseline'] == quality['files_manifest']
        corpus_raw = read(P / 'admission082-validation003/corpus.json')
        checked_corpus(corpus_raw, previous['corpus'])
        guarded(WORK / 'corpus.json').write_bytes(corpus_raw)
        subject_raw = read(CANDIDATE / 'candidate-subject.json')
        guarded(WORK / 'candidate-subject.json').write_bytes(subject_raw)
        artifact_rows = [json.loads(line) for line in read(P / 'admission-native081003/cargo-artifacts.stdout.txt').splitlines()]
        names = {'serde', 'serde_json', 'rust_decimal', 'sha2', 'thiserror',
                 'num_bigint', 'num_rational', 'num_integer', 'num_traits'}
        dependencies = dependency_artifacts(artifact_rows, names)
        refs = {row['path']: row for row in json.loads(read(P / 'admission-native081003/dependencies.json'))}
        for path in dependencies.values():
            assert checked_file(Path(path)) == refs[path]
        # Reuse the production test's independent syntax reader and deterministic
        # fixture/grouping cases. Its proptest generator is not included/claimed.
        pretty_raw = read(CANDIDATE / 'crates/behavior-core/tests/pretty_roundtrip.rs')
        text = pretty_raw.decode()
        assert text.count('\nfn num()') == 1 and text.count('use proptest::prelude::*;\n') == 1
        pretty = text[:text.index('\nfn num()')].replace('use proptest::prelude::*;\n', '').encode()
        guarded(WORK / 'pretty_roundtrip.rs').write_bytes(pretty)
        common = read(CANDIDATE / 'crates/behavior-core/tests/common.rs')
        guarded(WORK / 'common.rs').write_bytes(common)
        controls = {}
        for label in ['baseline', 'mutant']:
            command = json.loads(read(REFERENCE / (label + '.command.json')))
            assert command['exit_code'] == 0 and not command['timeout'] and command['error'] is None
            controls[label] = command['streams']
        migration_test = read(CANDIDATE / 'crates/behavior-core/tests/migration_admission.rs')
        assert migration_test.count(b'#[test]') == 9
        guarded(WORK / 'migration_admission.rs').write_bytes(migration_test)
        plan = dict(format='core038.native-admission-json086-plan.v1', native_baseline=quality['files_manifest'],
            migration_test_sha256=sha(migration_test),
            candidate_subject_sha256=sha(subject_raw), corpus=previous['corpus'], corpus_sha256=sha(corpus_raw),
            dependencies=dependencies, dependency_refs=[refs[path] for path in dependencies.values()],
            source_hashes={name: sha(read(WORK / name)) for name in NAMES},
            protected_libraries=previous['protected_libraries'], retained_controls=controls,
            pretty_test_origin_sha256=sha(pretty_raw), pretty_test_sha256=sha(pretty),
            common_sha256=sha(common), pretty_test_scope='Two existing deterministic tests only; proptest generator omitted and not claimed.',
            whole_product_complete=False)
        guarded(WORK / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')
        guarded(F / 'inputs/native-admission-json086-binding001.json').write_text(json.dumps(dict(plan_sha256=sha(read(WORK / 'plan.json')))) + '\n')
        sync_retained([WORK / 'plan.json', WORK / 'corpus.json', WORK / 'candidate-subject.json',
            WORK / 'pretty_roundtrip.rs', WORK / 'common.rs', WORK / 'migration_admission.rs', *[WORK / name for name in NAMES]], [WORK, OUT])
        print('Private admission_json086 Native preparation complete.')
        return
    if mode != 'run':
        raise ValueError('NativeClosureMode')
    binding = json.loads(read(F / 'inputs/native-admission-json086-binding001.json'))
    assert sha(read(WORK / 'plan.json')) == binding['plan_sha256']
    plan = json.loads(read(WORK / 'plan.json'))
    tools = json.loads(read(F / 'inputs/tools.json'))['native']
    for key in ['rustc', 'cc']:
        checked_tool(tools[key])
    env = dict(os.environ, CARGO_PKG_VERSION='0.16.0',
        CARGO_MANIFEST_DIR=str(CANDIDATE / 'crates/behavior-core'))
    diagnostic_profile = json.loads(read(WORK / 'native-closures083-profile.json'))
    assert diagnostic_profile['extra_flags'] == ['-Cembed-bitcode=no', '-Clto=off']
    flags = ['--edition=2024', '-Copt-level=1', '-Cdebuginfo=0', '-Cdebug-assertions=true',
        '-Coverflow-checks=true', '-Ccodegen-units=17', '-Ctarget-cpu=x86-64',
        '-Clinker=' + tools['cc']['path'], '-Ldependency=' + str(P / 'target/debug/deps'),
        *diagnostic_profile['extra_flags']]

    def sources():
        assert sha(read(WORK / 'plan.json')) == binding['plan_sha256']
        for name, digest in plan['source_hashes'].items():
            assert sha(read(WORK / name)) == sha(read(F / 'inputs' / name)) == digest
        subject = checked_subject(read(WORK / 'candidate-subject.json'),
            read(CANDIDATE / 'candidate-subject.json'), plan['candidate_subject_sha256'])
        for row in subject['files']:
            assert sha(read(CANDIDATE / row['path'])) == row['candidate_sha256']
        assert sha(read(WORK / 'corpus.json')) == plan['corpus_sha256']
        checked_corpus(read(WORK / 'corpus.json'), plan['corpus'])
        assert sha(read(WORK / 'migration_admission.rs')) == plan['migration_test_sha256']
        for row in [*plan['dependency_refs'], *plan['protected_libraries']]:
            assert checked_file(Path(row['path'])) == row
        for streams in plan['retained_controls'].values():
            for row in streams.values():
                assert checked_file(Path(row['path']), 32 * 1024**2) == row
        assert sha(read(WORK / 'pretty_roundtrip.rs')) == plan['pretty_test_sha256']
        assert sha(read(WORK / 'common.rs')) == plan['common_sha256']
        verify(R, E, plan['native_baseline'])

    def validate_all():
        capture(WORK, 'focused-json-checks', [sys.executable, '-B', str(F / 'inputs/admission_json_unit086.py'), 'run', 'green'], env, expected={0}, timeout=900, file_limit_bytes=48 * 1024**2)
        capture(WORK, 'compiled-json-mutation', [sys.executable, '-B', str(F / 'inputs/admission_json_unit086.py'), 'run', 'mutant'], env, expected={0}, timeout=900, file_limit_bytes=48 * 1024**2)
        library = guarded(WORK / 'libbehavior_core_admission_json086.rlib')
        argv = [tools['rustc']['path'], '--crate-name=behavior_core', '--crate-type=rlib',
                str(CANDIDATE / 'crates/behavior-core/src/lib.rs'), *flags,
                '-Cmetadata=json_source086', '-o', str(library)]
        for name,path in sorted(plan['dependencies'].items()):
            argv += ['--extern', name + '=' + path]
        capture(WORK, 'core-library', argv, env, expected={0}, timeout=900, file_limit_bytes=64 * 1024**2)
        pretty = guarded(WORK / 'pretty-tests.exe')
        shared = ['--extern', 'behavior_core=' + str(library), '--extern',
                  'serde_json=' + plan['dependencies']['serde_json'], '--extern',
                  'sha2=' + plan['dependencies']['sha2']]
        capture(WORK, 'pretty-build', [tools['rustc']['path'], '--test', str(WORK / 'pretty_roundtrip.rs'),
            *flags, *shared, '-o', str(pretty)], env, expected={0}, timeout=180)
        tests = capture(WORK, 'pretty-tests', [str(pretty)], env, expected={0}, timeout=180)
        assert b'2 passed; 0 failed' in tests[1]
        migration = guarded(WORK / 'migration-tests.exe')
        capture(WORK, 'migration-build', [tools['rustc']['path'], '--test', str(WORK / 'migration_admission.rs'),
            *flags, *shared, '-o', str(migration)], env, expected={0}, timeout=180)
        migrations = capture(WORK, 'migration-tests', [str(migration)], env, expected={0}, timeout=180)
        assert b'9 passed; 0 failed' in migrations[1]
        binary = guarded(WORK / 'probe.exe')
        capture(WORK, 'probe-build', [tools['rustc']['path'], str(WORK / 'admission_probe082_main.rs'),
            *flags, *shared, '-o', str(binary)], env, expected={0}, timeout=180)
        def execute(label):
            if label == 'candidate':
                return capture(OUT, label, [str(binary), str(WORK / 'corpus.json')],
                               env, expected={0}, timeout=180)
            streams = plan['retained_controls'][label]
            return 0, read(Path(streams['stdout']['path'])), read(Path(streams['stderr']['path']))
        result = run_cases(execute, sources, [row['path'] for row in plan['corpus']],
                           'tests/fixtures/wire/invalid/unknown_param.json')
        result.update(format='core038.native-admission-json086-result.v1',
            new_candidate_compiled=True, focused_admission_json_checks=5, compiled_serialization_mutant_rejected=True, existing_migration_admission_tests=9,
            complete_original_stream_equal=True,
            deterministic_pretty_tests=2, proptest_cases_claimed=0,
            retained082_error_control_reused=True, plan_sha256=binding['plan_sha256'],
            library=checked_file(library), probe=checked_file(binary),
            source_correspondence='unestablished', whole_product_complete=False)
        guarded(WORK / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
        sync_retained([WORK / 'result.json'], [WORK, OUT])
        print(json.dumps(result))
    run_guarded(sources, validate_all)


if __name__ == '__main__':
    main()
