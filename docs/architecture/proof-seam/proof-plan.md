# Proof route and bounded construction order

This [decision](README.md) selects a prospective method. It reports no new proved
native roots. Architecture completion is distinct from implementation completion.

## Source discipline and trusted base

Use one actual stable-Rust Kernel Implementation, called by the real Session.
Keep an independent declarative admitted-Core relation as the specification.
Extract the actual source, not a handwritten shadow algorithm. Initially prefer
owned typed values, explicit enums/checked arithmetic and control flow supported
by the pinned tools; avoid borrowed references, JSON and host effects across the
semantic seam. This is a design restriction to test, not a claim that Aeneas now
supports a particular representation.

An algebraic owned sequence can be a correctness reference, with its full scan
cost exposed. It is not the final indexed implementation or evidence of local
native latency. A production index needs an actual-source representation proof,
exact membership/absence/order/update laws and an honest physical cost account.
Do not move a BTreeMap into an Adapter and assume its semantics proved.

Declare the ordinary trusted base: formal kernel, source/extraction semantics and
its tool correctness assumptions, pinned Rust compiler/runtime, used generic
primitive contracts, applicable cryptographic assumptions, and named backend/OS
contracts. Unverified domain-specific projection, evaluator, observation or
publication equality cannot be included in that base as an ordinary assumption.

Every modeled primitive needs an inventory row containing its actual function
identity/source, complete domain, ownership/effect/error behavior, model relation,
justification and status. Built-in tool support and a foreign-model template are
not automatically an implementation adequacy theorem. Unsupported nodes remain
visible. Ordinary assumptions must not silently absorb a previously failed bridge.

The initial representation review must explicitly cover owned finite collections
and iteration order, UTF-8/ID byte preservation, checked `i64` semantic arithmetic,
`u64` revision/history arithmetic, complete error constructors and every field
carried to observation assembly. Decimal/exact-number operations require their
actual domain/rounding refinement before admission; unbounded mathematical
integers or floating-point shortcuts are not substitutions. Fixture/parser caps
do not become theorem bounds. Host exhaustion must not become a fabricated
semantic result or successful publication.

The proof-native executable alternative would remove a handwritten native semantic
twin, but still needs marshalling and compiler/runtime justification. It is not
selected now: production stable Rust is a current technology constraint, and the
suitability/closure of that alternative has not been established. Changing route
requires an explicit technology/method decision, not automatic new tool building.

## Independently checked theorem families

These are required statement schemas, not existing Lean names. First freeze the
semantic contract and independent specification. After the actual source is
extracted, independently instantiate and freeze its expected theorem expressions
before authoring/checking the proofs or accepting measurements.

| Family | Actual-source conclusion and legitimate premises |
| --- | --- |
| P1 Admission/normalization | Decoded subject, request/context and typed state correspond to the complete applicable Core domains/phases. Preserve invalid-but-parseable refusals, numeric representation, absence, aliases, metadata and source locations. Genuine program evidence binds complete permitted coverage. |
| P2 Kernel exactness | For arbitrary finite representable admitted inputs, actual Kernel outcomes equal the independent Core relation, including first errors, overflow, simultaneous effects and ordered duplicate commands. Provisional state/views obey the representation and frame relations. |
| P3 Reuse/reference | Initial view correctness and actual updates preserve `J`; every omitted check has complete coverage and a stability/preservation law. The Kernel's complete reference path supplies exact behavior otherwise. |
| P4 Session protocol | Actual prepare/confirm/invalidate/reconcile code composes P1–P3 with exact-parent acceptance, without early child promotion, imported authority or changed error semantics. |
| P5 Storage Adapter | Actual operations implement the named atomic publication/read/receipt protocol, including uncertain acknowledgement, initialization, idempotency and support/outbox ownership. Physical backend assumptions are explicit; memory is not durability. |
| P6 Observation Adapter | Actual encoding/reconstruction/delivery implements its declared profile. Legacy equality includes all eight observations and applicable canonical bytes/identities; compact denotation, retained-support availability, successful reconstruction totality under promised premises and audit provenance have their own versioned relation. Noncommitted receipts are separate from committed history. |
| P7 History composition | Accepted origin plus exact contiguous steps and policy boundaries gives the qualified prefix/segment claim. Actual replay/checkpoint verification and invalidation implement that relation. Latest head and deployment coverage require their separately named premises. |
| P8 End-to-end | Compose the actual functions and already established Adapter relations for each claimed native profile, including performed failures and applicable fallback. No open desired-equality premise remains. |

P2 can be developed independently of P5/P6; its success certifies only P2.
P8 is required for a native end-to-end claim. A new semantic profile's source proof
does not prove equivalence to every behavior of the old native implementation.
The current036 claim additionally retains its original B01–B10 relation and
independent reproduction/quality requirements; none is marked satisfied here.

| Existing036 obligation | New proof ownership; unchanged residual requirement |
| --- | --- |
| B01 selector/fallback | P1/P2/P8; exact legacy routing remains a separate theorem wherever promised. |
| B02 native projection | P1/P2; no desired state/JSON relation is assumed. |
| B03 authority | P4/P5; actual writer/epoch/establishment remains covered. |
| B04 views | P2/P3; exact representation and update laws, not merely a cache hash. |
| B05 exact evaluator | P2 for admitted semantics; equivalence to the old actual native evaluator is an additional legacy bridge, not inferred. |
| B06 Safety | P2/P3 plus the actual Core/Safety projection and complete program coverage. |
| B07 observations | P6 for the declared profile; all eight original fields/identities remain required for LegacySync/036. |
| B08 delivery | P6; actual encoding/create/write/flush/sync/partial-error protocol. |
| B09 CAS | P4/P5; physical acceptance and promotion, not a supplied receipt flag. |
| B10 composition | P7/P8 plus all relevant preceding source refinements and exact fallback. |

This is responsibility allocation, not evidence transfer. Every new source,
representation/profile or tool context invalidates its affected old proof claims
unless an explicit dependency equivalence is established.

Unchanged encoder/hash calls may use congruence after proving identical actual
function identity, equal complete native arguments and compatible performed
call/error/effect conditions. An arbitrary callback returning the desired
projection or output equality is not congruence.

Require source/generated/cfg binding, independently checked exact theorem types,
transitive dependency/axiom audit and fresh kernel checking. Preserve the current
allowed logical axioms unless a separately reviewed contract changes them.
Reject edited bodies, missing dependency nodes, `sorry`, target-result stubs and
model-only success presented as native acceptance.

## Construction sequence and stop gates

No new implementation budget is activated by this architecture decision. The
next prospective Spec Kit plan must name its profile, actual source, resources,
time/tooling limits, kill gates and completion predicate before running it.
The old16/4-hour checkpoint is closed, not reset. The following bounded scopes
prevent a broad rebuild from preceding the first real proof result.

| Gate | Bounded work and required artifact | Stop/continue rule |
| --- | --- | --- |
| G0 Contract | One explicit initial profile: arbitrary finite LD8 `finish` inputs and all of its outcomes, plus a separately classified legacy route. Freeze claim/identity/completion/trust matrices, independent semantics and P1–P8 ownership. No new language-wide compiler or backend. | Reject a target that assumes child validity/equivalence, hides required nodes, or promises certified fallback outside its admitted coverage. |
| G1 Actual Kernel closure | One real Rust Kernel implementation and its actual representations/arithmetic/error constructors. Extract and close P2/P3 with independent expected types, axiom/fresh-kernel checks and source mutation rejection. Include changed and unchanged-content steps and first-error controls. | If it needs another general toolchain/support series, return a method decision. Do not accumulate helpers or substitute a fixture theorem. |
| G2 Native Interface composition | Add real normalization/admission, small Session protocol, concrete memory Adapter and the physical delivery wrapper for the prospectively chosen profile. Close P1/P4 and the relevant P5/wrapper relations; repeat wrong-source/result, stale-parent, conflict, lost-ack, restart and output-failure controls. | This protocol result alone is not P8. Do not extract the benchmark orchestrator as a substitute for these small actual functions. |
| G3 Observation/history and end-to-end closure | Implement only the observation contract selected at G0. For a compact trial, close complete P6 denotation, source encoding, support availability/identity and successful reconstruction. For legacy-native equivalence, close that additional bridge. Close P7 actual replay/continuation/policy-boundary composition, then P8 for the exact declared native profile. | No session/prefix or native end-to-end claim while its P7 or Adapter relation remains open. Do not move required legacy hashes/records off-path while claiming the old completion contract. Reject self-references, unavailable support or audit records mislabeled historical direct checks. |
| G4 Locality and lifecycle | One source-bound indexed representation and real maintenance proof; fixed population/history cells with full operation pairs, establishment, invalidation/recovery, diagnostics, bytes and memory. Reclose every affected P1–P8 relation, source binding and discriminating control for the actual measured indexed implementation. Reference scans remain visible. | A previous scan-based closure cannot certify a new representation by name. Require actual distinct implementations and complete included costs. No millisecond/p95 claim from component timings or three diagnostic medians. |
| G5 Durability and broader admission | One named durable Adapter contract and crash/recovery evidence, complete permitted action coverage for the next profile, actual independent reproduction and release gates. | Memory or partial action proofs do not establish Q6, global program coverage or whole-Core readiness. Expand only after the preceding composed gate passes. |

The initial restricted profile is a research scope, not a claim that all eight
LD8 actions or the whole language are natively certified. Every permitted action
of an eventual deployed certified profile must have complete reference execution
and native coverage; a legacy route cannot fill that gap by name alone.

G1 is a feasibility gate, not a finished product. In particular, a scan-based
reference cannot be shipped as an allegedly local indexed engine. G2/G3 may share
work but their claims remain distinct. A complete architecture does not imply
that every gate is known to fit an undeclared time budget.

## Mandatory discriminating cases

Use both general proof and actual finite controls: safe-but-wrong result; empty
query/new member; missing negative dependency; same state/different history;
duplicate ordered commands; intermediate overflow/first error; malformed or
unsupported request with exact route/error; stale subject/policy/writer; failed
and uncertain CAS; delivery failure after acceptance; restart/imported flags;
changed source/theorem type/forbidden axiom; corrupt or missing support; attempted
compact/legacy identity cast; and a semantic dependency on a deferred identity.

The first G1 profile may not contain every language construct. Controls outside
it remain explicit required gates before admitting the corresponding construct;
they are not called passed or generalized away. Correct policy transitions and
ever-used identity/reference rules must precede create/remove/migration admission.

## Cost contract

Report separately: program checking, state/history establishment, semantic
decision, affected view/index maintenance, actual storage/identity work, required
returned bytes, observation materialization, publication/durability, delivery,
onboarding/replay, retention/GC and audit. A local step target depends on actual
dependencies, index costs, delta and required outputs; unrestricted global rules
and large requested results have no constant-time promise.

Performance acceptance must freeze endpoint/guarantee, exact hardware/resources,
population/history/workload distribution, cold/warm state and statistical method
prospectively. The inherited50/100 ms aspirations are not measurements or a
newly demonstrated feasibility claim. Crypto proving remains separately costed
if a later product arrangement requires it.

No new research supervisor, recursive proof backend or general retention system
belongs in the initial runtime. Reuse existing investigation tools, keep operator
costs visible, and reclaim only qualified closed owned caches when actually needed.
