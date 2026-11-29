# Research decisions

## Exact subject and stages

Decision: implement normalized LD8 finish, not the old view-maintenance kernel. The original module has no finish precondition and always assigns Child.phase=Terminal; references and complete resulting-state constraints remain obligations justified by the preserved owner relation. Terminal-to-Terminal emits an assignment while Store omits an unchanged version. Binding refusals precede evaluator execution; history then changed-version revision exhaustion are preparation errors after ALLOW. Gone/Abandoned are not finish denials. Structural/reference validity is distinct from lifecycle Safety.

Sources: `experiments/transition-study036/expected/ld8-module.json`, `src/fixtures.rs:58-172`, `crates/behavior-core/src/invocation.rs:573-693`, `eval.rs:3592-3624,3691-3778`, `crates/behavior-store/src/store.rs:2231-2239,2488-2523`. Current036 selector and view implementation do not establish independent semantic execution.

## Source representation and tools

Decision: first try owned algebraic lists for arbitrary ID bytes and typed rows, explicit enums and checked counters. This avoids unadmitted BTreeMap/String interpretations and known loop early-return/returned-borrow failures. Prove actual byte equality, lookup/update and retained-summary functions against independent finite-list/map denotation. Box erasure and scalar checked arithmetic are pinned generic tool/runtime semantics with explicit justification. Allocation/stack failure cannot become semantic success.

Existing pinned sources: `w001/analysis-backend-build/a0058/lean/Aeneas/Std/Alloc/Boxed.lean`, `Std/Scalar/CheckedOps/Add.lean`, `Std/Scalar/EqOrd.lean`; Rust Box source in `analysis-toolchain/a0039/sysroot/lib/rustlib/src/rust/library/alloc/src/boxed.rs`. Existing Aeneas loop source explicitly does not support early loop returns. Vec is an alternative only with its actual length/growth/ownership bounds and source relation; it is not an unbounded mathematical list by fiat. No new toolchain/support series is authorized by this gate.

Reuse pinned binaries from `analysis-toolchain/a0040/result.json`, Lean SDK/recheck from a0051/a0053 and prepared Aeneas backend/cache from a0058/a0060. The old `analysis_ready=false` is preserved; new-route readiness must be observed. Reuse `check_declared_proof_v2` for actual expected types, axiom audit and fresh selected-root literal replay; no renamed stale whole-Views proof context.

## Claim limits

Decision: target P2/P3 only under explicit normalized representation/domain premises. Full native JSON/refusal envelopes, metadata/UTF8 admission, module/Safety certificate binding and legacy-native equivalence are P1/later bridges, not established by source hashes or finite comparisons. Identifiers are arbitrary Core UTF8 byte strings, never numeric fixture IDs; any broader byte representation does not silently claim Core admission. Existing035 finite Fin/Nat models provide patterns only and omit revisions/native overflow; their roots cannot certify this source.

No application publication happens. Provisional history/versions are distinct from actual acceptance. The first source gate includes complete typed outcomes, count reconstruction and discriminating controls, not benchmarks or a new crypto backend.
