# Evidence, alternatives and unresolved work

Supporting record for [the decision](README.md). This comparison uses retained
source and reports; it introduces no new benchmark or proof-backend result.

## Evidence that changes the decision

| Source | Established contribution | Limit carried forward |
| --- | --- | --- |
| [November architecture synthesis](https://github.com/kallistoteles/behavior-ir-project/blob/7bc141fbc1b110dcac88d5c6702083d40733db8e/docs/architecture/core/README.md) | Already proposed inherited validity, untrusted production/fixed K, compact observations and an accumulated proof after reviewing earlier investigations. | Design, not implemented feasibility. This decision separates those choices using the later033–036 evidence instead of treating the original bundle as mandatory. |
| [033 report](../../../specs/033-core-proof-feasibility/report.md) | Significant mathematical/local construction work; actual identity-case accumulation, compression and verification diagnostics exposed backend cost. | Identity compression33.36 s and warm verification674.8 ms were individual diagnostics, not complete G1 distributions or a universal lower bound. Full initialized Core/circuit/native correspondence and durable publication were not established. |
| [034 decision](../../../specs/034-safety-assurance-investigation/decision.md) and [assurance contract](../../../specs/034-safety-assurance-investigation/contracts/assurance.md) | Separate Q1 program preservation, Q2 state validity, Q3 exact transition, Q4 segment safety, Q5 prefix and Q6 publication. Resident control and independent replay have different premises. | No automatic product selection of replay-free prefix checking, synchronous proof finality or trusted checkpoint. A valid state is not a safe past or complete deployment history. |
| [034 requirement origins](../../../specs/034-safety-assurance-investigation/requirement-origins.json) | Independent checking of an untrusted program proof and fresh verification of actual execution history have different subjects. R06–R09 locate the later stronger experimental requirements. | The sources do not establish the user's original intent or prove that Safety logically requires replay-free fresh-recipient checking. |
| [034 measurement002](../../../specs/034-safety-assurance-investigation/measurement-002.md) and [diagnosis](../../../specs/034-safety-assurance-investigation/cost-diagnosis-002.md) | Separated population-related local cost from history-related onboarding and located concrete version/history/observation work. | Limited diagnostic observations; no product p95, durable result or new assurance contract. |
| [035 report](../../../specs/035-verified-work-reuse/report.md) | G+V together reduced measured semantic work126.6→19.9 ms and full transition880.0→657.2 ms at256/H8; the scoped model has mathematical support. | Native correspondence remained conditional; full observations, identity/materialization and canonical quality/reproduction work did not become free. |
| [036 checkpoint](../../../specs/036-core-transition-feasibility/research-notes/architecture-checkpoint-001/result.md) | Real typed kernel,77 scoped tests, discriminating source mutant,32 diagnostic observations/64 complete output comparisons, and explicit source/resource accounting. | C1/C3 remain unmet.256-object changed GV transition898.4 ms; direct pair1.91 s. No inference that the refactor alone produced the R/GV difference. |
| [036 native diagnosis](../../../specs/036-core-transition-feasibility/research-notes/architecture-checkpoint-001/native-closure-result.json) | Charon retained the actual worker representation and required-path inventory; translation logged session/Views support failures. |956 declarations/498 opaque or absent/78 unresolved calls are inventory counts, not proof difficulty. Both new attempts stopped at the memory floor; no completed translation/theorem is claimed. |
| [Current persistence contract](../../persistence.md) and [invocation contract](../../invocation.md) | State content, history and entity incarnation are distinct. Exact-parent publication, complete snapshot facts, first-phase refusals and host context have existing meanings. | InMemoryBackend is not durable. A new compact repository cannot masquerade as the existing mandatory Backend contract. |
| [036 correctness contract](../../../specs/036-core-transition-feasibility/contracts/correctness.md) | Names actual B01–B10 source obligations and the eight full original observations, performed failures and real source/axiom controls. | This remains the acceptance contract for036; the architecture decision does not satisfy, edit or supersede it. |

The earlier November architecture already proposed an untrusted producer, fixed K,
compact observations and a cryptographic prefix chain. The new decision separates
those choices instead of treating them as one mandatory runtime construction.
The K idea and inherited-validity argument survive; a mandatory witness protocol,
succinct proof backend and full legacy compatibility are not automatically the
same engineering investment.

## Three alternative Interfaces

### A. Minimal authoritative Kernel

```text
establish(checked_program, origin) -> basis
decide(basis, request, context) -> prepared_decision
settle(prepared_decision, actual_acceptance) -> continuation_or_quarantine
```

This gives high leverage through few operations and concentrates semantic
ownership. Its Interface still includes substantial facts: subject, history,
coverage, uncertainty and delivery. `settle` cannot turn an untrusted receipt into
physical acceptance. Proof-native executable source could avoid a handwritten
semantic twin, but does not eliminate marshalling/compiler trust and is not a
selected stable-Rust implementation route.

Keep the small semantic/protocol structure. Do not expose its private basis and
staging machinery as chores for ordinary application callers.

### B. Independently checkable producer proposals

```text
check(expected_subject_and_parent, resident_facts, proposal, witness)
  -> checked_decision_or_invalid_proposal
```

This permits different optimizers and potentially untrusted producers. A small
finish witness and a complete reference derivation are genuinely different
Adapters. However, a query witness needs whole-domain coverage, nonmembership,
empty-query and first-error correctness. General checking can cost as much as
evaluation, with production/transport/checking added. Invalid proposals must not
become new Core refusals or gain publication authority.

Defer this Interface until a real producer/consumer separation or measured
optimization earns it. Current evidence does not justify a general witness
grammar as the solution to large observation and identity costs. If later added,
it sits inside the same Session and proves the same admitted semantics.

### C. Session for the common caller

```text
session = open(admitted_program, repository, independently_expected_subject,
               declared_completion_and_assurance)
session.apply(request, captured_context) -> delivered_result_or_precise_failure
```

This has the greatest caller Depth: one request does not require manual index,
proof, commit or output coordination. Pure Kernel operations and a small explicit
publication state machine give proof Locality; concrete storage and observation
Adapters retain their actual-source relations. A Session cannot simply hide all
JSON, Arc, storage and delivery behavior behind an assumed-correct callback.

Select C externally and A internally. Their combination is the current decision.
Keep B as a possible internal extension rather than another initial framework.

## Why the rejected routes do not resolve the current question

* **Keep extracting the entire worker:** reuses existing code, but couples proof
  to benchmark parsing, diagnostics, filesystem/program-check orchestration and
  the full legacy pipeline. More RAM might permit more translation; it does not
  establish missing projection, primitive or Adapter refinements.
* **Prove only the175-line view kernel:** useful local work, but that code does
  not own full evaluation or original observations. It cannot certify the actual
  session merely through a smaller export.
* **Trust the adapters and call the whole runtime proved:** changes the claim.
  Explicit generic host assumptions are legitimate; assumed desired observation,
  evaluator or publication equality is not.
* **Choose a new crypto/backend first:** addresses a different unresolved claim
  from exact local execution and report construction.033 supplies no evidence
  that a different choice will meet the complete budget.
* **Call compact completion unchanged legacy success:** moves mandatory work and
  changes identities/finality while hiding the contract change. Separate versioned
  profiles are required.

## Remaining risks and decision status

The selected source subset/collections may still fail translation or actual
representation adequacy. The authoritative Core relation and Safety projection
may require substantial formalization. Legacy-native equivalence may remain a
large separate proof even after the new Kernel is correct. Compact support may
grow, replay/audit may be expensive, and durable publication needs real storage
and crash evidence. All are named gates, not resolved facts.

The decision reduces coupling and sequences those obligations. It does not prove
that total implementation work is small, that a legacy output format is inherently
slow, or that any complete operation already meets a millisecond target.

This is a completed architecture/method decision and an accepted direction for
future planning. The proposed product profiles, source implementation, native
proofs, migrations and production adoption are unactivated. Current036 remains
unfinished under its unchanged contract.

See [decision validation](decision-validation.md) for Constitution alignment,
review findings and document checks, and [source-index.json](source-index.json)
for the exact source-document identities used in this decision.
