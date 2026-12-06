"""Require actual structured library bodies; opaque declarations do not qualify."""
import hashlib
import json


def required_bodies(ir, required):
    if ir['has_errors'] is not False:
        raise ValueError('Native104IRHasErrors')
    functions = [f for f in ir['translated']['fun_decls'] if f is not None]
    rows = []
    for name in required:
        candidates = [f for f in functions
                      if f['item_meta']['name'][-1].get('Ident', [None])[0] == name]
        selected = [f for f in candidates if isinstance(f['body'], dict)
                    and f['body'].get('Structured') is not None
                    and f['item_meta']['has_errors'] is False
                    and f['item_meta']['is_local'] is False
                    and [p['Ident'][0] for p in f['item_meta']['name']
                         if 'Ident' in p][:2] == ['core', 'str']]
        if not selected:
            raise ValueError('Native104MissingStructured:' + name)
        for f in selected:
            rows.append(dict(name=name, def_id=f['def_id'], item_meta=f['item_meta'],
                body_sha256=hashlib.sha256(json.dumps(f['body'], sort_keys=True,
                    separators=(',', ':')).encode()).hexdigest()))
    return rows


def required_roots(functions, probe, names):
    # These three frozen probes have one function per blank-line-separated block.
    # This is an exact probe-source check, not a general Rust parser.
    blocks = {b.split('(')[0].split()[-1]: b.strip()
              for b in probe.strip().split('\n\n')}
    if set(blocks) != set(names):
        raise ValueError('Native104ProbeShape')
    roots = [f for f in functions if f['item_meta']['is_local']
             and f['item_meta']['started_from']]
    if sorted(f['item_meta']['name'][-1]['Ident'][0] for f in roots) != sorted(names):
        raise ValueError('Native104RootSet')
    for f in roots:
        meta = f['item_meta']
        name = meta['name'][-1]['Ident'][0]
        if not isinstance(f['body'], dict) or f['body'].get('Structured') is None or meta['has_errors'] is not False:
            raise ValueError('Native104RootBody:' + name)
        text = meta['source_text']
        # rustc item spans may start at fn rather than the visibility token.
        if not isinstance(text, str) or text.strip() not in [blocks[name], blocks[name].removeprefix('pub ')]:
            raise ValueError('Native104RootSource:' + name)
    return roots
