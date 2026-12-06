# Core038 status 115 — original decimal lexical rules and native parser comparison

The isolated indexed decimal validator now has a checked connection all the way
to the original parser's lexical rules. For any Unicode character list and its
exact UTF-8 byte view, the Rust-derived Lean validator succeeds with `true`
exactly when the old pre-decoder rules accept, and succeeds with `false` exactly
when they reject.

The proof covers one optional leading minus, the first dot, nonempty ASCII
digit groups, the byte length after leading zeroes are removed from the joined
digits, and the fractional byte length. It derives the connection between
characters and UTF-8 bytes for arbitrary Unicode input. It does not require the
input to be ASCII. The explicit premise identifies the modeled byte view with
the UTF-8 encoding of the character list.
[Byte model](inputs/decimal115/DecimalLegacy115.lean) ·
[Unicode bridge](inputs/decimal115/DecimalScalar115.lean) ·
[Original source rules](inputs/decimal115/DecimalSourceRules115.lean).

A fresh build of six modules bound the exact Lean sources, the 20 imported
outputs from the checked 114 build, and the 30 newly compiled outputs.
Four explicit type checks passed. The selected export was 30,164,757 bytes
and contained 6,690 declarations. A fresh default kernel accepted it and
rejected a version with one substituted proof term. Both independent reviews
qualified the result within the represented-Unicode lexical scope.
[Proof and replay evidence](evidence/decimal-lexical-proof115.json).

The native experiment also compiles and runs the **complete decimal module** in
two versions. The candidate replaces the lexical checks and keeps the original
numeric decoder call on the same input. It uses a private helper in the module.
The original and candidate agreed on acceptance, error variant and message, and
on exact mantissa, scale, normalized text and fixed text whenever a value was
returned.

| Native module check | Result |
| --- | --- |
| `Dec::parse_str` | 1,957,464 comparisons match |
| Independent accepted and rejected cases | 13 expectations pass |
| `Dec::from_json` | 12 comparisons match |
| Incorrect candidate rejecting exactly 28 significant digits | Compiles, then fails on the expected legal input with mantissa 7000000000000000000000000000 and scale 27 |

The first standalone attempt could not link the cached dependency because its
exact `serde_derive` artifact was absent. An offline lock resolution without the
Core lock selected seven different package identities and stopped before the
build. Seeding the private lock from Core's lockfile and checking package
versions, sources and checksums allowed the offline rebuild and both native
runs to complete. The builds use the dependencies and direct features of the
production decimal module and run in a separate target directory.
[Native module source and harness](inputs/decimal115/native) ·
[Native run evidence](evidence/decimal-native-module115.json). To reproduce the native comparison, copy
the `native` directory outside the Core workspace and run
`cargo run --release --locked` from that directory.

Production Core still uses the original module. The theorem covers lexical
acceptance under the UTF-8 representation premise. The native tests provide
finite evidence about results through the actual numeric decoder. Universal
native correspondence, numeric decoding, integrated admission and execution,
performance and release checks remain open. There are 15 checked tasks and 37
open.
