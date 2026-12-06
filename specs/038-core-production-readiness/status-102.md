# Checkpoint102: universal equations for the decimal byte helpers

2026-12-06 UTC. **Core is not production ready.** The full objective remains
15 checked /37 open tasks. This increment changes proof evidence only: there is
no production integration, new latency result or newly completed full task.

## Result

Four universally quantified equations now pass exact-type and axiom auditing,
export validation and a fresh default-kernel replay. They concern the unchanged
generated099 helpers under the explicit101 read models. This extends101's finite
examples to arbitrary bounded byte views for the fixed generated dot callback.

| Equation | Established behavior in that model |
|---|---|
| `position_loop_exact` | First matching byte, relative counter and exact consumed iterator; total success when `n.val + xs.length ≤ Usize.max`. |
| `position_exact` | The actual modeled iterator entry starts its relative counter at zero, searches the remaining slice and preserves its slice identity. Its arithmetic bound follows from `Slice.property`. |
| `unsigned_branch` | Exactly the branch on a leading ASCII minus, including the boundary check, suffix result and panic outcome. |
| `parts_bytes` | Exact prefix/optional suffix byte lists at the first ASCII dot, unchanged input when absent, and the precise suffix-boundary panic. |

The first two equations use the actual generated pure dot callback. They are
not general theorems about arbitrary Rust `FnMut` callbacks or mutable state.
The byte-view domain also includes views that do not encode valid UTF8, so the
helper equations retain the explicit panic cases rather than assume them away.

## Qualification

`ascii-helpers102-proof002` closed exit0 with unchanged source, no resource stop,
empty child tree/group and no leftovers. It freshly compiled all five modules:
the actual generated types/functions, concrete external definitions, checked
arithmetic support and the four proofs. No unbound101 helper binary was reused.

The exact-type/axiom audit, export and positive fresh-kernel process exited0.
The negative fresh-kernel process exited1 after an actual single-root proof-value
mutation. It reported a declaration type mismatch. The replay covers the four
selected roots and their **5164 transitive declarations**, with only
`Classical.choice`, `Quot.sound` and `propext`. It does not recheck every constant
in every imported library.

Both independent reviewers inspected actual sources, all3236 bound ABI import
files, exports, control mutation and execution records. They did not perform an
independent Lean rerun. A complete independently reproduced release remains open.

Result SHA256:
`04027d8d16156d8e8ca4e58767b69da96d4475203ed3da534ac053e19e638133`.

Proof-source SHA256:
`b1a5219a4106a41e1daa25f6a865ffc44bbca601567f3001c87669f16c4fbc99`.

See the [machine-readable assessment](evidence/ascii-helpers102-assessment002.json),
[proof source](inputs/AsciiHelpers102.lean),
[frozen statements](inputs/AsciiHelpers102Red.lean) and
[source-bound driver](inputs/ascii_helpers102.py). The unchanged generated source
and concrete models were published in101:
[functions](inputs/generated101/BehaviorCore/Funs.lean),
[types](inputs/generated101/BehaviorCore/Types.lean),
[read models](inputs/AsciiHelpers101External.lean) and
[arithmetic support](inputs/AsciiHelpers101Support.lean).

## Preserved failures and expectation identity

RED003 recorded four precise failures of `rfl` on unintroduced universal goals
after successful dependency compilation. These are proof-development controls,
not semantic counterexamples. GREEN002–004 remain failed attempts; GREEN005
compiles all four proofs with empty output streams. The failed preparation and
top-level statement-matcher correction remain retained, with four actual
statement/scaffold rejection controls.

Proof001 remains closed exit1: its audit exposed an incorrectly qualified
external function name in the JSON catalog. The original
[catalog](inputs/ascii-helpers102-roots.json) and frozen theorem statements were
preserved. The separate [audit catalog](inputs/ascii-helpers102-audit-roots001.json)
changes only that function reference from `Aeneas.Std.core…position` to the actual
global `_root_.core…position`; the iterator type remains in `Aeneas.Std`.
The driver checks this exact single-reference transformation. Four actual
expectation mutants reject. No expected type is inferred from a proof result.

## Limits and next source obligations

These are equations for actual generated helper bodies composed with explicit
read models. They do **not** close the native Rust/Lean representation relation,
UTF8 validity and boundary instantiation, native borrowing/provenance, transitive
library adequacy, equivalence to the original higher-level string operations,
full admission or any complete P1–P8/Safety root. Full admission translation still
fails; this increment does not turn its diagnostic inventory into a successful
whole-source extraction.

The next mathematical composition is to connect these byte equations to the
universal Unicode/UTF8 facts from100 and the concrete caller/read contracts.
Complete language/action coverage, authority/Session integration, observations
and identities, durability/recovery/deployment, lifecycle performance and an
independent release remain required.

Native954/quality022 and the retained079 measurements are unchanged. The large
256-object/history8 cell remains p50=164.937ms /p95=197.334ms against50/100ms
targets. No new runtime or speed claim follows from102.

## Evidence custody and publication scope

The complete20,327,327-byte positive export and equally sized invalid-proof export
were independently inspected before lossless gzip custody. Their canonical
archives total6,695,091 bytes. Full decode/EOF/hash and wrong-source/CRC controls,
durable metadata and identity rechecks precede retirement. Exact bytes and
mode/uid/gid/atime/mtime must be restored before historical raw-only consumers.
The original proof result remains unchanged. See the
[custody assessment](evidence/reclaim-102-assessment001.json).

Other qualified closed export/source copies were retained the same way. The
shared canonical monitor alias was excluded. The large IR acquisitions already
used FIFO-to-gzip streaming; no uncompressed245MB disk copy was reclaimed.
Phase75 extends only cumulative eligibility on the original clock; all selected
profile011 physical/per-run limits and free-space floors remain unchanged.

This publication contains reviewable sources, expectations and scoped
assessments. Complete private source/tool/execution/archive packets remain local;
this is not the complete independently reproducible production release.
