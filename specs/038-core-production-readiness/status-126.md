# Core038 status 126

The complete exact decimal decoder in an isolated copy of
`rust_decimal` 1.43.0 now passes strict translation and a fresh
Lean build. The native comparison matched the original library
on 521,715 test cases in each of the exact and rounding modes.
Each comparison checked success or failure, all 16 output bytes
on success, and both debug and display forms on failure. The
corpus includes decimal boundaries, underscored inputs, signs,
invalid text and Unicode. It recorded 36,972 exact successes
and 136,113 rounding successes, with repeated inputs counted.
[Comparison source](inputs/decimal126/compare.rs) and
[final native build and extraction](evidence/decimal126/elaborated.json).

The first variant replaced the entry pattern and six byte-slice
operations with the exact indexed function from 125. It passed
the native comparison and removed the slice metadata diagnostic.
Strict translation still failed in shared rounding code. The
second variant specialized the existing eight-function dispatch
family for the `ROUND = false` path. It retained each of the
three existing underflow branches and left the rounding entry
point on its existing route. That variant translated strictly.
Lean then reported that the input parameter `str` hid the
namespace of the translated dispatch functions.
[Indexed trial](evidence/decimal126/indexed.json),
[rounding diagnostic](evidence/decimal126/indexed-diagnostics.txt),
[exact specialization](evidence/decimal126/exact.json) and
[name collision](evidence/decimal126/lean-diagnostics.txt).

The final isolated source renames that parameter to `input`.
The actual Rust build and differential comparison were repeated.
The generated Lean files were preserved verbatim. The sole
external body needed by this translation uses the existing
121 valid UTF-8 text-copy model with its import redirected to
the new generated types. The model represents the returned text
under its valid UTF-8 premise. Physical allocation remains outside
that model. The first combined build reached its local storage
cap during the function module check. A separate bounded run
built all four modules from fresh outputs with warnings treated
as errors. It retained the stopped and successful receipts.
[Checked Lean source](inputs/decimal126/checked/Indexed/Funs.lean),
[external model](inputs/decimal126/checked/Indexed/FunsExternal.lean),
[stopped run](evidence/decimal126/elaborated.json) and
[fresh Lean build](evidence/decimal126/lean-checked.json).

The two earlier closed intermediate representations were archived
losslessly with exact-path restoration. The current representation
remains available to build the correspondence proof.
[Custody evidence](evidence/decimal126/custody.json).

The general correspondence between this decoder and the original
source behavior, the whole-Core integration, and the complete latency
measurement remain open. The production source was unchanged.
The readiness ledger stays at 15 complete and 37 open.
[Current readiness assessment](readiness.md).
