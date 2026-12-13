# Stage 529 — Predicate scope and admission through Count

The query proof now uses the emitted Rust lambda-body setup. It constructs the scope in which the reached predicate is checked and forwards that expression's typed result and diagnostics back to the original caller. This reuses the Stage 528 Rust tree and binary.

## Scope and name binding

- The wire clone preserves every expression kind and location. The renaming pass replaces only uses of the selected binder with the canonical candidate name. Its ordered loops cover ordinary operands and derived-call arguments, including repetitions.
- The predicate scope drops the shadowed name, retains the other parameters in their original order with their roles and types, and adds a read parameter for the selected entity. The checker receives the same declarations, registry, and migration policy. Whole-state queries are disabled and the candidate-local rules are enabled.
- On return, the original scope and policy are restored. The expression's exact typed result and final diagnostic buffer reach the caller.
- The new Count composition requires capacity and expression evidence only where an accepted query base reaches a predicate. For ordinary expressions, the existing structural verifier can supply that evidence in the renamed predicate scope. Other expression forms still need their own correspondence.

## Validation

| Check | Result |
| --- | --- |
| Source | The bounded extraction confirms 29 reused generated definitions and binds the lambda setup to tree `302534b89c530d8d816c377f66583b3a2dc881f6`. |
| Kernel | Thirteen theorem roots replay in a fresh default Lean kernel. The application proof rejects variants that enable whole-state queries or keep the original scope. The kernel rejects a substituted Count tree proof. |
| Public comparisons | The 30 new IR 0.6 and 0.8 fixtures match the integrated release through both text and wire admission. The cases include shadowing, captured values, derived-call arguments, restored scope, nested query refusal, and diagnostic order. |
| Regression | The candidate is the same binary as Stage 528, with 1,984 previous exact comparisons and 31 passing targeted tests. The combined comparison count is 2,014. |

The argument is conditional on the declared primitive contracts and independent correspondence for each reached expression in its predicate scope. Whole-release correspondence, query-fold typing and diagnostics, the remaining expression forms, and production deployment qualification remain open. The next latency qualification is still **p95 ≤ 65 ms** for the frozen workload on the intended durable deployment. [Evidence index](evidence/predicate-context529/archive-index.json) · [Integrated release measurements](status-262-integrated-projection-release-validation.md)
