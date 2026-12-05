"""Exact private numeric-source frames, not a generic Rust equivalence proof."""
PATCHES = [('crates/behavior-core/src/decimal.rs', 'impl Dec {', "/// Byte length after removing only the leading ASCII zeroes.\nfn significant_len(text: &str) -> usize {\n    let bytes = text.as_bytes();\n    let mut start = 0;\n    while start < bytes.len() && bytes[start] == b'0' {\n        start += 1;\n    }\n    bytes.len() - start\n}\n\nimpl Dec {"), ('crates/behavior-core/src/decimal.rs', "let significant = all.trim_start_matches('0').len();", 'let significant = significant_len(&all);'), ('crates/behavior-core/src/exact.rs', '/// `k / 10^scale` in plain notation, normalized (no trailing zeros, `-0` → `0`).', "/// End byte offset after removing only trailing ASCII zeroes.\n/// Removing ASCII zero bytes preserves the input UTF-8 character boundary.\nfn fraction_end(text: &str) -> usize {\n    let bytes = text.as_bytes();\n    let mut end = bytes.len();\n    while end > 0 && bytes[end - 1] == b'0' {\n        end -= 1;\n    }\n    end\n}\n\n/// `k / 10^scale` in plain notation, normalized (no trailing zeros, `-0` → `0`)."), ('crates/behavior-core/src/exact.rs', "let frac = frac.trim_end_matches('0');", 'let frac = frac.split_at(fraction_end(frac)).0;')]
def reshape(before):
 if set(before)!={p[0] for p in PATCHES}:raise ValueError('TrimSourceSet')
 after=dict(before)
 for path,old,new in PATCHES:
  if after[path].count(old)!=1:raise ValueError('TrimSourceFrame:'+path)
  after[path]=after[path].replace(old,new)
 return after,list(PATCHES)
def restore(after,patches):
 result=dict(after)
 for path,old,new in reversed(patches):
  if result[path].count(new)!=1:raise ValueError('TrimInverseFrame:'+path)
  result[path]=result[path].replace(new,old)
 return result
