"""Exact private loop source reshaping; no semantic/source theorem inferred."""
FRAMES = [
    (
        'crates/behavior-core/src/wire.rs',
        '''pub(crate) fn checked_wire_lengths(v: &Value, path: &str) -> R<()> {
    let check = |n: usize| {
        if u32::try_from(n).is_ok() {
            Ok(())
        } else {
            fail(path, "ENCODING_LIMIT: length exceeds u32")
        }
    };
    match v {
        Value::String(s) => check(s.len())?,
        Value::Array(a) => {
            check(a.len())?;
            for (i, v) in a.iter().enumerate() {
                checked_wire_lengths(v, &format!("{path}[{i}]"))?;
            }
        }
        Value::Object(o) => {
            check(o.len())?;
            for (k, v) in o {
                check(k.len())?;
                checked_wire_lengths(v, &format!("{path}.{k}"))?;
            }
        }
        _ => {}
    }
    Ok(())
}
''',
        '''pub(crate) fn checked_wire_lengths(v: &Value, path: &str) -> R<()> {
    let check = |n: usize| {
        if u32::try_from(n).is_ok() {
            Ok(())
        } else {
            fail(path, "ENCODING_LIMIT: length exceeds u32")
        }
    };
    match v {
        Value::String(s) => check(s.len())?,
        Value::Array(a) => {
            check(a.len())?;
            let mut result = Ok(());
            for (i, v) in a.iter().enumerate() {
                if let Err(error) = checked_wire_lengths(v, &format!("{path}[{i}]")) {
                    result = Err(error);
                    break;
                }
            }
            result?;
        }
        Value::Object(o) => {
            check(o.len())?;
            let mut result = Ok(());
            for (k, v) in o {
                if let Err(error) = check(k.len()) {
                    result = Err(error);
                    break;
                }
                if let Err(error) = checked_wire_lengths(v, &format!("{path}.{k}")) {
                    result = Err(error);
                    break;
                }
            }
            result?;
        }
        _ => {}
    }
    Ok(())
}
''',
    ),
    (
        'crates/behavior-core/src/admit/hash.rs',
        '''    for (name, ty) in fields {
        e.str(name)?;
        e.ty(ty)?;
    }
''',
        '''    let mut fields_result = Ok(());
    for (name, ty) in fields {
        if let Err(error) = e.str(name) {
            fields_result = Err(error);
            break;
        }
        if let Err(error) = e.ty(ty) {
            fields_result = Err(error);
            break;
        }
    }
    fields_result?;
''',
    ),
    (
        'crates/behavior-core/src/admit/typecheck.rs',
        '''        for (arg, expected) in args.iter().zip(&d.params) {
            let Some(p) = self.param(arg) else {
                self.err("UNKNOWN_PARAM", format!("unknown parameter `{arg}`"), loc);
                return None;
            };
            if p.ty != expected.ty {
                let msg = format!("`{arg}` is `{}`, `{name}` expects `{}`", p.ty, expected.ty);
                self.err("TYPE_MISMATCH", msg, loc);
                return None;
            }
        }
''',
        '''        let mut args_valid = true;
        for (arg, expected) in args.iter().zip(&d.params) {
            let Some(p) = self.param(arg) else {
                self.err("UNKNOWN_PARAM", format!("unknown parameter `{arg}`"), loc);
                args_valid = false;
                break;
            };
            if p.ty != expected.ty {
                let msg = format!("`{arg}` is `{}`, `{name}` expects `{}`", p.ty, expected.ty);
                self.err("TYPE_MISMATCH", msg, loc);
                args_valid = false;
                break;
            }
        }
        if !args_valid {
            return None;
        }
''',
    ),
    (
        'crates/behavior-core/src/admit/typecheck.rs',
        '''        let mut map: BTreeMap<&str, &str> = BTreeMap::new();
        for (from, into) in mapping {
            if !source.values.contains(from) {
                let msg = format!("`{from}` is not a value of `{}`", source.name);
                self.err("INVALID_LITERAL", msg, loc);
                return None;
            }
            if !target.values.contains(into) {
                let msg = format!("`{into}` is not a value of the target `{}`", target.name);
                self.err("INVALID_LITERAL", msg, loc);
                return None;
            }
            if map.insert(from, into).is_some() {
                let msg = format!("`{}.{from}` is mapped twice", source.name);
                self.err("INVALID_LITERAL", msg, loc);
                return None;
            }
        }
''',
        '''        let mut map: BTreeMap<&str, &str> = BTreeMap::new();
        let mut mapping_valid = true;
        for (from, into) in mapping {
            if !source.values.contains(from) {
                let msg = format!("`{from}` is not a value of `{}`", source.name);
                self.err("INVALID_LITERAL", msg, loc);
                mapping_valid = false;
                break;
            }
            if !target.values.contains(into) {
                let msg = format!("`{into}` is not a value of the target `{}`", target.name);
                self.err("INVALID_LITERAL", msg, loc);
                mapping_valid = false;
                break;
            }
            if map.insert(from, into).is_some() {
                let msg = format!("`{}.{from}` is mapped twice", source.name);
                self.err("INVALID_LITERAL", msg, loc);
                mapping_valid = false;
                break;
            }
        }
        if !mapping_valid {
            return None;
        }
''',
    ),
    (
        'crates/behavior-core/src/admit/graph.rs',
        '''fn path_back_to(
    start: &str,
    edges: &BTreeMap<String, BTreeSet<String>>,
    covered: &BTreeSet<String>,
) -> Option<Vec<String>> {
    let mut stack: Vec<(String, Vec<String>)> = vec![(start.to_string(), vec![start.to_string()])];
    let mut seen: BTreeSet<String> = BTreeSet::new();
    while let Some((node, path)) = stack.pop() {
        let Some(nexts) = edges.get(&node) else {
            continue;
        };
        // Push in reverse so the smallest name is explored first.
        for next in nexts.iter().rev() {
            if next == start {
                return Some(path.clone());
            }
            if covered.contains(next) || path.contains(next) || !seen.insert(next.clone()) {
                continue;
            }
            let mut p = path.clone();
            p.push(next.clone());
            stack.push((next.clone(), p));
        }
    }
    None
}
''',
        '''fn path_back_to(
    start: &str,
    edges: &BTreeMap<String, BTreeSet<String>>,
    covered: &BTreeSet<String>,
) -> Option<Vec<String>> {
    let mut stack: Vec<(String, Vec<String>)> = vec![(start.to_string(), vec![start.to_string()])];
    let mut seen: BTreeSet<String> = BTreeSet::new();
    let mut found = None;
    while let Some((node, path)) = stack.pop() {
        let Some(nexts) = edges.get(&node) else {
            continue;
        };
        // Push in reverse so the smallest name is explored first.
        for next in nexts.iter().rev() {
            if next == start {
                found = Some(path.clone());
                break;
            }
            if covered.contains(next) || path.contains(next) || !seen.insert(next.clone()) {
                continue;
            }
            let mut p = path.clone();
            p.push(next.clone());
            stack.push((next.clone(), p));
        }
        if found.is_some() {
            break;
        }
    }
    found
}
''',
    ),
]

def reshape(files):
    if set(files) != {row[0] for row in FRAMES}:
        raise ValueError('LoopSourceDomain')
    result = dict(files)
    patches = []
    for path,before,after in FRAMES:
        if result[path].count(before) != 1 or after in result[path]:
            raise ValueError('LoopSourceFrame')
        result[path] = result[path].replace(before,after,1)
        patches.append(dict(path=path,before=before,after=after))
    return result,patches
