# Stage 361 — Lifecycle context join and Charon quality checks

The locally patched Charon source and its regression fixture pass upstream `make test` and `make clippy` with the locked Rust SDK. Canonical Rust summaries report 762 passes and 32 declared ignores. The supertrait projection regression passes, and the OCaml suite reads its translation and passes its name-matching and cross-format tests. Tested source did not change. The optional formatting command during `make test` lacked `ocamlformat`. A separate strict `dune build --disable-promotion @fmt` then passes on the same source with the pinned formatter 0.27.0. [Charon patch and original regression](status-339-projection-normalization-and-reference.md)

The tool setup binds the exact Rust cross-target libraries, local linker adaptations, offline Rust standard library dependencies, OCaml libraries, and the pinned documentation and formatter binaries. Earlier setup failures remain in the research record. These checks cover Charon. The actual Core translation still reports the unresolved obligations described below.

## Lifecycle admission

Charon's `core::str::_::as_bytes` include captures the actual structured body of the inherent method. Aeneas completes the earlier shared string prepass. In the field validation loop it then cannot match the incoming and joined contexts. On the exact same IR, focused logging points to an unmatched abstraction associated with the type-checking context and its mutable admission-error vector. The trace gives the rejected context and the candidate abstractions. It does not establish a correct rule for reconciling them. [Prior shared-string diagnosis](status-353-lifecycle-shared-string-borrow.md)

A candidate that replaces the three early continues with one common back edge preserves all 150 lifecycle observations and the ten reserved-name boundary observations. All 11 existing tests pass. It reproduces both original translator diagnostics with the same owners and compiler locations. The loop join and display translation remain open.

The previous whole-module control remains at 16 primary translator diagnostics. The production requirement remains p95 ≤ 65 ms per frozen resident cell, with deployment qualification and full actual-source coverage still open. [Readiness ledger](readiness.md) · [Frozen source, test logs, IR, trace and verifier](evidence/lifecycle-join361/)
