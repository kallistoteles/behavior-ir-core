# Core architecture: one semantic kernel, explicit assurance

**Decision completed, 29 November 2026. Implementation and proofs are not built
by this decision.** Retain verified incremental state, but make the small semantic
Kernel Module the actual execution/proof seam. A Session Module owns authority,
commit and continuation. Admission and observation/storage Adapters have separate
actual-source proof obligations that must compose before end-to-end claims.

In plain words: prove what a Core step means once, execute that same small code,
and keep the knowledge needed for the next step. Keep slow program establishment,
full report production and history onboarding visible as separate operations.
None of these separations allows an unchecked result, missing history, or an
unproved Adapter to acquire authority.

This is a new architecture direction rather than another index refactor. The
previous175-line kernel maintained views while original Core still owned
evaluation and large legacy artifacts. The proposed Kernel owns exact semantic
decisions for its admitted profile. The legacy implementation remains available
under its existing contract; no legacy record is reinterpreted as a new record.

## Selected shape

```mermaid
flowchart LR
    P[Exact program and policies] --> A[Admission: real program checking]
    A --> S[Session: private basis and publication protocol]
    I[Request and captured context] --> S
    S --> K[Kernel: typed exact semantics and maintained views]
    K --> D[Decision and provisional delta]
    D --> S
    S --> R[Repository Adapter: exact-parent acceptance]
    R --> S
    S --> O[Observation Adapter: declared completion contract]
    O --> C[Caller]
    R --> H[Retained history and support]
    H --> V[Independent replay using the same Kernel semantics]
    H --> U[Audit materialization]
```

These are responsibilities, not a plugin framework or a demand for separate
processes. Ordinary callers establish a session and call `apply`; they do not
manage views, proofs, query witnesses or cryptographic parameters.

The mathematical work has different lifecycles:

| Work | When its result may be reused |
| --- | --- |
| Kernel source proof | Per exact implementation/profile release, after genuine independent checking. Normal requests run the proved code; they do not construct a new source proof. |
| Program preservation proof/check | Per exact admitted module/policies and still-applicable assurance context. |
| State/history establishment | Per accepted origin, recovery or changed subject; not silently renewed from a flag. |
| Exact decision and view maintenance | Every actual request, using the established basis and proved laws. |
| Succinct prefix certificate | Only when a separately selected recipient/finality contract requires it. |

This avoids treating every operation as a fresh compiler/formal-checking job.
It does not prove that an untrusted host ran the approved code: that requires
the stated deployment premise or independently checked history.

| Module | Interface responsibility | Implementation hidden behind its seam |
| --- | --- | --- |
| Admission | `admit(exact_subject, evidence)` | Program/policy coverage, genuine checker execution and release binding. |
| Kernel | `initialize`, `step` | Typed evaluation, exact errors, simultaneous effects, complete dependency coverage, reference execution and proved reuse. |
| Session | `open`, then `apply(request, captured_context)` | Private basis, staging, publication, reconciliation, invalidation and declared delivery. |
| Evidence | `materialize` and `verify_prefix` | Retained inputs, reconstruction, independently expected anchors and replay. It reuses Kernel semantics, not a second interpreter. |

The Kernel is pure in-process computation. Storage has concrete memory and future
durable Adapter contracts with different guarantees. Existing Backend semantics
remain authoritative for the legacy route. A new compact repository would have
its own versioned contract, not an unchecked cast to the existing Backend.

## What is selected and what is deferred

1. **One runtime semantic owner.** Write the executed Kernel in a deliberately
   proof-compatible subset of stable Rust. Extract those actual bodies into the
   prover and prove them against an independently defined admitted Core relation.
   A handwritten mathematical interpreter beside an unconnected Rust algorithm
   is insufficient. Tool support for the proposed source is a gate, not a fact.
2. **Compositional native proof.** Prove the small actual Kernel, normalization,
   session protocol and concrete Adapters separately, then compose them. A whole
   benchmark CLI is not the semantic Interface. Every semantically relevant call
   remains in a named obligation; excluding harness code is not permission to
   exclude publication, error or observation behavior.
3. **Direct execution first.** Do not initially build a general witness grammar,
   untrusted optimizer protocol, custom VM or new proof backend. The measured
   semantic part was already small relative to the complete operation. A later
   producer/checker seam must earn its cost with a real consumer need.
4. **Complete reference execution inside each certified profile.** A fast path
   falls back to the Kernel's proved reference path for that profile. Calling
   unproved legacy execution does not extend a Kernel-certified prefix. Requests
   outside a certified profile retain an explicitly separate legacy route and
   assurance scope; they are not invented semantic refusals.
5. **Keep observation contracts distinct.** Preserve `LegacySync` unchanged.
   Recommend a separately versioned compact completion contract for a future Core
   profile, with complete semantic observations available by proved audit
   materialization. Its new identities, completion timing and provenance must be
   explicit. This document does not activate that product contract.
6. **History correctness without mandatory succinct proof.** Recommend replay
   from an independently accepted origin for a fresh independent recipient, and
   checked continuation for a resident recipient. Trusted checkpoints and
   replay-free cryptographic proof are separate assurance arrangements. This
   changes no requirement of033 or036 retrospectively.

## The essential distinction in the proof target

There are two different compatibility statements:

* The actual new Kernel implements admitted Core semantics, including its complete
  domains, phase/error order, effects and ordered commands.
* The new implementation produces exactly every observation and applicable byte
  identity of the existing native Rust implementation.

The second does not follow from the first while the old implementation's relation
to the same specification is unproved. The new version may be proved correct to
the authoritative semantics without claiming universal legacy-native equivalence.
Any drop-in or exact legacy claim still needs that bridge. Differential tests and
actual per-prefix replay comparisons establish only their explicitly checked scope.

This is an explicit claim distinction, not a way to rename an unproved036 result.
The existing036 B01–B10 relation, full observation requirements, quality gate and
completion predicate remain unchanged. Product adoption of a new profile is a
separate decision and migration gate.

## Why this direction

The checkpoint showed local semantic reuse and exact exercised outputs, but about
898 ms for one256-object GV transition and1.91 s for its two-operation cycle.
One recorded semantic interval was20.85 ms. Full observations, identity/commit
work and delivery remained large. The worker proof inventory had956 functions,
498 opaque/absent bodies and78 unresolved calls; translation reported failures
on required Views/session paths before a memory-floor stop.

These results motivate a clearer semantic/protocol seam and a different completion
contract proposal. They do not prove a universal latency lower bound, that a new
backend is needed, or that full legacy output cannot be implemented faster.
The decision promises no measured millisecond result.

## Required reading and next execution

* [Contracts](contracts.md): subjects, exactness, commit/delivery, history, compact
  identity and retained-data rules, including every proposed compatibility change.
* [Proof plan](proof-plan.md): source theorem families, trusted base, actual Adapter
  refinements and bounded stop gates before any broader rebuild.
* [Evidence and alternatives](evidence-and-alternatives.md): why this differs from
  the earlier design, and why the other interfaces were not selected initially.

The architecture decision is complete. The next implementation must use a new
prospective Spec Kit feature/plan with its own explicit scope and investment limits.
No runtime build, data migration, new cryptographic backend or acceptance-waiver
work is authorized or claimed by this document.
