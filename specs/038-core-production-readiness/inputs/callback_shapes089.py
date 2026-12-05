"""Three fixed callbacks in actual admission-root bodies; not complete callback analysis."""
PATCHES = [('crates/behavior-core/src/admit/mod.rs', 'wire::checked_wire_lengths(&raw, "$").map_err(decode_failure)?;', 'wire::checked_wire_lengths(&raw, "$").map_err(|error| decode_failure(error))?;'), ('crates/behavior-core/src/admit/bounds.rs', '.and_then(literal_parts)', '.and_then(|value| literal_parts(value))'), ('crates/behavior-core/src/decimal.rs', 'Decimal::from_str_exact(s)\n            .map(Dec)', 'Decimal::from_str_exact(s)\n            .map(|value| Dec(value))')]
def reshape(before):
 if set(before)!={p[0] for p in PATCHES}:raise ValueError('CallbackSourceSet')
 after=dict(before)
 for path,old,new in PATCHES:
  if after[path].count(old)!=1:raise ValueError('CallbackSourceFrame:'+path)
  after[path]=after[path].replace(old,new)
 return after,list(PATCHES)
def restore(after,patches):
 result=dict(after)
 for path,old,new in reversed(patches):
  if result[path].count(new)!=1:raise ValueError('CallbackInverseFrame:'+path)
  result[path]=result[path].replace(new,old)
 return result
