# Semantic, publication and observation contracts

Design contract for [the architecture decision](README.md), not a completed
implementation or amendment of036. Names below are illustrative types; no
unchecked Lean declaration or nonexistent native theorem is being reported.

## 1. One meaning, separately justified representations

Let `D_M(S,r,c)` be the independently specified exact Core decision for complete
admitted module/profile `M`, state `S`, request `r` and captured context `c`.
It includes decode/binding/validation phases where applicable, first error or
refusal, simultaneous effects, ordered command occurrences and normative
observation meaning. `Valid_M(S)` is the named state property. `J_M(S,V)` says
every retained view is exactly its declared function of the state and context.

These are distinct obligations:

```text
Initial acceptance -> Represent(native_basis, M,S,H) and Valid_M(S) and J_M(S,V)

Represent(...) and J_M(S,V) and InputsRel(native_input,r,c)
  -> OutcomeRel(actual_native_Kernel_step(...), D_M(S,r,c))
     and exact provisional effect and exact updated views

exact provisional decision and matching actual exact-parent acceptance
  -> established child basis at the accepted child history coordinate
```

The first two implications do not assert that publication happened. The third
requires an actual storage Adapter refinement. No premise may assume the desired
projection, observation equality, successful later check or safe child.
Representations preserve absence, ownership, ever-used identities, full relevant
metadata and the distinction between state content, entity revision and history.

Safety induction additionally needs a genuinely checked preservation theorem for
the complete permitted operation inventory, valid initial state, guards and
actual coverage. New Kernel semantics must be related to the Safety model before
importing its theorem. Correctness of one `finish` implementation is not a proof
for the other actions or the whole language.

Within a certified profile the Kernel has a complete reference path, including
failures. Reuse laws cover membership predicates, empty queries, new members,
incoming references and earlier failures, not just previously read row IDs.
Unknown dependencies select that reference path. Index access, persistent update,
copying and required returned bytes have physical costs even with local semantics.

Outside the profile, dispatch preserves the existing legacy behavior with its
complete inputs and labels its existing assurance scope. `UseLegacy` is an
internal route choice, never a fabricated Core refusal. An unproved legacy step
cannot silently advance a Kernel-certified prefix or restore its private basis.
Broader certification requires a complete additional profile and its proofs.

## 2. Subjects and the common caller

Keep these distinct:

| Subject | Bound information |
| --- | --- |
| Semantic subject | Complete module/schema/policies, admitted semantic profile and metadata affecting normative results. |
| Execution input | Exact request, bindings, host-captured context and metadata, including material needed to reproduce refusals. |
| History coordinate | Independently accepted origin/lineage, exact parent head and position, with an explicit history-domain tag. |
| Assurance context | Kernel/source proof release, verifier/model configuration, program evidence, authority and trust premises. |

Proof bytes, cache layout, query plan and physical file paths are not semantic
event identity. Relevant semantic metadata cannot be dropped to obtain a smaller
subject. Changing policies, source proof context or authority invalidates the
affected assurance even when live state content is equal.

The common caller uses a genuinely admitted immutable program and one session:

```text
program = Admission.admit(exact_subject, actual_program_evidence)
session = Session.open(program, repository, independently_expected_origin_and_head,
                       declared_assurance_and_completion_contract)
reply = session.apply(request, captured_context)
```

The Interface includes establishment costs and the contract selected at session
creation. A caller cannot submit a checked flag, choose affected rules or import
executable authority. Program admission is reusable only for the identical subject
and still-applicable verification/authorization context; process restart is not
permission to deserialize a private capability.
An admitted program is typed semantic data, not a producer-supplied executable
callback. Newly generated native code requires its own established refinement;
the fixed Kernel release proof does not admit it automatically.

## 3. Session and publication protocol

The Session owns the storage handle, writer/lease authority, basis and staged
candidate. The Kernel owns semantic state and derived-view meaning. Neither the
caller nor a cache independently installs a delta.

| State/event | Required behavior |
| --- | --- |
| Establish | Verify exact program and incoming state/history under the selected origin arrangement; then construct private continuation. |
| Prepare | Consume or suspend the usable parent basis; produce an exact decision and provisional delta. Staging is not acceptance. |
| Semantic refusal/error/read | Preserve the applicable Core outcome and phase ordering; do not append a committed transition. Retain the parent only if its premises still hold. |
| Outside-profile legacy route | Report the legacy route and its assurance scope, with unchanged original inputs/outcome. Do not publish it as a Kernel-certified compact step. Suspend affected certified continuation; a newly validated current state starts only a new segment unless the historical gap is separately justified. |
| Matching acceptance | Confirm exact parent, complete proposed content and actual accepted head; install the child and view updates once. |
| Known no publication | Retain/re-establish only the parent facts justified by the actual failure and writer contract. |
| Conflict, changed writer or lost acknowledgement | Quarantine affected continuation. Reconcile exact event/parent/content through the authoritative store before retry or promotion. |
| Commit confirmed, delivery fails | Report committed-but-undelivered, retaining the confirmed head/result. Do not imply rollback or delivered success. Reconcile caller delivery/idempotency before dependent retry as required. |
| Restart/lost state | Re-establish through replay or explicitly justified retained storage. A serialized success flag supplies no authority. |
| Migration/policy change | Validate incoming state, exact transition/activation and new subject; rebuild affected views. Global safety across policies needs explicit implication into the same global property. |

A supplied receipt is not evidence that a commit occurred. The actual receipt
normalizer and storage Adapter must implement the publication contract. Replacing
pointer/epoch identity with a number requires a source refinement, not a rename.
All writers must be mediated or detected; mathematical certification cannot stop
a host with a bypass handle.

For a durable repository, state/version changes, history/event, support ownership,
result/idempotency and ordered outbox must publish atomically at the exact parent.
Required staged blobs must cross the named durability barrier before a referencing
commit becomes durable. Precommit orphan blobs may be collected; published support
may not. Memory acceptance establishes no crash-durability claim. The initial
Absent-to-Complete publication needs its own corresponding law.

Retries reconcile the same expected parent and event/content. Two equal requests
at successive parents are not the same transition. Command occurrences remain
ordered by `(event, index)`; equal command payloads do not collapse. Publication
of an outbox does not prove that an external command was physically delivered.

## 4. Completion contracts and compatibility changes

These profiles must never be substituted for each other silently:

| Contract | Success boundary | Compatibility status |
| --- | --- | --- |
| `LegacySync` | All eight original observations, applicable legacy identities, required bytes and declared delivery protocol. | Existing contract retained. Native equivalence and all036 gates remain required wherever claimed. |
| Proposed `CompactNext` | Exact semantic result and required returned values/commands, versioned compact record, retained reconstruction support, actual declared publication and delivery. | New endpoint, evidence/identity and completion contract; not activated by this decision. |
| Full audit | Complete normative observation materialization for independently expected event/profile, or explicit missing/corrupt/divergent/unsupported failure. | Same semantic meaning requires a proved denotation relation; universal legacy-native equality is an additional bridge. |

The compact profile may defer large explanatory observations, not a value the
user actually requested as a declared read result or a command payload needed
for execution. Required output size and nonlocal rules can still force large
work. Compact success is semantically final under its declared assurance and
publication contract, not033's synchronously compressed cryptographic certificate.
A recipient requiring that stronger certificate must wait for its own condition.

Proposed compact records bind a version, semantic subject, compact parent/event
position, canonical references for exact semantic inputs, semantic outcome, delta,
ordered commands and reconstruction recipe. Use a separate canonical identity domain. Reuse an
existing reviewed hash primitive where appropriate; this decision selects no new
authenticated tree, curve or proof backend.

Important identity constraints:

* Do not include an uncomputed legacy child history/hash as a compact field and
  then claim legacy construction was removed from the path.
* A state recipe reference is not the legacy MuHash content StateId. If a legacy
  content identity is needed synchronously, compute it correctly and charge it.
  Otherwise its deferred status and distinct type are explicit.
* Event identity excludes its own identifier, proof encoding, cache/index layout,
  physical support packaging and transport paths. Its logical input references
  and recipe are canonical for the semantic profile. A separate publication/
  assurance manifest binds the actual available support graph to that event;
  repacking or changing a valid proof must not change the semantic event.
  Command occurrence IDs derived from `(event,index)` are added afterward, avoiding
  self-hashing cycles. Equal state at different events remains different history.
* Operations whose meaning requires a deferred legacy identity must compute that
  dependency or remain outside this compact profile. A new format cannot make a
  semantic dependency disappear.

The permitted identity dependency direction is explicit (type names provisional):

```text
SemanticInputRef     = H(input_domain, canonical logical input content)
EventId             = H(event_domain, parent, semantic_subject, SemanticInputRefs,
                        semantic outcome/delta/ordered command payloads,
                        logical observation interpretation version)
AssuranceManifestId = H(manifest_domain, EventId, available support objects,
                        assurance/proof/source context)
CommandOccurrenceId = (EventId, command_index)
StateRecipeRef      = (origin_reference, EventId)  // history recipe, not content ID
```

Canonical logical input content is independent of compression/chunking. The event
preimage excludes its own manifest, proof/packaging identities and derived command
occurrence IDs, derived child StateRecipeRef and after-history coordinates,
including indirect dependencies on them. Fixed observation-frame rules inject
these coordinates after EventId is computed; they are not inputs to their own
hash. An implementation/query
plan or reconstruction algorithm version belongs in the manifest; only a version
that changes the logical observation interpretation belongs in EventId. A new
manifest may preserve EventId while requiring fresh verification/authorization.

The proposed compact repository reads and compares a small exact head tuple
(lineage, position, EventId and semantic subject), rather than copying and hashing
the full last legacy report to check the parent. Derived recipe coordinates and
availability/assurance metadata have explicit corresponding relations. This is a
new repository contract; it does not change the existing Backend's head/record law.

Retain an immutable origin/basis, exact program/policy segments, requests, captured
contexts, metadata, semantic deltas/results and recipe/codec versions. References
form an acyclic content-bound DAG; transport locations are separate. Support
availability and retention are part of successful publication, not a best-effort
future cache. Large input retention, reconstruction, audit, export and GC costs
remain measured lifecycle work.

Under the promised retention/backend and resource premises, every accepted
compact event must have available support and successful, complete reconstruction.
Correct-result-or-error alone is insufficient: an always-missing implementation
fails this contract. Missing/corrupt support within those premises is a contract
violation that must be detected, not an alternative successful audit. Retain the
historical codec/interpretation implementation or a proved equivalent replacement.
Recommend no pruning of semantic replay inputs while the store advertises
independent whole-prefix replay. Derived views and materialized reports may be
discarded when the retained inputs still establish the promised reconstruction.
A trusted checkpoint changes the prefix trust arrangement; it does not silently
preserve independent replay of discarded history.

Noncommitted refusals, errors and reads have a separate audit subject. LegacySync
keeps its original invocation artifacts. Proposed CompactNext returns a retained
noncommitted receipt, bound to the captured parent, subject, canonical inputs and
semantic outcome under a separate `InvocationReceiptId` domain. It creates no
child EventId or history position. Equal receipt content may share an identity;
that is not a count of physical attempts. Its promised audit lifetime and actual
publication/delivery status are explicit. If promised support cannot be retained,
the endpoint cannot report successful compact delivery with that audit promise.
Committed-prefix correctness does not establish that every attempted request,
read, refusal, transport error or failed delivery was logged. Complete attempt
coverage, if required, needs its own host observation/authority contract.

Reconstruction must use historical captured context, not today's clock, policy or
state. A preservation-derived validity claim is labeled as such. A validator run
during audit is labeled `audit_replay`; it must not masquerade as an original
direct check. Exact legacy-native artifacts can be claimed for an actually checked
prefix by replay/comparison, or generally after the legacy bridge is proved.
Running the old replayer alone does not prove that its result equals the new
Kernel's accepted result. Any mismatch is explicit, never repaired by relabeling.

## 5. Whole-history assurance

Correct history remains a requirement. Who establishes it, with which evidence
and at what lifecycle point is part of the contract:

| Arrangement | Establishment and continuation | Additional premises/cost |
| --- | --- | --- |
| Controlled resident execution | Accepted origin, program preservation, exact actual steps and complete writer mediation support the named segment. | Host/deployment enforcement is explicit; no proof against a dishonest host. |
| Independent replay | Independently expected origin/end/subjects; check every supplied edge using the same admitted semantics, then retain private continuation. | Onboarding is proportional to required history/semantic work and bytes; no constant-time claim. |
| Trusted checkpoint | Accept a specifically authorized checkpoint and verify the suffix. | Delegates the prefix claim to that authority; not independent whole-prefix proof. |
| Succinct prefix proof | Separately checked proof for actual initialization, all edges and expected endpoint. | Additional source/circuit/crypto/finality obligations;033 feasibility remains unestablished. |

Recommend resident execution plus independent replay as the first future
arrangement, without claiming equivalence to the stronger033 comparator.
The independent recipient selects its accepted verifier release, expected
subjects and origin/end conditions independently of the producer packet. It
does not run a producer-supplied verifier or accept the producer's chosen
expected result as its own anchor.

Freeze these separate acceptance predicates in the future profile:

* **Compact replay:** verify canonical input content references and event IDs,
  exact parent/position adjacency, subject/profile/policy boundaries, and equality
  of recomputed semantic outcomes, deltas and ordered command occurrences to the
  supplied records. Bind the result to the independently expected endpoint and
  accepted verifier release. Merely finding valid resulting states is insufficient.
* **Normative audit:** reconstruct the complete frozen field/phase inventory from
  historical inputs, with the declared observation meaning and honest provenance.
  Under promised support premises it must succeed, not just reject corrupt data.
* **Legacy-native audit:** additionally close the legacy-native bridge or perform
  the declared scoped original replay/comparison of every required original field
  and identity. State the checked scope; a normative audit is not this stronger claim.

Verify the separate assurance manifest's event/source/model/evidence bindings and
applicable authority independently. Unchanged EventId does not preserve the
authorization or proof validity of a changed manifest automatically.

A current valid state does not prove its past. A valid supplied branch does not
prove the independently expected branch, deployment coverage or authoritative
latest head. Those require independent anchors, complete mutation coverage and
the actual concurrency/authority protocol. An adopted current-state origin can
start a new segment; it cannot retrospectively certify unknown earlier history.

Across policy segments, preserve exact adjacency and module/profile identities.
To claim one global safety property, prove each segment's property implies it.
Availability, physical command effects and durable/latest-head authority remain
separate claims even when every supplied semantic transition is proved correct.
