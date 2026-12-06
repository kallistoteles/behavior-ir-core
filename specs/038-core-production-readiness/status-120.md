# Core038 status 120 — original decimal decoder acquisition

The original `rust_decimal` 1.43.0 decoder is now available as extracted
Rust intermediate code. The acquisition includes `from_str_exact`,
both numeric accumulation paths, the 64-to-128-bit handoff and
`Decimal::from_parts`. The current Core parser source was checked
before and after. The cached library archive matches the Cargo.lock
checksum, and all 67 packaged files match the unpacked sources.
[Vendor package and source identities](evidence/decimal120/vendor-package.json) ·
[Extraction evidence](evidence/decimal120/ir.json).

| Route | Observed result |
| --- | --- |
| External library metadata | Charon extracted 18 structured bodies from the dependency's optimized representation. |
| Direct library root | Charon extracted 31 structured bodies from the earlier promoted representation of the pinned library source, including the actual `as_bytes` body. The separate monomorphization attempt failed because the Aeneas preset's tuple option is incompatible with monomorphization. |
| Strict whole-decoder Lean translation | Both representations failed. The earlier representation removed several problems specific to the optimized code. Its remaining failures include a slice projection in initial dispatch, an unsupported loop in the rounding helper and an internal error in the 128-bit handler. |
| Actual `handle_data` constructor caller | Strict translation succeeded. The generated definitions contain the high/middle/low word conversion, scale assertion, flag construction and negative-zero handling. |

[Direct extraction](evidence/decimal120/primary.json) ·
[Optimized code diagnostics](evidence/decimal120/lean-base-diagnostics.txt) ·
[Promoted code diagnostics](evidence/decimal120/lean-promoted-diagnostics.txt) ·
[Constructor translation](evidence/decimal120/constructor-call.json) ·
[Generated functions](inputs/decimal120/generated/Funs.lean).

The constructor caller's generated module still imports an external model
for conversion of a borrowed string to an owned string. That call belongs
to the missing-digits error path. Its generated template contains an
axiom, so the generated files are evidence of translation only. The
module still needs a justified binding and Lean elaboration before
it can support a checked constructor theorem. The exact entry point in
the original source passes `ROUND = false`. Proving the implications
of that choice for the actual dispatch remains part of the decoder proof.
[External template](inputs/decimal120/generated/FunsExternal_Template.lean).

The first Cargo extraction failed in the host linker. A separate
Cargo check with the local linker built metadata from the locked library.
The first metadata guard used an outdated output-directory assumption.
The successful extraction reused the artifact path reported by Cargo.
The attempts to select the inherent constructor directly stopped at
the selector, and selecting its actual caller succeeded.
[Run records and provenance](evidence/decimal120/index.json).

This is isolated source acquisition. The generated constructor still
requires a checked correspondence theorem. Full decoder equivalence,
Core integration, the complete-operation latency target and release
validation remain open. The production implementation continues to
use the original decoder.
[Current readiness assessment](readiness.md).
