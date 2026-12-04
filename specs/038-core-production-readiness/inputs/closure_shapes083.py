"""Exact private source reshaping; no semantic/source-proof authority inferred."""


def reshape(files):
    graph = 'crates/behavior-core/src/admit/graph.rs'
    pretty = 'crates/behavior-core/src/pretty.rs'
    typing = 'crates/behavior-core/src/admit/typecheck.rs'
    frames = [
        (graph,
         '        WExprKind::Op { args, .. } => args.iter().for_each(|a| references(a, out)),',
         '''        WExprKind::Op { args, .. } => {
            for a in args {
                references(a, out);
            }
        }'''),
        (typing,
         '            WExprKind::Op { args, .. } => args.iter_mut().for_each(|a| walk(a, from)),',
         '''            WExprKind::Op { args, .. } => {
                for a in args {
                    walk(a, from);
                }
            }'''),
        (typing,
         '''    let sig = derived
        .get(name)
        .map(|d| signature_inner(d.body(), derived, cache, visiting))
        .unwrap_or_default();''',
         '''    let sig = match derived.get(name) {
        Some(d) => signature_inner(d.body(), derived, cache, visiting),
        None => crate::semantic::module::Signature::default(),
    };'''),
    ]
    for kind, separator in [('And', 'and'), ('Or', 'or')]:
        before = '''        ExprKind::''' + kind + '''(xs) => xs
            .iter()
            .map(|x| wrap_if(x, prec(x) <= p, cand))
            .collect::<Vec<_>>()
            .join(" ''' + separator + ''' "),'''
        after = '''        ExprKind::''' + kind + '''(xs) => {
            let mut values = Vec::with_capacity(xs.len());
            for x in xs {
                values.push(wrap_if(x, prec(x) <= p, cand));
            }
            values.join(" ''' + separator + ''' ")
        }'''
        frames.append((pretty, before, after))
    expected = {graph, pretty, typing}
    if set(files) != expected:
        raise ValueError('ClosureSourceDomain')
    result = dict(files)
    patches = []
    for path, before, after in frames:
        if result[path].count(before) != 1 or after in result[path]:
            raise ValueError('ClosureSourceFrame')
        result[path] = result[path].replace(before, after, 1)
        patches.append(dict(path=path, before=before, after=after))
    return result, patches
