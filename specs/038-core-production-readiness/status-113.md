# Core038 status 113 — decimal validation without string slicing

Core remains short of production readiness. This checkpoint separates two
results. The existing decimal helper translation fails in Rust's string indexing
implementation. An isolated alternative removes that dependency, agrees with the
original lexical checks in native comparisons, and reaches a more specific
translation failure involving shared byte slices.

## What the actual Rust extraction shows

The strict replay of the preserved helper106 IR passed input validation and
failed Aeneas with exit 2. The supervised worker exited 1 with unchanged source,
no resource stop, and an empty process tree and group. Both independent reviews
confirmed the failure and its scope. The original acquisition still lacks the
named UTF-8 boundary body. The replay generated zero files.

The [call-site inspection](evidence/decimal-call-paths113.json) resolves the three
explicit str indexing calls through the provided `SliceIndex` implementations.
They select shared `RangeFrom::index`, `RangeTo::index`, and
`RangeFrom::index`. Both selected implementations call a shared `get` whose
retained body contains raw pointer construction and `UbChecks`. Both also
contain a call to `slice_error_fail` on a failure path. Mutating methods occur
in the retained trait implementations separately from the captured indexing
paths. This is a syntactic inspection of the retained IR. It establishes neither
runtime branch reachability nor a justification for dropping trait methods.

The replay used the newly declared explicit 6 GiB root reserve. That operational
choice was made under the active investigation and kept the 3,792 MiB data floor
and other limits. The earlier 8 GiB profiles retain their historical results.
Disk did not cause this translation failure.
[Receipt](evidence/helper106-replay003/receipt.json).

## The narrower experiment

The decimal parser constructs substrings to check syntax and count digits. The
subsequent numeric decoder receives the original input. The private prototype
checks the same lexical condition in one pass over the UTF-8 bytes, without
constructing those substrings or concatenating integer and fractional digits.
It accepts one optional initial minus and an optional decimal point between
nonempty digit groups. It counts fractional digits and counts significant digits
from the first nonzero digit. A counter can exceed 28 by at most one before the
scan returns. That bound and equivalence to the original still need universal
proof and connection to the compiler representation.

| Check | Result |
| --- | --- |
| Native comparison to the lexical gate copied from the current Core source | 1,957,464 matching comparisons, plus 13 independent expected results |
| Incorrect source using `>= 28` for significant digits | Compiled, then rejected on a legal 28-digit case |
| Initial standalone Charon invocation | Failed to find the required Rust tool environment |
| Charon using the pinned environment | Extracted the byte function and, separately, the text entry point with concrete `as_bytes` |
| Strict stock Aeneas on the byte function | Exit 2 at a shared slice metadata projection |
| Strict Aeneas 105 on the text entry point | Exit 2 at the shared byte slice pattern binding, zero generated files |

Both extracted artifacts came from the actual prototype Rust source with no
added opacity, exclusions, or IR edits. Aeneas 105 already models a direct read
of the length of a shared byte slice. The new IR also carries metadata into
reference construction. The failure span lands in the first slice pattern and
the input contains both forms. The exact failing evaluation step and the
obligations for reborrow, head and tail still require a focused check before
any compiler change. There are also two separate native and analysis Rust
toolchains in this diagnostic. The native comparison tests the source under
the production Rust toolchain, while Charon reads its pinned analysis compiler.

The candidate is isolated and no changes were made to production Rust. The
numeric decoder, whole parser, consumer correspondence, performance and release
gates remain open. No task checkbox was closed. There are 15 checked and 37 open.

[Prototype and comparison](inputs/decimal_validation113.rs) ·
[Commands and results](evidence/decimal-validation113.json) ·
[Source recheck](evidence/helper106-replay003-source-after.json)

## Follow-up isolation

Three smaller Rust probes translated successfully with Aeneas 105. They
converted text to bytes, reborrowed the entire byte slice, and read the first
byte with a slice pattern. Their Lean output was generated and proof checking
remains open. Three further probes that bind the tail of the slice all failed
with the same metadata projection diagnostic. This includes a single tail
binding with no loop. The retained tail IR computes a shortened length using
`PtrMetadata` as an arithmetic operand, whereas the existing lowering covers
direct assignments. This narrows the cause to operations used to construct the
shortened view.

A second version keeps a byte index into the original slice. It passed the same
native comparisons and Charon extraction. The strict translator reached loop
analysis and failed to establish a fixed point in its two-iteration limit.
The indexed source gives a route to investigate loop-state representation before
adding support for tail construction. No Lean files were emitted for either
complete validator.

[Indexed prototype](inputs/decimal_validation_index113.rs) ·
[Probe and indexed run evidence](evidence/decimal-validation-followup113.json)
