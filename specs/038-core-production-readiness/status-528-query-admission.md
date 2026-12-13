# Stage 528 — Query admission through Count

The trial mounts the actual recursive Rust query checker in the admission proof, including entity selection, filters, union, intersection, difference, and refusal of other expressions. The Count proof now consumes this checker directly. Lean checks the exact typed query, error buffer, source location, and canonical identity under the declared primitive and reached-predicate contracts.

## What was checked

- A selector tests the declared entity before constructing its query node. A filter checks its base before calling the predicate with the base entity and source binder. The Bool check points to the admitted predicate's location.
- Set operations visit the first and then the second operand. A missing or rejected operand suppresses subsequent checks. If both succeed they must name the same entity type. The admitted node preserves left and right in their original order.
- Query identity starts with the existing domain tag and operator-specific encoding. The entity precedes the ordered child digests. Source locations and the filter binder remain on the typed node, outside the query hash. The theorem checks this framing against the emitted code and takes the underlying encoder operations as premises.
- The recursive query evidence now supplies Count with the predicates reached by an accepted query and shows that its incoming diagnostic buffer is preserved. The predicate checker itself still supplies its exact result, context writeback, and registry evidence through an explicit contract.

## Evidence

| Check | Result |
| --- | --- |
| Source tree | `302534b89c530d8d816c377f66583b3a2dc881f6`. The only Rust diff from Stage 526 changes query diagnostics to use the existing string and Bool checks. |
| Kernel | Eleven theorem roots replayed in a fresh default Lean kernel. Proofs reject a translation that swaps the difference operands and one that ignores the Bool verdict. The kernel also rejects a substituted theorem proof. |
| Public comparisons | 52 added fixtures for IR 0.6 and 0.8. Both text and wire admission match the integrated release byte for byte, including semantic debug products and exact diagnostics. There are 18 accepted products, 14 unknown entities, 8 predicate type errors, 8 shape or operand-type errors, and 4 unknown fields. |
| Regression | 1,932 previous public comparisons match, for 1,984 total comparisons on this trial. All 31 tests in six existing targeted suites pass. |

The focused Rust extraction runs the compiler's type and borrow checks. The archived translation, scope receipts and source fingerprint tie the proof to the Rust trial. Primitive premises cover the entity-map lookup, strings, slice access, encoder and predicate execution. The focused run is not whole-release proof or deployment qualification.

The published p95 ≤ 65 ms target remains the release gate for the frozen durable workload on the intended deployment. The five existing ext4 guest results still belong to the integrated release, not to this trial. Continue closing the reached predicate checker, query folds, remaining expression forms, and whole-release obligations. [Evidence index](evidence/query-admission528/archive-index.json) · [Integrated release measurements](status-262-integrated-projection-release-validation.md)
