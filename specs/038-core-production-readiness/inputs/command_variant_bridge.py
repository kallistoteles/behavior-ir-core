"""Seal actual-source controls; no hand-edited generated classifier is accepted."""
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from source_manifest import verify
from phase_profile_logic import require_closed
from endpoint_baseline import executable_digest


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(read(guarded(path)))


def verify_variant(name, case):
    assert name.isalnum() and case in ['mutant', 'benign']
    root = guarded(P / 'command-source-variants' / name)
    subject = load(root / 'candidate-subject.json')
    quality = load(F / 'evidence/current-native-quality-017.json')
    reference = quality['files_manifest']
    verify(R, F / 'evidence', reference)
    manifest = load(F / 'evidence' / reference['path'])
    assert subject['case'] == case and subject['original_manifest'] == reference
    assert len(subject['files']) == len(manifest)
    owner = 'crates/behavior-core/src/commands.rs'
    for row, original in zip(subject['files'], manifest, strict=True):
        assert row['path'] == original['path']
        before, actual = read(R / row['path']), read(root / row['path'])
        assert sha(before) == row['original_sha256'] == original['sha256']
        expected = before
        if row['path'] == owner:
            if case == 'mutant':
                old, new = b'Type::Entity(_) | Type::Exact(_) => false,', b'Type::Entity(_) | Type::Exact(_) => true,'
                assert before.count(old) == 1
                expected = before.replace(old, new, 1)
            else:
                expected += b'\n// Benign actual-source control; function bodies and metadata unchanged.\n'
        assert actual == expected and row['changed'] == (actual != before)
        assert (len(actual), sha(actual)) == (row['bytes'], row['candidate_sha256'])
    assert [row['path'] for row in subject['files'] if row['changed']] == [owner]
    return root, subject


def main():
    name, case, source_name, extraction_name, extraction_run = sys.argv[1:6]
    assert name.isalnum() and extraction_name.isalnum()
    root, projection = verify_variant(source_name, case)
    extraction = guarded(P / 'typing-extractions' / extraction_name)
    require_closed(load(F / 'evidence' / extraction_run / 'receipt.json'),
                   load(F / 'evidence' / (extraction_run + '-source-after.json')), {0})
    extracted = load(extraction / 'subject.json')
    result = load(extraction / 'result.json')
    assert result['charon_succeeded'] and result['aeneas_succeeded'] and result['projection_source_unchanged']
    assert extracted['source_root'] == str(root) and extracted['projection'] == projection
    assert extracted['source_mode'] == 'isolated_candidate_not_production'
    config = load(F / 'inputs/command-scalar-control-extraction-001.json')
    assert extracted['config'] == config
    baseline = load(F / 'inputs/command-scalar-extraction-001.json')
    for key in ['charon_options', 'analysis_rustflags', 'roots', 'package', 'owner']:
        assert config[key] == baseline[key]
    assert config['aeneas_options'] == baseline['aeneas_options']
    assert config['roots'] == ['crate::commands::supported_scalar']
    llbc = read(extraction / 'behavior_core.llbc')
    ir = json.loads(llbc)
    assert not ir['has_errors']
    declarations = [v for v in ir['translated']['fun_decls'] if v]
    functions = [v for v in declarations if v['item_meta']['is_local']]
    assert all(v['body'] == 'Opaque' for v in declarations if not v['item_meta']['is_local'])
    assert len(functions) == 1
    function = functions[0]
    meta = function['item_meta']
    owner_raw = read(root / config['owner']['path'])
    assert meta['is_local'] and meta['name'][-1]['Ident'][0] == 'supported_scalar'
    assert meta['source_text'] in owner_raw.decode()
    assert config['owner']['sha256'] == sha(read(R / config['owner']['path']))
    assert 'Structured' in function['body']
    closure = dict(complete=True, llbc_sha256=sha(llbc), owner_sha256=sha(owner_raw),
                   methods=[dict(name='supported_scalar', complete_actual_body=True, functions=functions)],
                   source_mode='isolated_candidate_not_production')
    tools = load(F / 'inputs/tools.json')
    tool = tools['analysis']['aeneas']
    assert executable_digest(Path(tool['path'])) == tool['sha256']
    work = guarded(P / 'typing-translations' / name)
    work.mkdir(parents=True, mode=0o700, exist_ok=False)
    for filename, raw in [('behavior_core.llbc', llbc), ('owner.rs', owner_raw),
                          ('controller.py', read(Path(__file__)))]:
        guarded(work / filename).write_bytes(raw)
    generated = guarded(work / 'generated')
    generated.mkdir()
    argv = [tool['path'], *config['aeneas_options'], '-dest', str(generated), str(work / 'behavior_core.llbc')]
    env = {**os.environ, **tools['analysis_environment'], 'TMPDIR': str(P / 'tmp')}

    def restrict():
        resource.setrlimit(resource.RLIMIT_AS, (4 * 1024**3, 4 * 1024**3))

    child = subprocess.run(argv, cwd=R, env=env, capture_output=True, timeout=180, preexec_fn=restrict)
    for channel, raw in [('stdout', child.stdout), ('stderr', child.stderr)]:
        guarded(work / (channel + '.txt')).write_bytes(raw)
    guarded(work / 'command.json').write_text(json.dumps(dict(argv=argv, exit_code=child.returncode)) + '\n')
    assert child.returncode == 0
    expected_names = {'Types.lean', 'Funs.lean', 'BehaviorCore.lean', 'translation.json', 'TypesExternal_Template.lean'}
    assert {p.name for p in generated.iterdir()} == {p.name for p in (extraction / 'generated').iterdir()} == expected_names
    files = []
    for filename in ['Types.lean', 'Funs.lean', 'BehaviorCore.lean']:
        raw = read(generated / filename)
        assert raw == read(extraction / 'generated' / filename)
        files.append(dict(name=filename, bytes=len(raw), sha256=sha(raw)))
    template = read(generated / 'TypesExternal_Template.lean')
    assert template == read(extraction / 'generated/TypesExternal_Template.lean')
    fence = dict(files=files, llbc_sha256=sha(llbc), aeneas_sha256=tool['sha256'], reproduction_equal=True,
                 external_template=dict(name='TypesExternal_Template.lean', bytes=len(template), sha256=sha(template)))
    subject = dict(source_mode='isolated_candidate_not_production', source_owner=config['owner'],
                   variant=dict(name=source_name, case=case, extraction_name=extraction_name,
                                extraction_run=extraction_run, projection_sha256=sha(read(root / 'candidate-subject.json'))),
                   llbc_sha256=sha(llbc), no_added_opacity_or_exclusion=True, argv=argv,
                   native_correspondence='unestablished', whole_product_complete=False)
    for filename, value in [('subject.json', subject), ('body-closure.json', closure),
                            ('generated-fence.json', fence), ('result.json', dict(exit_code=0))]:
        guarded(work / filename).write_text(json.dumps(value, indent=2) + '\n')
    verify_variant(source_name, case)
    print(json.dumps(dict(case=case, complete_private_body=True, generated_sources_reproduced=3, whole_product_complete=False)))


if __name__ == '__main__':
    main()
