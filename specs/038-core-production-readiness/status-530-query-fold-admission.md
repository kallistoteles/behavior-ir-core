# Stage 530 — Query-fold admission

The trial binds the emitted Rust admission for `any`, `all`, `sum`, `min`, `max`, and `unique` to the checked query and predicate routes. It proves the exact accepted expression, including its type and identity, or the exact first reached refusal.

- Admission checks query permission first, then the selected query, then the predicate in its candidate scope. A refusal at any of those steps suppresses the later steps.
- The type verdict uses the existing checked Core typing policy. `any` and `all` require Bool, `sum` uses Core addition to select its result type, `min` and `max` require ordering and yield an option, and `unique` yields Bool. The Bool diagnostic uses the predicate position. The numeric and ordering diagnostics use the fold position.
- A successful fold retains the query and predicate in order and carries their registry evidence into the expression tree. Its canonical identity frames the aggregate code and result type before the query and predicate digests. Source locations and the binder remain on the typed node.
- The proof uses the Stage 529 scope and rename checks for reached predicates. Their expression evidence and the standard representation laws remain explicit premises.

| Validation | Result |
| --- | --- |
| Source tree | `532ba423411d1b8d2f82604fa472e3f4b269cb5f`. The only Rust diff uses the existing text assembly helper for the three fold type diagnostics. |
| Source binding | Seventy-five unchanged emitted definitions checked, including the fold type dispatcher and the expression hash. The existing Core type policy supplies the arithmetic and ordering decisions. |
| Kernel | Twelve theorem roots accepted by a fresh default kernel. Negative controls change query permission, the Bool diagnostic's location, or the emitted aggregate. The exact proof rejects each change. The kernel also rejects a substituted fold tree proof. |
| Native | All 66 new IR 0.6/0.8 input cases match the integrated release through both text and wire admission. The 2,014 previous exact comparisons and 31 targeted tests also pass on this trial. |

Remaining work includes the other expression forms, literal decoding, general cycle-search completeness, whole-release correspondence, and intended deployment qualification. The existing ext4 guest measurements belong to the integrated release. Qualification on the intended durable deployment still uses **p95 ≤ 65 ms** for the frozen workload. [Evidence index](evidence/query-fold530/archive-index.json) · [Integrated release measurements](status-262-integrated-projection-release-validation.md)
