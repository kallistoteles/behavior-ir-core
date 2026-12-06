# Core038 status 124 — actual decoder guards and slice failure

Lean now checks the two original `rust_decimal` overflow predicates
against the exact-mode arithmetic model. The checked results cover
all inputs to the extracted predicates.

| Original function | Exact checked result |
| --- | --- |
| `overflow_64(x)` | `x ≥ floor((2^64 - 1) / 10) - 255` |
| `overflow_128(x)` | `x ≥ 2^96` |

The first proof follows the division and subtraction in
the library's switch threshold. The second checks the actual 96-bit
constant and comparison. Charon extracted the original functions and
constant initializers. Aeneas generated the Lean bodies with the strict
checks enabled and with no external function template.
[Actual generated functions](inputs/decimal124/generated/Funs.lean) ·
[Predicate proofs](inputs/decimal124/DecimalGuards124.lean).

A fresh replay rebuilt four files, verified 20 fresh compiler
artifacts and 105 pinned imports, and exported 4,338 declarations. The
default kernel accepted both exact-type roots and rejected a substituted
`narrow_guard` proof. Only standard Lean axioms were used. Both
14,503,122-byte streams were byte-checked and retained losslessly.
Two independent reviews confirmed the predicate scope. The two
earlier failed proof elaborations remain recorded.
[Expected theorem types](inputs/decimal124/Audit124.lean) ·
[Replay evidence](evidence/decimal124/proof.json) ·
[Retained controls](evidence/decimal124/controls.json).

The slice probe now isolates the actual standard library body of
`split_first` and its one-call wrapper. With that exact slice body,
strict translation fails on the `PtrMetadata` projection at
`core/src/slice/mod.rs:201:15–33`. This is the length projection in the
slice pattern that selects the first element and suffix. A broader
include failed earlier on a formatter type. Two other name patterns
failed to acquire the slice body. The successful isolation used a
3 MiB prospective temporary allocation after a 10 MiB projection
was refused by the existing root floor.
[Exact slice probe](inputs/decimal124/split_first_u8.rs) ·
[Isolated slice receipt](evidence/decimal124/wildcard-split.json) ·
[Exact translation diagnostic](evidence/decimal124/wildcard-split-diagnostics.txt) ·
[Broad trial](evidence/decimal124/split.json).

The arithmetic predicates now have source-bound proofs. The original
decoder still needs correspondence for reading the bytes, applying
those checks in the actual loop, and producing the constructor input.
Integrated Core validation and latency remain open. The readiness
ledger stands at 15 complete and 37 open.
[Current readiness assessment](readiness.md).
