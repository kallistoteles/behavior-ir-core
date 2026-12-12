# Stage 353 — Shared string loan in lifecycle translation

The two lifecycle source experiments reproduce the same translator limitation on their exact Charon outputs. A diagnostic-only Aeneas change prints the loan variant and its child type when the existing check fails. It keeps the original condition and refusal. The bounded cold compiler build stopped at its wall limit. An incremental retry of the same admitted sources built the diagnostic compiler.

| Source experiment | Primary diagnostics | Loan and child type | Owner |
| --- | ---: | --- | --- |
| 345 | 2 | `AIgnoredSharedLoan`, `&'Free(81) str` | `lifecycle` |
| 347 | 3 | `AIgnoredSharedLoan`, `&'Free(17) str` | `creation_field_values` |

For both inputs, dropping the added type detail recovers the exact original diagnostic messages, owners, and source spans. The helper extraction in 347 also exposes an `Internal error` in `ValuesUtils.mk_aignored` while processing the missing-field scan in `lifecycle`. The display failure remains present in both inputs. Neither scoped input produces Lean output. [Stage 348 native and formal results](status-348-generated-core-boolean-proof.md)

The rejected child is a shared string reference. Further source experiments can focus on the ways the original loop constructs nested string references. Preserve the existing diagnostic priority, missing-field order, and all observed module products in each comparison. [Frozen IR, diagnostic changes, runs and verifier](evidence/lifecycle-borrow353/)
