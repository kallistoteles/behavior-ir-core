# Feature Specification: Core production readiness

**Feature Branch**: `research/038-core-production-readiness-20261129`
**Created**: 2026-11-29
**Status**: Specified; implementation required
**Input**: “set our goal to make it production ready and continue until you are done, clean up storage if needed”

## User Scenarios & Testing

### User Story 1 — Run the complete supported Core correctly (Priority: P1)

An application admits and executes every currently supported Core construct with the same decisions, errors, complete observations and identities. Reused work is justified for the actual implementation and never changes the result.

**Why this priority**: The correct existing implementation is the behavioral contract. A proved finish-only fragment cannot replace the complete product.

**Independent Test**: Run the supported-language coverage inventory, existing compatibility corpus, complete original-result comparisons and actual-source correspondence checks; unsupported certification must be explicit rather than reported as complete.

**Acceptance Scenarios**:
1. **Given** any supported action, read or migration, **When** it is admitted and run, **Then** the documented complete result, errors and observation identities agree with the independent semantics and legacy contract.
2. **Given** changed facts, policy, source release, history, writer or dependencies, **When** previous work could be reused, **Then** only still-justified work is reused; otherwise the complete reference route runs without claiming a certified prefix it cannot establish.
3. **Given** duplicate command intents emitted in a different order, **When** an event commits, **Then** the canonical command multiset and existing occurrence identities are preserved; source emission order does not become semantic.

### User Story 2 — Recover accepted operations reliably (Priority: P1)

An operator runs Core with a supported durable repository, survives interrupted publication and retries without inventing acceptance, losing committed data or duplicating an event.

**Why this priority**: Memory-only success and a provisional result do not constitute durable production completion.

**Independent Test**: Execute backend conformance, concurrent writer, creation, commit, restart, lost acknowledgment and output-failure tests against the supported repository and actual public application interface.

**Acceptance Scenarios**:
1. **Given** an independently established origin and exact expected history endpoint, **When** a session starts or recovers, **Then** it establishes the requested assurance and refuses a mismatching branch or unsupported policy boundary.
2. **Given** a prepared transition, **When** storage rejects or may have accepted it, **Then** no provisional child becomes authoritative; recovery uses actual stored history and exact original retry identity.
3. **Given** accepted durable storage followed by output failure, **When** delivery is reported, **Then** the failure is observable and the committed result remains recoverable without a second event.

### User Story 3 — Operate and release the whole product (Priority: P2)

An operator can identify the supported deployment assumptions, reproduce validation, understand costs and release a source-bound artifact without relying on research-only machinery.

**Why this priority**: Production readiness includes a reproducible release and usable operational bounds.

**Independent Test**: Reproduce canonical quality gates, consumer compatibility, source-proof checks, lifecycle/performance measurements and the deployment runbook from a clean owned build allocation.

**Acceptance Scenarios**:
1. **Given** the release source and locked tools, **When** validation runs, **Then** all required gates finish and their source, configuration and limits are recorded.
2. **Given** a local single-object workload, **When** population and history grow within the frozen workload, **Then** retained work avoids unjustified repeated semantic checking and complete endpoint costs are reported against the millisecond target.
3. **Given** corrupted support, invalid admission evidence, stale authority or an unsafe deployment, **When** a guarantee is requested, **Then** it is refused or explicitly downgraded without silently changing the trust contract.

### Edge Cases

Empty and negative query membership; newly created identities and ever-used IDs; aliasing and wrong bindings; intermediate arithmetic overflow and first-error order; unchanged-content events; equal content with different history; history/revision exhaustion; decimal/rational normalization and rounding; duplicate commands; removed references; migrations and policy boundaries; failed/uncertain CAS; concurrent initialization/writers; missing/corrupt support; restart/imported flags; successful commit with failed write or flush; resource exhaustion and changed source/theorem/dependencies.

## Requirements

### Functional Requirements

- **FR-001**: Cover every currently admitted format (0.4–0.8), type, expression, query/fold/set operator, action lifecycle effect, declared/ad-hoc read, migration and observable error. Maintain an enumerated coverage ledger; no unsupported case may be labelled fully certified.
- **FR-002**: Preserve exact bounded numeric semantics, invariant/constraint order, binding diagnostics, simultaneous assignments, canonical command multiset multiplicities, full requested legacy observations and existing state/history/command identities.
- **FR-003**: Bind reusable validity to the actual program, semantic profile, source release, exact history/parent, fact snapshot, dependency completeness and deployment authority. Unknown dependencies require complete reference execution.
- **FR-004**: Establish actual-source correspondence for normalization, semantic execution, views, session protocol, repository, observations, history and their composition (P1–P8). Model-only theorems and finite examples cannot substitute for missing native relations.
- **FR-005**: Offer application-facing admission and session operations through the existing public facade. Keep authority private; distinguish preparation, acceptance, uncertainty, recovery and delivery.
- **FR-006**: Provide a named durable repository with documented platform assumptions, atomic exact-parent publication and initialization, complete product validation, durable support ownership and safe uncertain-acknowledgment recovery.
- **FR-007**: Preserve the existing history-backed command outbox and occurrence identities. Core does not promise physical exactly-once delivery or source emission execution order.
- **FR-008**: Establish history from an independently accepted origin to an exact expected endpoint using replay under the existing evidence policies. A valid supplied branch does not prove that it is the latest authoritative head.
- **FR-009**: Preserve LegacySync completion and trust defaults. CompactNext, asynchronous certification, delegated checkpoints and new identity domains require separate explicit versioned decisions and are not activated here.
- **FR-010**: Propagate physical output failures and retain accepted results for exact retry/recovery. A write or final flush failure cannot be advertised as delivered success.
- **FR-011**: Complete unchanged applicable release gates, full original-result comparisons, discriminating mutation controls, backend/recovery tests, source-proof validation and independently reproducible release instructions. New executable behavior follows genuine tests-first development.
- **FR-012**: Measure complete operations, not only rule evaluation; report admission, establishment, continuation, observations/identity, durable publication, delivery, restart/onboarding, memory and storage separately.
- **FR-013**: Reclaim only closed, owned, reproducible caches with preserved evidence. Protected historical parameter artifacts are never accessed. Declare prospective build/proof resource limits, retain failures and never call a quota-stopped run a pass.
- **FR-014**: Produce a release-readiness matrix for every requirement and actual source revision. The work is complete only when required implementation and acceptance checks pass; a Rework report is progress, not completion of this goal.

### Key Entities

- **Admitted program**: Complete canonical program subject and separately identified preservation evidence.
- **Established session**: Private authority over an exact validated parent and declared history guarantee.
- **Prepared transition**: Provisional exact outcome; never storage acceptance evidence.
- **Publication outcome**: Accepted, refused, uncertain or reconciled result from the actual repository.
- **Observation**: Existing complete legacy response, identity and physical delivery outcome.
- **Release evidence**: Source/configuration-bound coverage, correspondence, compatibility, durability and performance results.

## Success Criteria

- **SC-001**: Every item in the supported-language inventory has an implementation, complete observable comparison and applicable P1–P8 evidence; no open required relation remains in the readiness matrix.
- **SC-002**: All canonical quality and compatibility gates pass on the release source with no ignored failing test, protected-artifact access or quota-stop promoted to success.
- **SC-003**: Every declared publication interruption point and concurrent writer case satisfies the atomicity/recovery contract; exact retry creates zero duplicate events and preserves command occurrence multiplicity.
- **SC-004**: Changed source, stale authority, wrong result, incomplete dependencies, invalid proof assumptions and corrupt history/support are rejected by discriminating controls.
- **SC-005**: For the prospectively frozen resident single-object workload, complete durably accepted LegacySync operations must meet p95 ≤ 65 ms in each cell. Report p50 for diagnosis and p95 for acceptance. Report at least 100 measured operations per cell after declared warmup, with separate cold establishment and recovery costs. A p95 miss leaves latency acceptance open. No constant-cost promise applies to unrestricted global dependencies or arbitrarily large requested outputs.
- **SC-006**: A fresh owned reproduction can validate the release from its locked inputs and documented deployment premises; the final report identifies exact supported guarantees and provides no unsupported whole-Core claim.

## Assumptions

The product is the whole existing Core surface, not only normalized LD8 finish. Existing LegacySync, replay and authenticated-evidence defaults remain authoritative. The initial supported durable host is cooperating Linux processes on a local filesystem with explicitly documented lock, atomic rename and durability-barrier guarantees; remote filesystems and hostile storage require a separate adapter contract. Existing generic execution remains available for compatibility until replaced, but does not inherit the narrow037 proof by delegation. Complete release readiness requires closure rather than a bounded research verdict. No deployment or main-branch merge is authorized by this implementation goal.
