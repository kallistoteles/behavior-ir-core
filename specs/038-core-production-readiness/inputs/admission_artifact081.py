"""One fixed256MiB admission-IR registration; generic read() remains32MiB."""
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import stat
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from source_manifest import verify

CAP = 256 * 1024**2
FORMAT = 'core038.registered-admission-ir081.v1'
ALLOWED = P / 'typing-extractions/admission081combined001/behavior_core.llbc'
PROTECTED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir'}
sha = lambda raw: hashlib.sha256(raw).hexdigest()


def streamed(path):
    total, digest = 0, hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(65536), b''):
            total += len(block)
            if total > CAP:
                raise ValueError('AdmissionArtifactSize')
            digest.update(block)
    return total, digest.hexdigest()


def register(path):
    path = Path(path)
    if path != ALLOWED or path.name != 'behavior_core.llbc' or PROTECTED & set(path.parts):
        raise ValueError('AdmissionArtifactScope')
    path = guarded(path)
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_nlink != 1:
        raise ValueError('AdmissionArtifactIdentity')
    if not 0 < info.st_size <= CAP:
        raise ValueError('AdmissionArtifactSize')
    size, digest = streamed(path)
    if size != info.st_size:
        raise ValueError('AdmissionArtifactIdentity')
    return dict(format=FORMAT, path=str(path), max_bytes=CAP, bytes=size, sha256=digest)


def checked(reference, allowed):
    allowed = Path(allowed)
    if (allowed != ALLOWED or reference.get('path') != str(allowed) or allowed.name != 'behavior_core.llbc'
            or PROTECTED & set(allowed.parts)):
        raise ValueError('AdmissionArtifactScope')
    if (set(reference) != {'format', 'path', 'max_bytes', 'bytes', 'sha256'}
            or reference.get('format') != FORMAT or type(reference.get('max_bytes')) is not int
            or reference['max_bytes'] != CAP or not re.fullmatch('[0-9a-f]{64}', reference.get('sha256', ''))):
        raise ValueError('AdmissionArtifactRegistration')
    if type(reference.get('bytes')) is not int or not 0 < reference['bytes'] <= CAP:
        raise ValueError('AdmissionArtifactSize')
    path = guarded(allowed)
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_nlink != 1
            or info.st_size != reference['bytes'] or streamed(path) != (reference['bytes'], reference['sha256'])):
        raise ValueError('AdmissionArtifactIdentity')
    return path


def inspect(work):
    work = Path(work)
    work.relative_to(P / 'typing-extractions')
    if work != ALLOWED.parent:
        raise ValueError('AdmissionInspectorScope')
    work = guarded(work)
    resource.setrlimit(resource.RLIMIT_AS, (4 * 1024**3, 4 * 1024**3))
    resource.setrlimit(resource.RLIMIT_CPU, (180, 180))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    source = read(Path(__file__))
    with guarded(work / 'inspector-controller.py').open('xb') as stream:
        stream.write(source)
    reference = json.loads(read(work / 'artifact.json'))
    producer = json.loads(read(work / 'subject.json'))
    config = producer['config']
    source_root = Path(producer['source_root'])
    source_mode = producer['source_mode']
    if source_mode == 'production':
        assert source_root == R
    else:
        assert source_mode == 'isolated_candidate_not_production'
        source_root.relative_to(P / 'source-candidates')
    source_root = guarded(source_root)
    path = checked(reference, work / 'behavior_core.llbc')
    # Sole registered exception, after complete bounded-stream hashing.
    with path.open('rb') as stream:
        raw = stream.read(CAP + 1)
    if (len(raw), sha(raw)) != (reference['bytes'], reference['sha256']):
        raise ValueError('AdmissionArtifactIdentity')
    ir = json.loads(raw)
    del raw
    assert ir['has_errors'] is False
    translated = ir['translated']
    options = translated['options']
    assert str(options['preset']).lower() == 'aeneas'
    stage_index = config['charon_options'].index('--mir')
    expected_stage = config['charon_options'][stage_index + 1]
    assert expected_stage in ['promoted', 'optimized']
    assert str(options['mir']).lower() == expected_stage
    assert options['deallocate_all_locals'] is True and options['no_code_duplication'] is False
    assert options['monomorphize_mut'] is None
    assert options['start_from'] == ['crate::admit::admit_wire']
    assert options['include'] == options['opaque'] == options['exclude'] == []
    for key in ['no_typecheck', 'no_normalize', 'skip_borrowck']:
        assert options[key] is False
    quality = json.loads(read(F / 'evidence/current-native-quality-022.json'))
    native = verify(R, F / 'evidence', quality['files_manifest'])
    native_names = {row['path'] for row in native}
    if source_mode != 'production':
        bindings = producer['source_bindings']
        assert len(bindings) == len(native_names) and {row['path'] for row in bindings} == native_names
        for row in bindings:
            assert sha(read(source_root / row['path'])) == row['sha256']
    files = []
    for item in translated['files']:
        if not item or item['crate_name'] != 'behavior_core' or item['contents'] is None:
            continue
        relative = item['name'].get('Local')
        assert relative in native_names
        content = item['contents'].encode()
        assert content == read(source_root / relative)
        files.append(dict(path=relative, bytes=len(content), sha256=sha(content), file_id=item['id']))
    owner = read(source_root / 'crates/behavior-core/src/admit/mod.rs').decode()
    functions, roots, body_counts, local_counts = [], [], {}, {}
    for function in translated['fun_decls']:
        if function is None:
            continue
        meta, body = function['item_meta'], function['body']
        kind = next(iter(body)) if isinstance(body, dict) else str(body)
        body_counts[kind] = body_counts.get(kind, 0) + 1
        if meta['is_local']:
            local_counts[kind] = local_counts.get(kind, 0) + 1
            assert kind == 'Structured' and meta['has_errors'] is False
        row = dict(id=function['def_id'], name=meta['name'], local=meta['is_local'],
                   started_from=meta['started_from'], body_kind=kind, has_errors=meta['has_errors'])
        functions.append(row)
        if meta['started_from']:
            assert meta['is_local'] and kind == 'Structured'
            assert meta['name'][-1].get('Ident', [None])[0] == 'admit_wire'
            assert 'pub fn admit_wire(w: &wire::WModule)' in meta['source_text']
            assert meta['source_text'] in owner
            roots.append(dict(**row, source_text=meta['source_text'],
                body_sha256=sha(json.dumps(body, sort_keys=True, separators=(',', ':')).encode())))
    assert len(roots) == 1 and files
    counts = {key: sum(item is not None for item in translated[key]) for key in
              ['type_decls', 'fun_decls', 'global_decls', 'trait_decls', 'trait_impls']}
    result = dict(format='core038.complete-admission-ir081.v1', artifact=reference,
        actual_options=options, counts=counts, body_counts=body_counts, local_body_counts=local_counts,
        source_files=files, functions=functions, roots=roots,
        native_baseline_manifest=quality['files_manifest'], source_mode=source_mode,
        source_root=str(source_root), source_typecheck_enabled=True,
        scope='Complete configured actual graph and source consistency only; no native/compiler/cfg/library refinement or Core proof acceptance.',
        whole_product_complete=False)
    output = guarded(work / 'body-closure.json')
    with output.open('x') as stream:
        stream.write(json.dumps(result, separators=(',', ':')) + '\n')
    checked(reference, path)
    print(json.dumps(dict(counts=counts, body_counts=body_counts, local_body_counts=local_counts,
                         source_files=len(files), whole_product_complete=False)))


if __name__ == '__main__':
    assert len(sys.argv) == 2
    inspect(Path(sys.argv[1]))
