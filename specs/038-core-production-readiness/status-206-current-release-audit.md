# Stage 206 — Current Core production-readiness audit

**Production acceptance remains open.** The 038 ledger records 15 completed tasks and 37 open tasks. The runtime research branch is at commit 395c6fc2296cce60b85f1c0f28ec9577437c5292 with tree a19dacd632b25858d16155ab56d85928f1818a2f. The local composition of the two reviewed fixes is tree b760632c3e5698fda7a040a9da3500a9777db7dd. Main is at commit 6e4602b04884edafb1123977fc22f7d88189fd06. This audit uses the repository state observed on 2026-12-11 20:18:16 UTC. [Machine-readable matrix](evidence/release-audit206/readiness.json)

| Review | State | Reviewed head | Hosted quality |
| --- | --- | --- | --- |
| [PR 46](https://github.com/kallistoteles/behavior-ir-core/pull/46) | Merged | 12f26d898172 | [Both jobs passed](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48723827742) |
| [PR 47](https://github.com/kallistoteles/behavior-ir-core/pull/47) | Open, ready for review | 28a17486a375 | [Both jobs passed](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48757111125) |
| [PR 48](https://github.com/kallistoteles/behavior-ir-core/pull/48) | Open, ready for review | 524f0f420751 | [Both jobs passed](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48767938337) |

The separately compiled local composition passed 25 Journal integration tests on each filesystem, 99 Store unit tests and nine local ext4 process-recovery cases. The full hosted jobs correspond to the individual reviewed trees. The combined local tree still needs integrated release qualification. [Merged recovery verification](status-203-merged-journal-durability.md) · [Combined test results](status-205-journal-file-classification.md)

## Coverage and actual-source correspondence

The inventory reproduced the existing merged catalog exactly across 180 inputs, including 145 bound to exact runtime blobs. A fresh scan of the combined tree covers 71 Rust source files, 19 schemas, 15 families, five admitted formats and the eight original observations. Its changed inventory inputs are the Journal implementation and integration test. The complete candidate delta also contains the Store manifest and two lockfiles. The catalog checks declarations and schemas. Per-construct execution, complete Safety comparisons and source correspondence remain required. [Inventory receipt](evidence/release-audit206/catalog.json) · [Reconstruction archive](evidence/release-audit206/archive-index.json)

All eight expected whole-source roots are open.

| Root | Required relation | Scoped evidence | Remaining obligation |
| --- | --- | --- | --- |
| P1 | Normalization and admission | Source-bound numeric and normalization fragments and native admission tests. | Translate and relate complete native decoding, diagnostics, builder and release/authority evidence across formats 0.4–0.8. |
| P2 | Exact reference execution | Independent expressions, decisions, action/read/migration models and scoped numeric and native checks. | Relate all native operators, effects, queries, errors and complete observations to the independent semantics. |
| P3 | Preserved work | Scoped retained-child and query controls plus native index tests. | Prove dependency completeness, retained-state and index representation, invalidation and exact reference fallback. |
| P4 | Session | Source-bound exact admission-source retry and scoped delivery/continuation checks. | Prove private authority across the full public Session protocol and admitted program/release bindings. |
| P5 | Repository | Merged file Journal recovery and race evidence plus the two reviewed candidate changes. | Complete initialization, representation, indexes and publication correspondence and qualify the intended device. |
| P6 | Observations and delivery | Exact LD8 comparisons and native delivery/recovery controls. | Relate all eight original observations and physical delivery outcomes for the full advertised surface. |
| P7 | Prefix and replay | Scoped independent origin/exact tip, fork, archived source and replay checks. | Prove complete origin-to-endpoint correspondence across governance, profile, migration and support boundaries. |
| P8 | Composition | The contracts enumerate the required roots and the tested research subjects. | Compose the completed P1–P7 relations against the exact release for each advertised operation and continuation. |

The correspondence contract states the required relations and conditions for reuse of native primitives. [Correspondence contract](contracts/correspondence.md)

## Functional requirements

| Requirement | Status | Evidence | Completion requires | Sources |
| --- | --- | --- | --- | --- |
| FR-001 | Partial | The merged source inventory reproduces 71 Rust files, 19 schemas, 15 families and all five supported formats. | Bind every language and error item to executed original results, Safety checks and applicable source proofs. | [1](coverage-index.md) [2](contracts/correspondence.md) |
| FR-002 | Partial | The ext4 resident matrix matches the complete original observations for the frozen action fragment. | Show bounded numeric, first-error, read, migration, command and identity equivalence across the supported language. | [1](status-192-ext4-resident-matrix.md) [2](contracts/correspondence.md) |
| FR-003 | Partial | Retained child selection and stale-identity controls have scoped proof and native tests. | Prove complete dependency and frame conditions against actual native state and fallback paths. | [1](status-170-retained-child-proof.md) [2](contracts/correspondence.md) |
| FR-004 | Open | The independent semantic model and the source-bound component proofs cover identified parts of the relations. | Close all eight actual-source relations with their transitive representation, library and safety obligations. | [1](contracts/correspondence.md) |
| FR-005 | Partial | The public Session implements preparation, uncertainty, exact recovery and private continuation. The merged v2 retry binds the exact admitted source. | Close admission/release evidence ownership and complete P4 for public actions, reads and migrations. | [1](status-202-exact-source-action-retry.md) [2](contracts/session.md) |
| FR-006 | Partial | The merged Journal passes the ext4 interruption matrix and six independent writer races. The two open corrections each pass their hosted jobs. | Integrate and qualify the exact release tree. Complete native representation and power-loss qualification on the intended storage stack. | [1](status-203-merged-journal-durability.md) [2](status-204-journal-typed-roundtrip.md) [3](status-205-journal-file-classification.md) [4](contracts/journal.md) |
| FR-007 | Partial | Earlier same-state history tests reproduce the command stream with duplicate intents and distinct occurrence identities. | Show multiplicity and original stream correspondence for the complete advertised lifecycle. | [1](status-166-file-session-lifecycle.md) [2](contracts/correspondence.md) |
| FR-008 | Partial | Earlier native and proof controls distinguish a supplied valid branch from the independently expected endpoint. | Close P7 through all historical profiles, archived programs, governance, migrations and support cases. | [1](status-183-exact-prefix-establishment.md) [2](status-188-action-replay-and-candidate-selection.md) |
| FR-009 | Preserved in candidate scope | The two open patches change Journal publication and reads. The earlier product replay and recovery studies use LegacySync. | Carry the existing authority, completion and identity contracts through the final integrated qualification. | [1](status-204-journal-typed-roundtrip.md) [2](status-205-journal-file-classification.md) [3](spec.md) |
| FR-010 | Partial | The recorded native delivery controls report actual write and flush failures and retain original response bytes. | Close P6 for all eight original observations and their delivery and recovery paths. | [1](status-166-file-session-lifecycle.md) [2](status-184-session-delivery.md) [3](contracts/delivery.md) |
| FR-011 | Partial | All 13 hosted stages and consumer checks pass on the merged tree and each separately checked PR tree. The local combined Journal and Store suites pass. | Run the unchanged full gates, source-proof controls and fresh independent reproduction on the final integrated release subject. | [1](status-202-exact-source-action-retry.md) [2](status-204-journal-typed-roundtrip.md) [3](status-205-journal-file-classification.md) |
| FR-012 | Partial | Earlier resident and lifecycle runs report complete latency, exact comparisons, restart costs and sampled memory and storage. | Freeze and execute the full release-source matrix on its target platform, including the remaining lifecycle and invalidation cases. | [1](inputs/performance.json) [2](status-185-restart-lifecycle.md) [3](status-192-ext4-resident-matrix.md) [4](status-199-complete-endpoint-allocators.md) [5](status-201-reuse-decoded-replay-facts.md) |
| FR-013 | Partial | The latest bounded runs record exact inputs, failures, scoped resource limits and evidence restoration. | Finish the locked-input release reproduction with owned resources and preserve the declared full evidence chain. | [1](status-204-journal-typed-roundtrip.md) [2](status-205-journal-file-classification.md) [3](plan.md) |
| FR-014 | Partial | The current snapshot maps all functional requirements, success criteria, tasks, source revisions and expected roots. | Publish the final accepted source and configuration with every required row discharged. | [1](spec.md) [2](tasks.md) [3](contracts/correspondence.md) |

## Release criteria

| Criterion | Status | Completion requires | Sources |
| --- | --- | --- | --- |
| SC-001 | Open | Complete per-construct original comparisons and close P1–P8. | [1](coverage-index.md) [2](contracts/correspondence.md) |
| SC-002 | Partial | Qualify the final integrated revision with all proof, compatibility and recovery gates. | [1](status-202-exact-source-action-retry.md) [2](status-205-journal-file-classification.md) |
| SC-003 | Partial | Close the source relation and run the complete declared recovery and concurrency matrix on the intended storage device. | [1](status-203-merged-journal-durability.md) [2](status-205-journal-file-classification.md) [3](contracts/journal.md) |
| SC-004 | Partial | Attach all required discriminating controls to the corresponding final compiled roots and supported operations. | [1](status-170-retained-child-proof.md) [2](status-183-exact-prefix-establishment.md) [3](status-202-exact-source-action-retry.md) [4](status-205-journal-file-classification.md) |
| SC-005 | Open after measured miss | Measure the integrated release against all prospectively frozen workload and lifecycle cells. The 50/100 ms targets remain the criteria. | [1](inputs/performance.json) [2](status-192-ext4-resident-matrix.md) [3](status-199-complete-endpoint-allocators.md) [4](status-201-reuse-decoded-replay-facts.md) |
| SC-006 | Partial | Freshly reproduce the complete supported release from locked inputs and qualify the actual deployment configuration. | [1](status-204-journal-typed-roundtrip.md) [2](status-205-journal-file-classification.md) [3](contracts/production.md) |

The frozen earlier PR 46 file-Journal matrix measured 69.49/94.33 ms and 70.04/84.74 ms p50/p95 at 256 objects and starting histories of 8 and 128. Separately linked jemalloc file-Journal runs at history 8 measured 56.82/71.10 ms and 58.09/74.32 ms across two orders. The 51.99–52.28 ms medians came from the experimental WAL and replay build. These measurements remain tied to their sources and profiles. The 50/100 ms criteria apply to a fresh complete release run. [Ext4 matrix](status-192-ext4-resident-matrix.md) · [Allocator runs](status-199-complete-endpoint-allocators.md) · [WAL study](status-201-reuse-decoded-replay-facts.md)
