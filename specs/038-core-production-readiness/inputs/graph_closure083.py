"""Actual body/source consistency, without semantic or compiler correspondence."""
import hashlib


def inspect_graph(ir, files, root, owner):
    if ir.get('has_errors') is not False:
        raise ValueError('GraphExtractionErrors')
    translated = ir['translated']
    options = translated['options']
    if (str(options['preset']).lower() != 'aeneas'
            or str(options['mir']).lower() != 'promoted'
            or options['start_from'] != [root]
            or any(options[key] != [] for key in ['include', 'opaque', 'exclude'])
            or any(options[key] is not False for key in ['no_typecheck', 'no_normalize', 'skip_borrowck'])
            or options['monomorphize_mut'] is not None):
        raise ValueError('GraphExtractionPolicy')
    source_rows = []
    for entry in translated['files']:
        if not entry or entry['crate_name'] != 'behavior_core' or entry['contents'] is None:
            continue
        path = entry['name'].get('Local')
        raw = entry['contents'].encode()
        if path not in files or raw != files[path]:
            raise ValueError('GraphActualSource')
        source_rows.append(dict(path=path, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()))
    if owner not in {row['path'] for row in source_rows}:
        raise ValueError('GraphOwnerMissing')
    roots = []
    local_count = 0
    for function in translated['fun_decls']:
        if function is None:
            continue
        meta, body = function['item_meta'], function['body']
        if meta['is_local']:
            local_count += 1
            if (meta['has_errors'] is not False or not isinstance(body,dict)
                    or set(body) != {'Structured'} or not isinstance(body['Structured'],dict)):
                raise ValueError('GraphLocalBodyMissing')
        if meta['started_from']:
            source = meta['source_text']
            if (not meta['is_local'] or meta['name'][-1].get('Ident',[None])[0] != 'references'
                    or not isinstance(source,str) or not source or source not in files[owner].decode()
                    or 'for a in args' not in source):
                raise ValueError('GraphRootBody')
            roots.append(dict(id=function['def_id'],name=meta['name'],source_text=source,
                body_sha256=hashlib.sha256(__import__('json').dumps(body,sort_keys=True).encode()).hexdigest()))
    if len(roots) != 1:
        raise ValueError('GraphRootCoverage')
    return dict(format='core038.graph-actual-body083.v1', actual_options=options,
        roots=roots, source_files=source_rows, local_structured_bodies=local_count,
        proof_status='not_checked', native_correspondence='unestablished', whole_product_complete=False)
