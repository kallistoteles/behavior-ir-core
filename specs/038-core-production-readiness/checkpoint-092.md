# Iterator construction and private library model092

**Core remains unready:15 tasks complete,37 open.** Native954/quality022 are unchanged. This increment identifies the construction/dispatch boundary left by091 and validates a private candidate for the actual verification library. It does not adopt a new library or translator, prove the Rust constructor, or improve runtime latency.

## Native construction and existing translator

Six native tests pass. They check lazy construction, first-item/order preservation, callback state, empty iteration, slices and an explicit overridden `Iterator::map`. The override panics at construction; a generic caller really dispatches to it. Therefore a model of generic calls cannot always substitute the standard constructor.

A compiled Rust mutation that consumes an item before constructing the adapter fails the first-item and order tests with exit101. Missing-helper compilation fails with E0425. The helper design already existed before that compile control; it is not evidence of chronological test-first implementation.

Complete native/analysis `iterator.rs` sources were acquired at their pinned compiler commits and checked against Git blob identities. The actual default `map` method bodies are byte-identical; the complete files are not claimed identical. The body constructs `Map::new(self,f)`.

| Actual acquisition | Retained functions | Charon | Aeneas |
| --- | ---: | ---: | ---: |
| Generic caller, opaque default |23|0|2|
| Generic caller, actual default acquired |23|0|2|
| Local concrete iterator, actual default acquired |25|0|2|
| Slice iterator, actual default acquired |24|0|2|

All four fail because the pinned builtin `Iterator` model lacks the `map` method field. The latter three retain the actual default body as Structured. Acquiring its body does not repair the missing trait interface. No assertion, exclusion, opacity or strictness check was bypassed.

## Private candidate and checked scope

The actual pinned `Aeneas/Std/Core/Iter.lean` source is copied privately and changed in four places: move the existing Map type before Iterator, define the exact constructor default, add an arbitrary dispatch field with that default, and register the provided trait-default function. The original source, SDK, compiled library and translator remain unchanged.

The candidate retains independent carrier/item universes. Its new map field quantifies callback state/output at the carrier universe. MC01–MC03 use Type0, so that domain is preserved. General universe-polymorphic interface/ABI refinement is not established.

The complete candidate module compiles. Three independently frozen model equations pass expected-type/axiom checks and fresh default-kernel replay over **2,250 selected declarations**:

- The standard default stores the iterator and callback fields.
- An instance using that default preserves both inputs during construction.
- An explicit panic override remains observable through dispatch.

The same kernel rejects an invalid exported proof. A model-source mutation that forces default construction fails the unchanged override equation. Only propext, Classical.choice and Quot.sound are allowed foundations. Not every imported SDK constant is rechecked.

Registry comparison finds exactly one changed trait descriptor (adding map) and one new default-function descriptor; all other descriptor lines match. This compares the imported Core.Iter dependencies, not the complete Aeneas registry or executable.

The fresh candidate contributes six runtime files: ilean, ir, ir.sig, olean, olean.private and olean.server. Seven copied Lake hashes/build traces are excluded from the new explicit3,593-file proof context. The original3,600-file pinned inventory remains separately preserved. This is a staged module replacement, not a complete library rebuild.

Complete public sources/IR/compiler/control/audit/kernel logs are indexed by [the assessment](evidence/stdmap092-assessment.json). Full selected and invalid-proof exports remain complete and pinned at the private paths recorded there. Neither complete public exports nor native correspondence are claimed.

## Failed attempts retained

| Attempt | Actual result |
| --- | --- |
| Model red001 | Capture helper refuses inconsistent8MiB file/32MiB read limits before Lean. |
| Model red002 preparation | Prospective Data-floor refusal; no Native job and no context reuse. |
| Model red003 | Intended missing-field compiler failure observed; enclosing control run closes0 before candidate implementation. |
| Green001/002 | Thread-creation abort during registry printing, before candidate compilation. |
| Green003 preparation | Prospective Data-floor refusal; no Native job/context reuse. |
| Green004 | Incomplete first namespace root shadows the pinned Cmp dependency. |
| Green005 | Thread-creation abort after dependency staging was repaired. |
| Green006 | Canonical explicit stack setting permits typechecking; ambiguous field universes are rejected. |
| Green007 | Candidate compiles; interpreted standalone exporter lacks its private native initializer. |
| Green008 | Candidate and public metadata printer succeed; staging incorrectly expects a Lake hash as compiler output. |
| Green009 | Candidate compilation, registry comparison, three model-root checks and both rejection controls complete; closed0/source unchanged. |

The final invocation uses the existing proof checker's explicit128MiB thread-stack setting within the unchanged8GiB address-space cap. Failures are not relabeled as passes. The old and corrected controller/model bytes are retained.

## Resources, review and next integration boundary

Phase64 adds7,200seconds of cumulative eligibility to482,400seconds. Original goal/monotonic/boot/repair identity and physical/per-run bounds are preserved. An actual missing-selector red precedes six fresh green controls and the exact three-selector change. No clock or budget resets.

Qualified closed published capture copies and supervisor snapshots retain complete bytes, metadata and explicit restoration paths. Restore original raw files before historical consumers. A retirement controller using expired phase63 was refused before inventory/unlink; its fresh phase64 successor completes. Protected parameter/MIR/predecessor artifacts, cleanup126 archives and the protected library pair are not reclamation targets. Existing Native quality/source evidence remains intact.

Independent Spec/Standards reviews retain the ConstitutionIII whole-orchestration/helper unit and test-first qualification gap. The narrower actual Lean model test fails before the private model implementation. Recording the broader gap does not waive it.

Next integration requires a complete compatible library/registry/tool build, source-bound native constructor translation and the relevant dictionary/representation/alias/Universe/compiler/heap relations. Other missing Iterator methods and associated-type constraints, complete P1–P8, full language/action coverage, authority/Session, observations/identities, storage/recovery/deployment, lifecycle/performance and independent release remain open.

The latest complete large-cell endpoint remains164.937/197.334ms and157.935/185.229ms p50/p95, missing50/100ms. No production deployment, main merge, new trust/finality contract or runtime integration is performed.


## Publication retry

The first prepared publication did not produce a staged receipt. Its old tool handle is missing; the original terminal exit/output was not recovered. Retained private output is683,899 pack bytes plus4,880 index bytes, exceeding that attempt's512KiB guard. Source, plan, private objects and pack remain retained. This is a diagnosed publication boundary, not a Core execution result.

A separate retry uses a768KiB combined pack/index allowance and forecasts that complete allowance plus filesystem rounding, measured tree objects and commit/ref reserve before shared writes. The old512KiB helper remains unchanged. Overall physical limits and the Data floor remain unchanged. The retry reuses only the seed-identical, unstaged private index; prepare checks its digest, empty cached diff and absent prior staging receipt. The original controller/plan, actual checkout HEAD and full real staging index remain protected.

An actual missing-module red precedes ten passing helper controls, including exact-bound acceptance and oversized/malformed pack rejection, changed-seed/staged rejection, checkout preservation and remote-race refusal. These are predicate-level controls; whole prepare/stage/commit/push orchestration and test-review chronology remain unqualified. Independent Spec and Standards reviewers found no new concrete issue; the retained ConstitutionIII gap remains.

Eight additional closed published subject-manifest checkout copies (595,992 bytes) were evacuated only after complete private preservation, exact published-blob comparison, corruption rejection and restoration metadata. Their published blobs remain retained. A previously closed private090 snapshot index is separately preserved as complete opaque gzip with metadata; it must be restored before historical consumers and its payload must never be published or parsed. The current snapshot/real index are not reclamation targets. See evidence/publication092-retry.json and the closed-reading-copies092003 restoration record. No speedup, production completion or broader semantic acceptance follows from publication.
