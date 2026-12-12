# Stage 244 — Operator families and recursive Type traits

The public entry dispatches an exact result directly and calls a general selector otherwise. Seven general operator families use named functions, with their original rule bodies, call order and arity checks. Inlining the helpers and formatting restores the original file byte for byte. [Family patch](evidence/operator-families-and-traits244/named-operator-families.patch)

The public run uses the same strict settings and 6 GiB bound as the preceding failing public-root trial. It passes symbolic translation and reaches pure post-processing. It exits 2 and emits 0 files. The stack points to the trait-call simplifier at the derived Type clone.

- `Internal error` (line 126, `#[derive(Debug, Clone, PartialEq, Eq)]`)

The follow-up supplies explicit structural Clone and PartialEq implementations. They preserve variant identity, recursively copy and compare the Option payload and keep the original Arc and string operations for leaf payloads. Its focused public run exits 0 and emits 6 files. Lean compiles both type modules and the external function models. The emitted function module fails where Lean resolves `Bool` to Core's Boolean constructor. Both result annotations require Lean's Boolean type.

Both native typing comparisons preserve all 215,280 typed outcomes, 202 module fixtures, 512 dependency graphs and 91 focused Rust tests. The direct trait probe agrees on 30,976 equality comparisons and checks all 176 cloned inputs through Option depth 64. It checks separate cloned boxes and shared Arc identity. The compiled equality control accepting different Option payloads changes 15 typing outcomes. [Explicit trait patch](evidence/operator-families-and-traits244/explicit-type-traits.patch) · [Native and tool receipts](evidence/operator-families-and-traits244/audit.json)

The rooted whole `admit_wire` run on the family tree exits 134 with 40 captured primary diagnostics and 0 files. The process reports an allocation failure during minor garbage collection at the recorded 4 GiB bound. The diagnostic count describes the captured prefix. Complete public typing, whole admission, library adequacy and physical deployment qualification remain open. [Evidence index](evidence/operator-families-and-traits244/archive-index.json) · [Checked exact wrapper](status-243-checked-operator-wrapper.md)
