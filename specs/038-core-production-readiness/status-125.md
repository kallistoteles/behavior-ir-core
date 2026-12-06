# Core038 status 125 — checked byte-slice decomposition

An explicit indexed Rust split now translates with the strict Lean
checks. For every represented byte slice, Lean checks that the
generated function returns successfully with no value for an empty
slice, or the first byte and all remaining bytes for a nonempty slice.
The proof starts with the bounds on the actual input slice and
discharges the checks for both indices.
[Rust function](inputs/decimal125/split_indexed.rs) ·
[Generated translation](inputs/decimal125/generated/Funs.lean) ·
[Exact value theorem](inputs/decimal125/DecimalSlice125.lean).

A separate native comparison checked all 33,153 subranges of a
256-byte buffer against the standard library's `split_first`.
It compared presence, values, first-element addresses and suffix
addresses and lengths. A separately built executable with the
suffix shifted by one byte failed on the first nonempty range.
The translated and native candidate sources were byte-identical.
[Native comparisons and exact mutation](evidence/decimal125/indexed.json).

The concrete `u8` instantiation of the original slice pattern still
fails strict translation on `PtrMetadata`, including with the existing
byte-metadata lowering. The indexed expression gives a candidate
for that read operation in an isolated decoder trial. Its Lean theorem
covers represented data. The pointer checks supply finite native
evidence for the same buffer regions.
[Original pattern diagnostic](evidence/decimal125/concrete-diagnostics.txt) ·
[Exact extraction trial](evidence/decimal125/concrete.json).

A fresh replay rebuilt four files, checked 20 fresh artifacts and
exported 5,081 declarations. The default kernel accepted the exact
theorem and rejected a substituted proof for `split_exact`. The two
19,713,678-byte streams were byte-checked and retained losslessly.
Only standard Lean axioms were used. Two independent read-only
reviews checked the proof and its scope.
[Expected type](inputs/decimal125/Audit125.lean) ·
[Replay evidence](evidence/decimal125/proof.json) ·
[Retained controls](evidence/decimal125/controls.json).

The earlier 114 proof export was retired after checking its bytes
against the existing identical archive. That reclaimed 18,781,690
apparent bytes with exact-path restoration available.
[Custody](evidence/decimal125/custody.json).

The source correspondence of the original decoder loop and the
effect of an indexed read in that full loop remain open. Integrated
Core validation and latency remain open. The readiness ledger stands
at 15 complete and 37 open.
[Current readiness assessment](readiness.md).
