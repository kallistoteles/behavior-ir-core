"""Inspect an explicitly narrowed diagnostic graph; never whole-admission proof."""
import hashlib
import json
from pathlib import Path
import resource
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from source_manifest import verify
from admission_artifact080 import register, checked, CAP


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def root_contract(name):
    if type(name) is not str or name != 'admission080expr002':
        raise ValueError('UnregisteredDiagnosticRoot')
    return dict(root='crate::admit::typecheck::check_expr', name='check_expr',
        owner='crates/behavior-core/src/admit/typecheck.rs',
        marker='pub(crate) fn check_expr(',
        scope='check_expr-and-expression-dependencies-only')


def inspect(work):
    work = Path(work)
    contract = root_contract(work.name)
    work.relative_to(P / 'typing-extractions')
    work = guarded(work)
    resource.setrlimit(resource.RLIMIT_AS, (4 * 1024**3, 4 * 1024**3))
    resource.setrlimit(resource.RLIMIT_CPU, (180, 180))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    with guarded(work / 'inspector-controller.py').open('xb') as out:
        out.write(read(Path(__file__)))
    dependency = read(F / 'inputs/admission_artifact080.py')
    with guarded(work / 'artifact-dependency-before.py').open('xb') as out:
        out.write(dependency)
    producer = json.loads(read(work / 'subject.json'))
    assert producer['source_mode'] == 'production' and Path(producer['source_root']) == R
    config = producer['config']
    assert config['diagnostic_scope'] == contract['scope']
    assert sha(dependency) == config['artifact_dependency_sha256']
    expected_roots = [contract['root']]
    assert config['roots'] == expected_roots
    reference = json.loads(read(work / 'artifact.json'))
    path = checked(reference, work / 'behavior_core.llbc')
    with path.open('rb') as stream:
        raw = stream.read(CAP + 1)
    assert (len(raw), sha(raw)) == (reference['bytes'], reference['sha256'])
    ir = json.loads(raw)
    del raw
    assert ir['has_errors'] is False
    translated = ir['translated']
    options = translated['options']
    assert str(options['preset']).lower() == 'aeneas' and str(options['mir']).lower() == 'promoted'
    assert options['deallocate_all_locals'] is True and options['no_code_duplication'] is False
    assert options['monomorphize_mut'] is None and options['start_from'] == expected_roots
    assert options['include'] == options['opaque'] == options['exclude'] == []
    assert all(options[key] is False for key in ['no_typecheck', 'no_normalize', 'skip_borrowck'])
    quality = json.loads(read(F / 'evidence/current-native-quality-022.json'))
    native = {row['path']: row for row in verify(R, F / 'evidence', quality['files_manifest'])}
    files = []
    for row in translated['files']:
        if not row or row['crate_name'] != 'behavior_core' or row['contents'] is None:
            continue
        relative = row['name'].get('Local')
        assert relative in native
        content = row['contents'].encode()
        assert content == read(R / relative)
        files.append(dict(path=relative, bytes=len(content), sha256=sha(content)))
    owner = read(R / contract['owner']).decode()
    roots, local_counts = [], {}
    for function in translated['fun_decls']:
        if function is None:
            continue
        meta, body = function['item_meta'], function['body']
        kind = next(iter(body)) if isinstance(body, dict) else str(body)
        if meta['is_local']:
            local_counts[kind] = local_counts.get(kind, 0) + 1
            assert kind == 'Structured' and meta['has_errors'] is False
        if meta['started_from']:
            assert meta['is_local'] and kind == 'Structured'
            assert meta['name'][-1].get('Ident', [None])[0] == contract['name']
            assert contract['marker'] in meta['source_text']
            assert meta['source_text'] in owner
            roots.append(dict(id=function['def_id'], name=meta['name'], source_text=meta['source_text']))
    assert len(roots) == 1 and files
    result = dict(format='core038.narrow-admission-diagnostic080.v1', artifact=reference,
        actual_options=options, local_body_counts=local_counts, source_files=files, roots=roots,
        native_manifest=quality['files_manifest'], dependency_sha256=sha(dependency),
        scope='Actual existing check_expr free wrapper and reachable expression dependencies only. This is diagnostic minimization of the failed full graph; complete admit_wire remains unacquired. No P1-P8, theorem, compiler/library/native equivalence or production-readiness acceptance.',
        whole_product_complete=False)
    guarded(work / 'body-closure.json').write_text(json.dumps(result, separators=(',', ':')) + '\n')
    checked(reference, path)
    assert read(F / 'inputs/admission_artifact080.py') == dependency
    print(json.dumps(dict(local_body_counts=local_counts, source_files=len(files),
        scope=config['diagnostic_scope'], whole_product_complete=False)))


if __name__ == '__main__':
    assert len(sys.argv) == 2
    inspect(Path(sys.argv[1]))
