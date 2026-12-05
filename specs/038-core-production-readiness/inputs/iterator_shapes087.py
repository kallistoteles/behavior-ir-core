"""Eight concrete first-match loops; source frames/inverses are not semantic proofs."""
PATCHES = [('crates/behavior-core/src/semantic/module.rs', 'self.fields.iter().find(|(n, _)| n == name).map(|(_, t)| t)', '({ let mut found = None; for (n, t) in &self.fields { if n == name { found = Some(t); break; } } found })'), ('crates/behavior-core/src/admit/typecheck.rs', 'self.scope.iter().find(|p| p.name == name)', '({ let mut found = None; for p in self.scope { if p.name == name { found = Some(p); break; } } found })'), ('crates/behavior-core/src/admit/typecheck.rs', 'item\n                .fields\n                .iter()\n                .skip(1)\n                .zip(&item.field_locs)\n                .find(|((f, _), _)| f == field)\n                .map(|(_, l)| l.clone())', '({ let mut found = None; for ((f, _), l) in item.fields.iter().skip(1).zip(&item.field_locs) { if f == field { found = Some(l.clone()); break; } } found })'), ('crates/behavior-core/src/admit/typecheck.rs', 'declaration.fields.iter().find(|f| f.name == *name)', '({ let mut found = None; for f in &declaration.fields { if f.name == *name { found = Some(f); break; } } found })'), ('crates/behavior-core/src/admit/typecheck.rs', 'values.iter().find(|(f, _)| f == n).cloned()', '({ let mut found = None; for value in &values { if value.0 == *n { found = Some(value.clone()); break; } } found })'), ('crates/behavior-core/src/admit/typecheck.rs', 'ps.iter().find(|p| p.name == *param)', '({ let mut found = None; for p in ps { if p.name == *param { found = Some(p); break; } } found })'), ('crates/behavior-core/src/admit/typecheck.rs', 'scope.iter().find(|p| p.name == param)', '({ let mut found = None; for p in scope { if p.name == param { found = Some(p); break; } } found })'), ('crates/behavior-core/src/exact.rs', 'Rounding::ALL.into_iter().find(|r| r.as_str() == s)', '({ let mut found = None; for r in Rounding::ALL { if r.as_str() == s { found = Some(r); break; } } found })')]

def reshape(before):
 expected={path for path,_,_ in PATCHES}
 if set(before)!=expected:raise ValueError('IteratorSourceSet')
 after=dict(before)
 for path,old,new in PATCHES:
  if after[path].count(old)!=1:raise ValueError('IteratorSourceFrame:'+path)
  after[path]=after[path].replace(old,new)
 return after,list(PATCHES)

def restore(after,patches):
 result=dict(after)
 for path,old,new in reversed(patches):
  if result[path].count(new)!=1:raise ValueError('IteratorInverseFrame:'+path)
  result[path]=result[path].replace(new,old)
 return result
