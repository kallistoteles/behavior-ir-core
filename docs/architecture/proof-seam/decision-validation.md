# Architecture decision validation

This records design review and document validation, not mathematical checking or
runtime acceptance. No new native implementation, benchmark, proof root or
cryptographic backend was run for this decision.

## Completion criteria

| Requested decision work | Disposition |
| --- | --- |
| Explain the source of complexity and examine alternatives | Three independent Interface designs compared; selected Session externally and authoritative Kernel internally. General witnesses and proof-native execution deferred with reasons. |
| Define normative semantic and native proof seams | Contracts and P1–P8 distinguish specification exactness, actual source, host protocol and legacy-native equivalence. |
| Preserve every current036 obligation | B01–B10 mapped explicitly; specification, plan, tasks, runtime and Constitution remain unchanged. |
| Explain complete history and new-recipient guarantees | Resident execution, independent replay, delegated checkpoints and succinct proof are separate; deployment coverage/latest head remain explicit. |
| Resolve observation/identity direction | LegacySync retained; CompactNext is a proposed new contract with explicit identity dependency graph, retention, successful reconstruction and audit predicates. |
| Define bounded implementation order | G0–G5 require real closure and stop on unsupported method expansion. No new execution budget or implementation is activated. |
| Publish reviewable evidence | Decision, glossary, ADR, source-document hashes and validation record are committed on the research branch. |

## Constitution check

| Principle | Alignment |
| --- | --- |
| I Deterministic Core | One actual deterministic semantic owner; AI is used only to draft/review this architecture, never to accept a transition. |
| II Typed validation | Admission/normalization is a source obligation; typed input is not evidence that unknown fields, errors, aliases or missing facts were preserved correctly. |
| III Test-first | Future code must follow genuine red/green and mutation controls. This document-only change introduces no executable feature requiring runtime tests. |
| IV Replay | Exact captured context, versioned interpretation, source subjects and independently expected history endpoints; proof/cache/packaging changes do not alter semantic EventId. |
| V State and auditability | Decision, publication, delivery, quarantine, reconstruction and physical-attempt coverage remain distinct. |
| VI Simplicity | No initial generic witness VM, new crypto backend, plugin framework or new general toolchain. Existing investigation machinery is not product runtime. |
| VII Semantic authority/soundness | Independent admitted-Core relation is authoritative. P1–P8 cannot assume their results. No old certificate, model helper or finite conformance test becomes a native theorem. Profile/version and assurance changes remain explicit. |
| Technology/workflow | Stable Rust selected; proof-native execution needs a separate technology decision. Future implementation follows a prospective Spec Kit scope/plan/tasks and unchanged applicable release gates. |

No Constitution amendment or implementation exception is enacted here. Versioned
product changes remain proposals rather than execution optimizations advertised
under the old contract.

## Independent design review

Three read-only design/review passes used the codebase-design skill's
Design-It-Twice workflow. They examined minimal Interfaces, flexible proposal
checking and the common Session caller. These are architectural reviews, not
independent reproduction or formal proof.

Substantive review findings were resolved in the contracts and proof plan:

1. Make canonical input/EventId/manifest/command identity dependencies explicit;
   exclude packaging, implementation recipes and indirect self-dependencies.
2. Require successful reconstruction under promised premises, not merely a correct
   answer or an error; retain historical interpretation or proved replacement.
3. Give noncommitted outcomes a separate receipt subject and deny any implied
   complete physical-attempt coverage from the committed prefix.
4. Freeze separate exact compact replay, normative audit and stronger
   legacy-native audit predicates.
5. Close P7 history/continuation before P8 session/prefix claims.
6. Reclose affected P1–P8/source/control relations after the G4 indexed
   representation change before accepting its performance results.
7. State exactly what outside-profile legacy execution does to certified
   continuation; current-state validation cannot erase a prefix assurance gap.

## Validation scope and storage

Validation checks local document links, JSON/source-index consistency, whitespace,
coverage of B01–B10 and P1–P8/G0–G5, and unchanged prior contract/runtime files.
Existing measured numbers retain their diagnostic qualifications and source
citations. These checks establish document consistency, not feasibility or proof.

The filesystem check found roughly4.53 GB available on the repository volume and
29.85 GB on the owned temporary volume. This small document-only change required
no new cache reclamation. No broad archive scan, shared SDK cleanup or protected
033 artifact access was performed. Prior checkpoint cleanup/evidence is unchanged.
