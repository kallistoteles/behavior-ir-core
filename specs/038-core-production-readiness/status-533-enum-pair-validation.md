# Stage 533 — Complete migration pair validation

The emitted pair validator scans wire pairs in order. Within a pair, it checks the source label, then the target label, then whether that source label was already mapped. Upon acceptance the native offset table has exactly one entry for each input pair and points to that pair's original index. A successful strict map emits the mapped labels in source declaration order. A successful total map covers every declared source label and emits the same order. Totality failures list missing labels in declaration order.

The proof combines the offset scan, both output loops, totality checking and diagnostic text with the ordinary expression dispatcher. The admitted expression preserves the original operand and the source's optionality. Stage 532 checks its identity framing over the same emitted pair order. The composed proof uses explicit contracts for reached operand and target resolution, native collection and string operations, and the encoder. [Enum admission and identity](status-532-enum-mapping-admission.md)

| Validation | Result |
| --- | --- |
| Exact trial | Tree `eb1421916cc5365c5dabcb716f21ece93a1a2cf7`. Four pair-validation and coverage diagnostics reuse the existing text assembler. |
| Source binding | Three new emitted definitions are bound and nine shared definitions match the earlier extraction. The enclosing enum method and the two expression dispatcher routes retain the same Rust bodies. |
| Lean | Six theorem roots pass fresh default kernel replay under the existing axiom inventory. The kernel rejects a substituted dispatch proof. The exact scan proof rejects emissions that check source membership against the target or store zero for every input offset. |
| Native comparison | Two different compiled binaries produce byte-identical complete observations for all 1,036 migration cases. The trial also matches 1,954 prior admission cases and passes 53 tests across eight existing suites. |

Scalar and grid literal decoding, general cycle-search completeness, whole-release correspondence and qualification in the intended storage and deployment configuration remain open. The integrated guest ext4 measurements satisfy **p95 ≤ 65 ms** in all five frozen cells. [Evidence index](evidence/enum-pair-validation533/archive-index.json) · [Integrated release measurements](status-262-integrated-projection-release-validation.md)
