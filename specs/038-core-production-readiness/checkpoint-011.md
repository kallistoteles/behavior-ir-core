# Checkpoint011 — complete typed representation uniqueness

The independent value model now proves that a complete erased value has at most one well-typed interpretation at the same type and declaration context. The mutual proof covers nested entities, complete field lists and present/absent options, alongside primitives, enum/nominal descriptors, typed IDs and exact units. Equal untyped strings alone do not establish equal semantic values. There is no assumed hash injectivity.

Five new universal laws extend the previous46 roots to51: value erasure uniqueness, field erasure uniqueness, functional representation, entity schema declaration and head-field type agreement. All51 expected types and allowed axioms were audited independently; a fresh default Lean kernel checked2604 transitive declarations. An actual invalid proof term was rejected. A benign representation-source comment changed the source hash and passed the same complete fresh check. The original49-root intermediate proof is retained with its exact earlier source snapshots.

Three semantic mutants fail their named laws: unchecked entity schema, unchecked field type and unbound representation type. Replacing the new theorem with True fails the expected-type audit; adding an axiom with the desired result fails the axiom audit. Permitted transitive axioms remain Classical.choice, Quot.sound and propext.

All eight attempt receipts and native after-source checks are retained, including artifact-quota stops before Lean and a control-detector diagnostic-format failure. The latter was corrected and rerun; it was not counted as a successful control. The final combined run exited0 with closed descendants and unchanged native sources. [Machine evidence](evidence/value-representation-001.json) binds the proofs, losslessly compressed exports, exact source snapshots, controls and receipts.

Only the independent model/controller changed. Current runtime source is still covered by canonical010: all13 stages and1928 Rust test pass occurrences. This increment does not establish native Rust/JSON correspondence, arbitrary-raw-data existence, complete generic execution/admission/errors, P1–P8 or endpoint latency. T007 and production readiness remain open.

Storage: closed identical evidence recorder copies were hardlinked and older incomplete canonical receipts were losslessly compressed, reclaiming5923339 duplicate bytes. Original payload hashes, decompression checks and closed-job qualification are retained in the cleanup manifests and ARCHIVE.md. No resource cap or historical proof parameter artifact changed.
