//! The reference graph between derived values, derived from references in the IR.
//!
//! The graph is a view, not a declaration (PRINCIPLES.md §8): edges come from `derived`
//! expression nodes. Cycles are found here, on names, because a cycle has no content hash.

use std::collections::{BTreeMap, BTreeSet, btree_set};

use crate::admit::AdmissionError;
use crate::wire::{WDerived, WExpr, WExprKind};

/// Names of derived values referenced anywhere in `e`.
pub(crate) fn references(e: &WExpr, out: &mut BTreeSet<String>) {
    match &e.kind {
        WExprKind::Derived { name, .. } => {
            out.insert(name.clone());
        }
        WExprKind::Op { args, .. } => {
            for arg in args {
                references(arg, out);
            }
        }
        WExprKind::In { arg, .. }
        | WExprKind::Wrap { arg, .. }
        | WExprKind::Rescale { arg, .. }
        | WExprKind::StrictUnwrap(arg)
        | WExprKind::EnumMap { arg, .. } => references(arg, out),
        WExprKind::Lambda { query, body, .. } => {
            references(query, out);
            references(body, out);
        }
        WExprKind::Lit { .. }
        | WExprKind::Field { .. }
        | WExprKind::Param(_)
        | WExprKind::Select { .. } => {}
    }
}

/// Topological order (dependencies first, ties by name), or one `CYCLE` error per cycle.
pub(crate) fn evaluation_order(derived: &[WDerived]) -> Result<Vec<String>, Vec<AdmissionError>> {
    let mut known = BTreeSet::new();
    for declaration in derived {
        known.insert(declaration.name.clone());
    }
    let mut edges: BTreeMap<String, BTreeSet<String>> = BTreeMap::new();
    let mut locs = BTreeMap::new();
    for d in derived {
        let mut refs = BTreeSet::new();
        references(&d.body, &mut refs);
        refs.retain(|r| known.contains(r));
        edges.entry(d.name.clone()).or_default().extend(refs);
        locs.entry(d.name.clone()).or_insert_with(|| d.loc.clone());
    }

    let cycles = find_cycles(&edges);
    if !cycles.is_empty() {
        let mut errors = Vec::new();
        for cycle in cycles {
            let mut path = cycle.clone();
            if let Some(first) = cycle.first() {
                path.push(first.clone());
            }
            let mut message = "derived values form a cycle: ".to_string();
            message.push_str(&path.join(" → "));
            let mut error = AdmissionError::new("CYCLE", message, None);
            if let Some(first) = cycle.first()
                && let Some(loc) = locs.get(first)
            {
                error.loc = Some(loc.clone());
            }
            for name in &cycle {
                if let Some(loc) = locs.get(name) {
                    error.related_locs.push(loc.clone());
                }
            }
            errors.push(error);
        }
        return Err(errors);
    }

    // Kahn's algorithm; the ready set is ordered by name.
    let mut remaining = BTreeMap::new();
    let mut ready = BTreeSet::new();
    for (name, dependencies) in &edges {
        let count = dependencies.len();
        remaining.insert(name.clone(), count);
        if count == 0 {
            ready.insert(name.clone());
        }
    }
    let mut order = Vec::new();
    while let Some(next) = ready.pop_first() {
        remaining.remove(&next);
        for (name, deps) in &edges {
            if deps.contains(&next)
                && let Some(c) = remaining.get_mut(name)
            {
                *c -= 1;
                if *c == 0 {
                    ready.insert(name.clone());
                }
            }
        }
        order.push(next);
    }
    Ok(order)
}

/// Each cycle once, as a path starting at its smallest name.
fn find_cycles(edges: &BTreeMap<String, BTreeSet<String>>) -> Vec<Vec<String>> {
    let mut cycles = Vec::new();
    let mut covered: BTreeSet<String> = BTreeSet::new();
    for start in edges.keys() {
        if covered.contains(start) {
            continue;
        }
        if let Some(path) = path_back_to(start, edges, &covered) {
            for name in &path {
                covered.insert(name.clone());
            }
            cycles.push(path);
        }
    }
    cycles
}

fn next_dependency<'a>(
    mut dependencies: btree_set::Iter<'a, String>,
) -> (btree_set::Iter<'a, String>, Option<&'a String>) {
    let dependency = dependencies.next_back();
    (dependencies, dependency)
}

/// Depth-first search from `start` for a path that returns to `start`, visiting names in
/// order and never entering nodes of already reported cycles.
fn path_back_to(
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
        // A return edge decides this search immediately. Pending paths are then discarded.
        if nexts.contains(start) {
            found = Some(path);
            break;
        }
        // Push in reverse so the smallest name is explored first.
        let mut dependencies = nexts.iter();
        while let (remaining, Some(next)) = next_dependency(dependencies) {
            dependencies = remaining;
            if !covered.contains(next) && !path.contains(next) && seen.insert(next.clone()) {
                let mut next_path = path.clone();
                next_path.push(next.clone());
                stack.push((next.clone(), next_path));
            }
        }
    }
    found
}
