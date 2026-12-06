"""Complete compressed full-admission source/body inspection; no proof acceptance."""
import hashlib,json,io,os,resource,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from source_manifest import verify
from admission_native081 import checked_file
from ir_stream084 import checked_reference,decompress_ir
sha=lambda raw:hashlib.sha256(raw).hexdigest()


def inspect(work):
    work=Path(work)
    if work!=P/'typing-extractions/helper106replay002':
        raise ValueError('AdmissionStreamInspectorScope')
    work=guarded(work)
    resource.setrlimit(resource.RLIMIT_AS,(4*1024**3,)*2)
    resource.setrlimit(resource.RLIMIT_CPU,(180,180))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    source=read(Path(__file__))
    guarded(work/'inspector-controller.py').write_bytes(source)
    reference=json.loads(read(work/'artifact.json'));checked_reference(reference)
    assert reference['raw_max_bytes']==256*1024**2 and reference['compressed_max_bytes']==32*1024**2 and reference['raw_bytes']>0
    compressed_identity=checked_file(work/'behavior_core.llbc.gz',32*1024**2)
    assert (compressed_identity['bytes'],compressed_identity['sha256'])==(reference['compressed_bytes'],reference['compressed_sha256'])
    producer=json.loads(read(work/'subject.json'));config=producer['config']
    source_root=Path(producer['source_root']);source_mode=producer['source_mode']
    assert source_mode=='isolated_candidate_not_production' and source_root==P/'source-candidates/admission099ascii001'
    source_root=guarded(source_root)
    output=io.BytesIO()
    with guarded(work/'behavior_core.llbc.gz').open('rb') as encoded:
        decompress_ir(encoded,output,reference)
    raw=output.getvalue()
    ir = json.loads(raw)
    del raw
    output.close()
    del output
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
    expected_roots = ['crate::decimal::ascii_decimal_unsigned', 'crate::decimal::ascii_decimal_parts']
    assert options['start_from'] == expected_roots == config['roots']
    expected = json.loads(read(work/'helper106-expectations.json'))
    assert options['include'] == ['core::str','core::num']
    assert options['opaque'] == options['exclude'] == []
    assert config['charon_options'] == expected['charon_options']
    assert config['roots'] == expected['roots']
    from native_library104_inspect import required_bodies
    concrete_str = required_bodies(ir, ['as_bytes'])
    named_boundary = [f for f in translated['fun_decls'] if f and f['item_meta']['name'][-1].get('Ident',[None])[0]=='is_char_boundary']
    assert named_boundary == []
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
    owner = read(source_root / 'crates/behavior-core/src/decimal.rs').decode()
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
            root_name = meta['name'][-1].get('Ident', [None])[0]
            assert root_name in ['ascii_decimal_unsigned','ascii_decimal_parts']
            assert 'fn ' + root_name + '(' in meta['source_text']
            assert meta['source_text'] in owner
            assert meta['source_text'] == expected['helper_source_text'][root_name]
            roots.append(dict(**row, source_text=meta['source_text'],
                body_sha256=sha(json.dumps(body, sort_keys=True, separators=(',', ':')).encode())))
    assert len(roots) == 2 and files
    assert {r['name'][-1]['Ident'][0] for r in roots} == {'ascii_decimal_unsigned','ascii_decimal_parts'}
    counts = {key: sum(item is not None for item in translated[key]) for key in
              ['type_decls', 'fun_decls', 'global_decls', 'trait_decls', 'trait_impls']}
    find_names = [row['item_meta']['name'] for row in translated['fun_decls'] if row and row['item_meta']['name'][-1].get('Ident', [''])[0] == 'find']
    from core_iterator097_calls import callsites
    constraints, iterator_methods = [], []
    for trait in translated['trait_decls']:
        if trait is None:continue
        names = [p.get('Ident', [None])[0] for p in trait['item_meta']['name']]
        for index, method in enumerate(trait['methods']):
            if method is None:continue
            body = method['skip_binder']
            if method['params']['trait_type_constraints']:
                constraints.append(dict(trait=names, index=index, name=body['name'],
                    params=method['params'], signature=body['signature'], default=body['default']))
            if names[-1] == 'Iterator' and body['name'] in ['map','cloned']:
                default = body['default']
                iterator_methods.append(dict(trait=names, index=index, name=body['name'],
                    default=default, params=method['params'],
                    direct_local_calls=callsites(ir,default['id']) if default else []))
    retained_patterns = [t for t in translated['trait_decls'] if t is not None
        and [p.get('Ident',[None])[0] for p in t['item_meta']['name']][-1] == 'Pattern']
    result = dict(concrete_str_bodies=concrete_str, original_named_body_acquisition_succeeded=False, named_boundary_present=False, frozen_expectations_sha256=sha(read(work/'helper106-expectations.json')), retained_Pattern_traits=retained_patterns,constrained_trait_methods=constraints, iterator_methods=iterator_methods,
        find_declaration_names=find_names, format='core038.helper106-diagnostic-input.v1', artifact=reference,
        actual_options=options, counts=counts, body_counts=body_counts, local_body_counts=local_counts,
        source_files=files, functions=functions, roots=roots,
        native_baseline_manifest=quality['files_manifest'], source_mode=source_mode,
        source_root=str(source_root), source_typecheck_enabled=True,
        scope='Configured two actual ASCII helper roots only, with unchanged strict checks. Complete configured admit_wire gate remains failed/open. DIAGNOSTIC INPUT VALIDATION ONLY. Original named-boundary acquisition remains failed. No native/compiler/cfg/library refinement or Core proof acceptance.',
        whole_product_complete=False)
    output = guarded(work / 'diagnostic-input.json')
    with output.open('x') as stream:
        stream.write(json.dumps(result, separators=(',', ':')) + '\n')
    assert checked_file(work / 'behavior_core.llbc.gz', 32*1024**2) == compressed_identity
    print(json.dumps(dict(diagnostic_input=checked_file(output),counts=counts, body_counts=body_counts, local_body_counts=local_counts,
                         source_files=len(files), constrained_methods=len(constraints), retained_Pattern_traits=len(retained_patterns),
                         iterator_methods=[dict(name=m['name'],direct_local_calls=len(m['direct_local_calls'])) for m in iterator_methods],
                         whole_product_complete=False)))


if __name__=='__main__':
    assert len(sys.argv)==2
    inspect(Path(sys.argv[1]))
