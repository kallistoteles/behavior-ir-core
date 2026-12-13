# Stage 532 — Migration enum mapping

The emitted enum-map admission method now has an exact result theorem through the ordinary expression dispatcher. It checks migration permission first, then the operand, then the target. It reports the first reached failure and carries the exact diagnostic buffer. On acceptance it keeps the original operand and uses an optional target type precisely when the source type was optional. This theorem uses explicit contracts for reached operand admission, target resolution, pair validation and the expression encoder.

Separate source-bound proofs show that both output loops preserve source declaration order. The total-map coverage loop collects all missing values in the same order. The expression encoder retains the strictness tag, result type, operand digest, pair count and both strings of each ordered pair. These proofs use the stated collection and encoder operations.

| Validation | Result |
| --- | --- |
| Exact trial | Tree `2681cd61dd798dc07764edc73a910433d929a850`. The Rust change reuses the shared text assembler for the enum admission diagnostics. |
| Source binding | Two compiler extractions bind the actual method and nine ordered-mapping definitions. The normal dispatcher and non-operator call site match the Rust used by Stage 531. |
| Lean | A fresh default kernel accepts nine roots under the existing axiom inventory. The replay rejects a substituted dispatch proof. The emitted method with inverted migration permission compiles, and its exact permission proof is rejected. |
| Native | The integrated release and the trial produce identical bytes in 1,036 complete migration observations, covering both declaration orders, both map modes and ordered combinations of pairs. The trial also matches 1,954 prior admission comparisons and passes 53 tests across eight existing suites. |

The migration matrix includes 78 accepted maps, 928 invalid-pair refusals and 30 totality refusals. Applying accepted maps yields 192 successful conversions and 42 transform refusals. Both native observers check the precise diagnostic location and order, the admitted mapping order, module identity and transformed output. [Evidence index](evidence/enum-mapping532/archive-index.json)

The pair-validation loop still needs an end-to-end proof connecting offset-table construction, first invalid-pair selection and exact formatting to the verified coverage and output loops. Whole-release correspondence and qualification in the intended storage and deployment configuration remain open. The integrated guest ext4 measurements still satisfy **p95 ≤ 65 ms** in all five frozen cells. [Integrated release measurements](status-262-integrated-projection-release-validation.md)
