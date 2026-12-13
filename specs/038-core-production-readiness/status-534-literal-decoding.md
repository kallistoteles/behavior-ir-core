# Stage 534 — Literal decoding and fixed-scale bounds

The ordinary expression dispatcher now has a source-bound theorem for literal admission. Type resolution precedes decoding. With a resolved type, Core rejects floating-point JSON before checking whether the type allows literals, decodes the scalar, then checks the grid and range where applicable. A successful result retains the exact value, type, location and expression identity. A failure retains the exact message and position in the diagnostic buffer.

The scalar proof covers primitives, ids, enums, nominal types and options. A failed nested conversion uses the outer type's description. Decimal JSON uses the signed integer projection first, accepts the full unsigned integer domain, and directs strings to the plain-decimal parser. The fixed-grid check uses normalized decimal places and the strict absolute-value bound. An optional nominal retains the current optional-type behavior. The grid predicate applies to a fixed nominal type itself.

| Validation | Result |
| --- | --- |
| Exact trial | Tree `c2a81437f625787a1a4020986b07919d5efe6ead`. The two Rust files assemble diagnostics from the original values and text fragments. Scalar and grid decisions are preserved. |
| Source binding | Ten emitted definitions are bound and fourteen shared definitions match the earlier extraction. Six retained Rust routes are checked against the source already bound by earlier stages. |
| Lean | Eight roots pass fresh default kernel replay. The kernel rejects a substituted dispatch proof. The proofs also reject control variants that skip the floating-point check or use the grid predicate in place of the range predicate. |
| Native | All 91 new literal cases give byte-identical complete admission observations across two distinct compiled builds and both admission entry points. The candidate also matches 1,954 prior admission cases and 1,036 migration cases. All 53 tests across eight existing suites pass. |

The literal matrix contains 36 accepted cases, 41 invalid literals, 10 fixed-grid or range refusals and four forbidden-type refusals. It covers scale 0 and scale 28, positive and negative boundaries, high unsigned integers, non-ASCII digits, and floating-point priority. [Evidence index](evidence/literal-decoding534/archive-index.json)

The proofs use explicit laws for reached type resolution, JSON and decimal representation, and standard string, display and collection operations. In particular, the plain-decimal parser's implementation still needs a proof from bytes through canonical decimal construction. General cycle-search completeness, whole-release correspondence and qualification in the intended storage and deployment configuration remain open. The integrated guest ext4 measurements satisfy **p95 ≤ 65 ms** in all five frozen cells. [Integrated release measurements](status-262-integrated-projection-release-validation.md)
