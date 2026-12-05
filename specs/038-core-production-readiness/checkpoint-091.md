# Actual standard-library Map step091

Core is not production ready. Native954/quality022 and the complete 15-complete/37-open task ledger remain unchanged. This increment addresses part of T007/T012/T039/T052; it closes no whole-product requirement and makes no latency claim.

The pinned extractor/backend can translate the actual standard Map step when its exact method body and two-field type are acquired together. No Core runtime rewrite, hand-written replacement of the standard implementation, backend/IR patch, assertion bypass, opacity or exclusion change was used.

## Source and acquisition

The complete native Rust1.98.1 map.rs (commit48a229ceaefd4985c50990b14116b6d856af0985) and analysis Rust1.100.0-nightly map.rs (commit923c95cdf5ba65cea505aa2ea829f578e1506ed8) are both6,425bytes and byte-identical. Their next body is self.iter.next().map(&mut self.f). The public source transport includes both complete files and the MIT license.

Twelve finite native tests exercise empty/non-fused iterators, callback counts/state/order, Result errors as items, owned multibyte values, duplicates, next_back interaction, unit/None items and advancement on None. Correct Rust passes; an actually compiled caller that consumes a step and returns None fails with101. These tests use shared Rc/Cell/RefCell state, which is not a proof of its representation in the Lean model.

The acquisition sequence matters:
- Opaque external next translates but emits an external axiom template: no correspondence acceptance.
- Including the whole adapter module acquires next and Map, but translation fails on unrelated try_fold.
- Including only the exact next method acquires its body while leaving Map opaque; field projection fails.
- Including the exact next method and Map type acquires fields iter/f and succeeds under unchanged strict checks. Both ordinary and ExceptTypes variants retain23 function declarations, translate two definitions and emit no external template.

A full unknown-external inventory attempt fails inside the backend tuple-name printer. Its zero counts are incomplete printer output, not proof of no externals.

## Declared proof and controls

The independent contract sequences the modeled iterator before the callback, keeps callback state on None, updates both states on Some and preserves modeled failures/divergence. Eight universally quantified Type0 equations cover the actual emitted method and caller. No hypothesis assumes the desired output. The general equation also preserves callback divergence.

Fresh checking of the original declared subject passes all eight expected theorem types, the foundation-axiom audit, exported selected dependencies and a new default-kernel process.723 selected declarations are rechecked; the invalid proof is rejected. This does not recheck every imported SDK constant.

A fresh benign Rust caller using qualified Iterator::next passes the same eight frozen roots and723 selected declarations. An actual wrong Rust caller that consumes the step and returns None extracts/translates successfully, then fails the unchanged wrapper_exact theorem. Their retained declaration counts are23 and24 respectively. A weakened final theorem compiles but fails the expected-type audit; an injected axiom compiles but fails the transitive-axiom audit. Both valid proof subjects independently reject an invalid exported proof. Their complete4,361,107-byte exports are byte-identical and retained privately; exact sources, expectations, audits and kernel logs are public.

The first control harness failed before Lean because it supplied a shared imported-library root. The correction creates3600 verified hardlinks under each fresh case's required local root; no verifier check changed. A subsequent launcher attempt had a mistyped executable path and closed as SpawnError before any worker ran. Its prepared case directories were verified untouched before the correctly launched fresh job003. Both failures retain their original status.

The first proof attempt compiled generated Types/Funs but failed two rfl proofs because pattern matches and projection expressions were not definitionally equal. Explicit pair/option cases corrected the proofs without changing theorem statements. That failed attempt remains failed. A second preparation was refused prospectively by the cache limit before any Native job.

The generic replay verifier built in the first attempt is119,778,536bytes, exceeding the32MiB forecast. This underestimate is retained; the original global caps were not crossed. Reuse now validates the complete binary, source/C-source, compiler, SDK identity, successful build records and producer closure. The producer's proof failure is not promoted to success. Every proof runs in a new process and default kernel; module compilation/type/axiom/export/wrong-proof checks are byte-identical to the immutable downstream checker block. Non-literal replay modes are explicitly refused. Build-window timestamps are provenance metadata, not a compiler-correctness theorem, and the SDK archive hash is inherited provenance rather than a new full-SDK archive rehash.

## Boundaries still open

The generated proof uses imported Map representation and Iterator/FnMut dictionaries. Concrete Rust dictionary selection, heap/alias representation, compiler/extractor correctness and the complete source composition remain explicit premises or unestablished relations. The Map constructor/default generic Iterator::map boundary, other missing Iterator models and whole admission090 failure are not closed by this step.

Independent Spec and Standards reviews confirm exact sequencing, unchanged expectations and retained downstream proof checks. Standards retains the ConstitutionIII gap: targeted helper and mutation controls do not establish chronological test-first unit qualification for the complete new orchestration. Frozen controller duplication is an optional maintainability concern; documenting qualification does not waive it.

## Resources and custody

Phase63 extends cumulative eligibility by7,200seconds to475,200seconds while preserving original clocks, repair identity and physical/per-run caps. Its actual selector regression and six fresh green controls are retained.

Qualified closed Native test binaries are retained completely in gzip with original metadata, complete byte comparisons and corrupt-transport rejection before unlink. Batches001–006 retain51 ELF files (376,855,488raw /131,813,042gzip bytes); batches008–010 retain32 more (188,179,784raw /65,623,731gzip bytes). Batch007 was refused before compression or unlink. Restore complete bytes/metadata before historical consumers, or admit a fresh locked rebuild; canonical060 closure is not individual compiler provenance. The first six selection launcher's source was not self-captured before execution, although each mutating batch controller was captured.

Closed published reading copies and supervisor source snapshots are retained in complete private/public transports with explicit restoration maps. Historical raw consumers must restore original paths, bytes and metadata first. Protected parameter artifacts, the protected MIR and predecessor feature file, cleanup126 archives and protected library pair are not reclamation targets. The protected library pair has had bounded integrity reads; no claim of never reading it is made. Native production source and current quality evidence remain unchanged.

## Production implication

This is a source-derived library-step result, not P1 for admission, P1–P8 composition or production acceptance. The full language/action, authority/Session, exact observation/identity, storage/recovery/deployment, lifecycle/performance and independent release requirements remain open. The latest complete large-cell endpoint remains164.937/197.334ms and157.935/185.229ms p50/p95, missing50/100ms. No production deployment, main merge, new trust/finality contract or runtime integration is performed.
