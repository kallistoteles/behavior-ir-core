"""Bounded finite native admission conformance of the existing private candidate."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tomllib

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
CANDIDATE = P / 'source-candidates/admission080combined001'
OWNER = 'crates/behavior-core/src/admit/typecheck.rs'
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded, guard_owned_path, GateRunner37, allocation_check
from run import select_profile, select_allocation
from guarded_storage079 import observe, admit
from source_manifest import verify
from phase_profile_logic import require_closed
from retention_io068 import sync_retained


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def compare(original, candidate):
    for row in [original, candidate]:
        if type(row[0]) is not int or row[0] != 0 or row[2]:
            raise ValueError('AdmissionNativeProcess')
    if original[1] != candidate[1]:
        raise ValueError('AdmissionNativeObservation')


def dependency_artifacts(rows, wanted):
    found = {}
    for row in rows:
        if row.get('reason') != 'compiler-artifact':
            continue
        name = row['target']['name']
        if name not in wanted:
            continue
        suffix = '.so' if row['target']['kind'] == ['proc-macro'] else '.rlib'
        paths = [p for p in row['filenames'] if p.endswith(suffix)]
        if len(paths) != 1 or name in found:
            raise ValueError('AdmissionNativeArtifactAmbiguous')
        found[name] = paths[0]
    if set(found) != set(wanted):
        raise ValueError('AdmissionNativeArtifactMissing')
    return found


def checked_file(path, bound=512 * 1024**2):
    path = guarded(path)
    size = path.stat().st_size
    if size > bound:
        raise ValueError('AdmissionNativeFileBound')
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(65536), b''):
            h.update(block)
    return dict(path=str(path), bytes=size, sha256=h.hexdigest())


def checked_tool(item):
    # Tool registry entries can be Nix aliases. Resolve only after the name
    # guard; ordinary source/artifact reads still reject symlink components.
    ref = checked_file(guarded(guard_owned_path(Path(item['path'])).resolve()))
    if ref['sha256'] != item['sha256']:
        raise ValueError('AdmissionNativeToolIdentity')
    return ref


def artifact_path(name, raw):
    path = Path(raw)
    root = P / 'target/debug'
    if path.parent != root / 'deps' and not (
            name == 'behavior_core' and path == root / 'libbehavior_core.rlib'):
        raise ValueError('AdmissionNativeArtifactPath')
    return guarded(path)


def checked_corpus(raw, refs):
    rows = json.loads(raw)
    if not isinstance(rows, list) or len(rows) != len(refs):
        raise ValueError('AdmissionNativeCorpusCount')
    for row, ref in zip(rows, refs, strict=True):
        if (not isinstance(row, dict) or set(row) != {'path', 'text'}
                or row['path'] != ref['path'] or not isinstance(row['text'], str)):
            raise ValueError('AdmissionNativeCorpusPath')
        text = row['text'].encode()
        if len(text) != ref['bytes'] or sha(text) != ref['sha256']:
            raise ValueError('AdmissionNativeCorpusText')
    return rows


def checked_subject(staged, original, expected):
    if staged != original or sha(staged) != expected:
        raise ValueError('AdmissionNativeSubjectIdentity')
    return json.loads(staged)


def preparation(stage):
    allocation = select_allocation(F, 'phase57')
    allocation_check(allocation)
    profile, digest = select_profile(F, 'data-reserve3824')
    gate = GateRunner37(profile_path=profile, expected_sha=digest, allocation_path=allocation)
    gate.control_paths = (F,)
    usage, free = observe(gate)
    growth = dict(cache_growth=240 * 1024**2, temporary_growth=64 * 1024**2,
                  evidence_growth=192 * 1024, data_growth=192 * 1024)
    admit(gate.limits, usage, free, **growth)
    guarded(stage / 'preflight.json').write_text(json.dumps(dict(usage=usage, free=free,
        prospective_growth=growth, phase='phase57')) + '\n')


def main():
    mode = sys.argv[1]
    stage = guarded(P / 'admission-native081003')
    if mode == 'prepare':
        if guarded(P / 'active-tree.json').exists():
            raise ValueError('LiveNativeTree')
        stage.mkdir(mode=0o700, exist_ok=False)
        for name in ['admission_native081.py', 'admission_native_probe081.rs', 'test_admission_native081.py']:
            guarded(stage / name).write_bytes(read(F / 'inputs' / name))
        preparation(stage)
        quality = json.loads(read(E / 'current-native-quality-022.json'))
        native = verify(R, E, quality['files_manifest'])
        require_closed(json.loads(read(E / 'admission081-combined001/receipt.json')),
                       json.loads(read(E / 'admission081-combined001-source-after.json')), {1})
        subject_raw = read(CANDIDATE / 'candidate-subject.json')
        subject = json.loads(subject_raw)
        assert subject['native_baseline'] == quality['files_manifest']
        by_name = {row['path']: row for row in subject['files']}
        assert set(by_name) == {row['path'] for row in native}
        corpus, refs = [], []
        for row in native:
            path = row['path']
            assert not {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json'} & set(Path(path).parts)
            original = read(R / path)
            candidate = read(CANDIDATE / path)
            assert sha(original) == row['sha256'] == by_name[path]['original_sha256']
            assert sha(candidate) == by_name[path]['candidate_sha256']
            if path != OWNER:
                assert candidate == original
            if path.endswith('.json'):
                value = json.loads(original)
                if isinstance(value, dict) and isinstance(value.get('ir_version'), str):
                    corpus.append(dict(path=path, text=original.decode()))
                    refs.append(row)
        assert len(corpus) == 202
        guarded(stage / 'candidate-subject.json').write_bytes(subject_raw)
        guarded(stage / 'corpus.json').write_text(json.dumps(corpus, ensure_ascii=False) + '\n')
        protected = [checked_file(P / ('target/debug/deps/libbehavior_core-3c84244afc5e1a4f.' + suffix))
                     for suffix in ['rlib', 'rmeta']]
        plan = dict(format='core038.native-admission081-plan.v1', native_baseline=quality['files_manifest'],
            candidate_root=str(CANDIDATE), candidate_subject_sha256=sha(subject_raw), corpus=refs,
            protected_libraries=protected, comparison='Exact stdout bytes, including complete canonical AdmissionResult and full typed Module Debug, for text and wire APIs. Both processes must succeed without stderr.',
            controls='A separately compiled actual typecheck UNKNOWN_PARAM code mutant must differ on the same corpus.',
            source_correspondence='unestablished', whole_product_complete=False)
        guarded(stage / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')
        binding = dict(plan_sha256=sha(read(stage / 'plan.json')),
                       corpus_sha256=sha(read(stage / 'corpus.json')),
                       candidate_subject_sha256=sha(subject_raw))
        guarded(F / 'inputs/admission-native081-binding003.json').write_text(json.dumps(binding) + '\n')
        sync_retained([stage / name for name in ['admission_native081.py', 'admission_native_probe081.rs',
            'test_admission_native081.py', 'preflight.json', 'candidate-subject.json', 'corpus.json', 'plan.json']], [stage])
        print(json.dumps(dict(mode=mode, corpus_cases=len(corpus), whole_product_complete=False)))
        return
    if mode != 'run':
        raise ValueError('AdmissionNativeMode')
    for name in ['admission_native081.py', 'admission_native_probe081.rs', 'test_admission_native081.py']:
        assert read(stage / name) == read(F / 'inputs' / name)
    binding = json.loads(read(F / 'inputs/admission-native081-binding003.json'))
    plan_raw = read(stage / 'plan.json')
    assert sha(plan_raw) == binding['plan_sha256']
    plan = json.loads(plan_raw)
    corpus_raw = read(stage / 'corpus.json')
    assert sha(corpus_raw) == binding['corpus_sha256']
    checked_corpus(corpus_raw, plan['corpus'])
    subject = checked_subject(read(stage / 'candidate-subject.json'),
        read(CANDIDATE / 'candidate-subject.json'), binding['candidate_subject_sha256'])
    assert binding['candidate_subject_sha256'] == plan['candidate_subject_sha256']
    for row in subject['files']:
        assert sha(read(CANDIDATE / row['path'])) == row['candidate_sha256']
    tools = json.loads(read(F / 'inputs/tools.json'))['native']
    for key in ['cargo', 'rustc', 'cc']:
        checked_tool(tools[key])
    env = dict(os.environ)
    env.update(CARGO_PKG_VERSION=tomllib.loads(read(R / 'Cargo.toml').decode())['workspace']['package']['version'])
    commands = []

    def command(label, argv, timeout=600):
        with guarded(stage / (label + '.stdout.txt')).open('xb') as out, guarded(stage / (label + '.stderr.txt')).open('xb') as err:
            child = subprocess.run(argv, cwd=R, env=env, stdout=out, stderr=err, timeout=timeout, check=False)
        row = dict(label=label, argv=argv, exit_code=child.returncode,
                   stdout=checked_file(stage / (label + '.stdout.txt'), 32 * 1024**2),
                   stderr=checked_file(stage / (label + '.stderr.txt'), 32 * 1024**2))
        commands.append(row)
        guarded(stage / (label + '.command.json')).write_text(json.dumps(row) + '\n')
        if child.returncode:
            raise ValueError('AdmissionNativeCommand:' + label)
        return child.returncode, read(stage / (label + '.stdout.txt')), read(stage / (label + '.stderr.txt'))

    command('cargo-artifacts', ['cargo', 'build', '--package', 'behavior-core', '--lib', '--locked', '--offline', '--message-format=json'], 600)
    rows = [json.loads(line) for line in read(stage / 'cargo-artifacts.stdout.txt').splitlines()]
    names = {'serde', 'serde_json', 'rust_decimal', 'sha2', 'thiserror', 'num_bigint',
             'num_rational', 'num_integer', 'num_traits', 'behavior_core'}
    dependencies = dependency_artifacts(rows, names)
    bindings = []
    for name in sorted(dependencies):
        path = dependencies[name]
        bindings.append(checked_file(artifact_path(name, path)))
    guarded(stage / 'dependencies.json').write_text(json.dumps(bindings, indent=2) + '\n')
    rustc = tools['rustc']['path']
    flags = ['--edition=2024', '-Copt-level=1', '-Cdebuginfo=0', '-Cdebug-assertions=true',
             '-Coverflow-checks=true', '-Ccodegen-units=17', '-Ctarget-cpu=x86-64',
             '-Clinker=' + tools['cc']['path'], '-Ldependency=' + str(P / 'target/debug/deps'),
             '--check-cfg=cfg(core038_analysis)']
    version = env['CARGO_PKG_VERSION']
    mutant_root = guarded(stage / 'mutant')
    mutant_root.mkdir()
    mutation_before = 'self.err("UNKNOWN_PARAM", format!("unknown parameter `{param}`"), loc);'
    mutation_after = 'self.err("UNKNOWN_PARAM_MUTANT", format!("unknown parameter `{param}`"), loc);'
    for row in subject['files']:
        relative = Path(row['path'])
        if relative.parts[:3] != ('crates', 'behavior-core', 'src'):
            continue
        data = read(CANDIDATE / relative)
        if str(relative) == OWNER:
            assert data.decode().count(mutation_before) == 1
            data = data.decode().replace(mutation_before, mutation_after, 1).encode()
        destination = guarded(mutant_root / relative)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
    observations = {}
    binary_refs = []
    for label, root in [('baseline', None), ('candidate', CANDIDATE), ('mutant', mutant_root)]:
        library = dependencies['behavior_core']
        if root is not None:
            library = str(stage / ('libbehavior_core_' + label + '081.rlib'))
            argv = [rustc, '--crate-name=behavior_core', '--crate-type=rlib',
                    str(root / 'crates/behavior-core/src/lib.rs'), *flags,
                    '-Cmetadata=admission_native081_' + label, '-o', library]
            for name in sorted(names - {'behavior_core'}):
                argv.extend(['--extern', name + '=' + dependencies[name]])
            command(label + '-library', argv, 900)
            binary_refs.append(checked_file(Path(library)))
        binary = guarded(stage / (label + '.exe'))
        command(label + '-probe-build', [rustc, '--crate-name=admission_native081_' + label,
            str(stage / 'admission_native_probe081.rs'), *flags,
            '--extern', 'behavior_core=' + library,
            '--extern', 'serde_json=' + dependencies['serde_json'], '-o', str(binary)], 180)
        binary_refs.append(checked_file(binary))
        observations[label] = command(label + '-probe', [str(binary), str(stage / 'corpus.json')], 180)
    compare(observations['baseline'], observations['candidate'])
    try:
        compare(observations['baseline'], observations['mutant'])
    except ValueError as error:
        if str(error) != 'AdmissionNativeObservation':
            raise
    else:
        raise ValueError('AdmissionNativeActualMutationEscaped')
    original_rows = [json.loads(line) for line in observations['baseline'][1].splitlines()]
    mutant_rows = [json.loads(line) for line in observations['mutant'][1].splitlines()]
    changed = [a['path'] for a, b in zip(original_rows, mutant_rows, strict=True) if a != b]
    assert len(original_rows) == len(plan['corpus']) == 202 and changed
    assert read(stage / 'corpus.json') == corpus_raw
    checked_corpus(read(stage / 'corpus.json'), plan['corpus'])
    assert sha(read(stage / 'plan.json')) == binding['plan_sha256']
    checked_subject(read(stage / 'candidate-subject.json'),
        read(CANDIDATE / 'candidate-subject.json'), binding['candidate_subject_sha256'])
    for row in subject['files']:
        assert sha(read(CANDIDATE / row['path'])) == row['candidate_sha256']
    verify(R, E, plan['native_baseline'])
    assert [checked_file(Path(row['path'])) for row in plan['protected_libraries']] == plan['protected_libraries']
    result = dict(format='core038.native-admission081-result.v1', corpus_cases=202,
        complete_stdout_equal=True, text_and_wire_apis=True,
        admitted=sum(json.loads(row['text_admission']['report'])['ok'] for row in original_rows),
        rejected=sum(not json.loads(row['text_admission']['report'])['ok'] for row in original_rows),
        actual_source_mutant_rejected=True, mutant_changed_cases=changed,
        protected_libraries_unchanged=True, candidate_unchanged=True, native_source_unchanged=True,
        native_compiler=tools['rustc'], flags=flags, commands=commands, binaries=binary_refs,
        plan_sha256=sha(read(stage / 'plan.json')), native_source_correspondence='unestablished',
        whole_product_complete=False)
    guarded(stage / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    sync_retained([stage / 'result.json'], [stage])
    print(json.dumps({key: value for key, value in result.items() if key not in ['commands', 'binaries', 'flags']}))


if __name__ == '__main__':
    main()
