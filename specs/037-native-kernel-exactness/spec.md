# Feature Specification: Native Kernel Exactness Gate

**Feature Branch**: `research/037-native-kernel-exactness-20261129`

**Created**: 2026-11-29

**Status**: Specified — G0/G1 research gate; implementation not yet accepted

**Input**: Implement the first actual-source proof gate selected by ADR0001. Establish exact normalized LD8 finish behavior and view/reference laws for arbitrary finite representable inputs, with actual native execution and discriminating proof controls. Preserve all existing036 obligations.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Trust the actual decision implementation (Priority: P1)

A Core maintainer needs the code that will execute a restricted transition to have a general checked relation to an independently specified Core decision, rather than a proof about a separate algorithm or a few examples.

**Why this priority**: This is the prerequisite for expanding the new architecture.

**Independent Test**: Execute the actual kernel on independently authored cases and check the general exactness statement for its declared domain and exact source subject.

**Acceptance Scenarios**:

1. **Given** a complete reference-valid normalized LD8 state and a bound active Child, **When** finish is requested, **Then** the semantic decision is ALLOW with the Terminal assignment, the exact provisional changes are computed, and every unrelated value is preserved.
2. **Given** an already-Terminal Child, including one whose owner is Gone or Abandoned, **When** finish is requested, **Then** the assignment occurrence is retained, unchanged content creates no new entity version, and a publishable operation still requires a successor history position.
3. **Given** a normalized missing, unknown or wrong-entity binding, **When** it is resolved, **Then** the applicable binding refusal occurs before evaluation/publication preparation; no later overflow replaces it.
4. **Given** an ALLOW outcome with exhausted counters, **When** publication data is prepared, **Then** history exhaustion precedes conditional changed-entity revision exhaustion. These are preparation failures after ALLOW, never invented action denials.

---

### User Story 2 - Reuse only correct maintained facts (Priority: P2)

A maintainer needs every retained active-child summary to equal independent reconstruction, including empty buckets and equal IDs in different entity namespaces.

**Why this priority**: Incorrect retained knowledge invalidates later transitions even if a single result looks safe.

**Independent Test**: Check initialization and actual update/reference laws over the declared arbitrary finite domain, with genuine wrong-view controls.

**Acceptance Scenarios**:

1. **Given** complete unique typed rows with valid owner references, **When** the kernel representation is initialized, **Then** each parent has the exact active-child summary, including zero, and unknown parents remain distinguishable.
2. **Given** exact summaries and a publishable changed finish, **When** the provisional result is formed, **Then** its summaries equal reconstruction from its provisional state and no other parent summary changes.
3. **Given** repeated finish or failed preparation, **When** the result is formed, **Then** unchanged counts and the unchanged parent representation are preserved as appropriate; no result claims actual commit acceptance.

---

### User Story 3 - Obtain a decisive bounded gate result (Priority: P3)

A reviewer needs a reproducible source-bound result, actual negative controls and a clear distinction between a proved kernel and a stopped experiment.

**Why this priority**: Prior helper success and resource stops did not establish a complete native theorem.

**Independent Test**: A reviewer checks the predeclared statements, source/configuration identities, checking outcomes, mutation rejections and retained closed execution evidence.

**Acceptance Scenarios**:

1. **Given** a successful source proof, **When** the real installed phase or unchanged-assignment behavior is mutated, **Then** the frozen exactness checker rejects it for a substantive mismatch.
2. **Given** a weakened theorem type, missing dependency, substituted source or forbidden axiom, **When** checked, **Then** it is rejected without accepted kernel status.
3. **Given** an actual support/resource failure or exhausted prospective allocation, **When** the attempt closes, **Then** its actual outcome is retained and any unmet proof remains unestablished; a method decision does not become a proved kernel or completed036.

### Edge Cases

- Missing binding differs from unknown Child and wrong entity type.
- Parent and Child may have equal ID bytes while remaining distinct typed identities.
- Missing owners/duplicate rows are establishment/representation failures, not finish guards.
- Active children under Gone/Abandoned are outside the stronger lifecycle Safety premise but not excluded from reference-valid Core finish semantics merely to simplify its proof.
- Terminal-to-Terminal retains an assignment but no version increment; revision MAX alone does not fail that case.
- History MAX wins if both counters are exhausted; refusal occurs earlier still.
- Arbitrary finite Core identifiers use exact bytes; no fixture-only numeric IDs, normalization or fixed population theorem bound.
- Unsupported native documents/context/metadata retain the separately classified legacy route. Routing is not a new Core refusal or proof of fallback execution.
- Allocation/stack/tool exhaustion is operational failure, not semantic denial or proof.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Freeze the complete initial profile, source subject, independently specified decision/establishment/materialization relations, expected statement schemas and all exclusions before substantive execution.
- **FR-002**: Provide an actual executable kernel implementing all normalized finish outcomes in the declared profile. Distinguish representation establishment, semantic decision, provisional data and actual publication.
- **FR-003**: Preserve the exact applicable binding/evaluation/assignment/preparation order and unrelated state, including the unchanged-content assignment and separate history/version behavior.
- **FR-004**: Cover arbitrary finite representable identifiers, typed rows and counter values in the declared domain. Measurement, transport and fixture caps MUST NOT become theorem restrictions.
- **FR-005**: Retained summaries MUST have exact initialization and maintenance/reference laws, including empty and unknown membership cases and complete namespace/ownership distinctions.
- **FR-006**: Establish general source-to-model statements for the actual executed functions with complete call/primitive classification, independently expected types, transitive axiom checking and fresh checking of the actual compiled proof closure. Desired projection/result/Safety equality MUST NOT be assumed.
- **FR-007**: Execute meaningful native controls before and after implementation, plus real source/result/type/axiom/dependency mutants after a genuine accepting proof path exists. A fixture comparison alone MUST NOT establish a general proof.
- **FR-008**: Preserve prior evidence and old036 contracts. The gate MUST NOT claim native decoding/admission, eight legacy observations/identities, commit/delivery, prefix verification, durability or whole-language integration beyond its established scope.
- **FR-009**: Use prospective bounded resources and cumulative engineering/tooling accounting. Do not reset after failure or build another general support series automatically. Reclaim only closed owned storage with retained evidence when needed.
- **FR-010**: Publish a reviewable exact-subject result with separate `gate investigation closed` and `kernel proof established` predicates. Incomplete proofs remain explicitly unmet even if the investigation closes with Rework.

### Key Entities

- **Profile**: Exact normalized semantic domain and relation to the admitted LD8 declaration; names all included and excluded claims.
- **Kernel representation**: Finite typed semantic rows and exact derived facts; structural validity does not create host/history authority.
- **Decision**: Binding refusal or ALLOW with its semantic assignment, separately from publication preparation.
- **Provisional candidate**: Exact next-position/version/state/view data or a preparation failure; no receipt proves actual commit.
- **Proof subject**: Exact executed source/configuration, independent model, statement types, dependency/axiom context and checking material.
- **Gate result**: Actual outcomes, controls, cumulative allocation and unresolved obligations; no self-issued proof authority.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every predeclared general exactness and view/reference obligation has an independently accepted complete checking result for the actual final source; no fixture bound or unproved domain-specific equality premise remains.
- **SC-002**: All independently specified positive/edge cases preserve the declared outcome, stage and frame, including a directly executed changed/repeated pair.
- **SC-003**: Every predeclared discriminating mutant is actually rejected, including a semantically wrong but otherwise safe result and a wrong unchanged-content result.
- **SC-004**: All accepted runs retain exact source/tool/configuration identity, actual outcomes, empty descendants and consistent terminal resource records.
- **SC-005**: No existing036 requirement, historical artifact or unsupported claim is silently changed/promoted.
- **SC-006**: One clear published result accounts for every requirement and proof obligation, distinguishing success from operational/support failure within the cumulative declared allocation. A failed gate result satisfies investigation reporting only, never SC-001 or kernel-proof completion.

## Assumptions

- The user authorized this G0/G1 gate following ADR0001; broader implementation, compact product activation, new cryptography and production adoption remain outside scope.
- The independent normalized Core relation is justified from the exact LD8 module and current Core semantics. Full native document/metadata normalization and legacy-native equivalence remain separate obligations, not assumed achieved here.
- Structural/reference validity and the stronger lifecycle Safety property are distinct. Any Safety preservation claim states its own genuine initial-property premise.
- Ordinary compiler/extractor/runtime/resource assumptions are explicit. Generic primitive interpretation is justified at its actual source boundary, not used to conceal the target theorem.
- Required tools and preserved artifacts may be reused after subject verification. Current availability is not a proof of source support.
