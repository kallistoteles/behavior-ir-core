# Status 149 — hosted native qualification

2026-12-09 · The current Core candidate builds and passes the hosted external consumer suite **with 143 passing tests and zero failures or ignores**. The unchanged repository gate workflow exposed an oversized Journal entry enum and a debug-stack failure during Core builder construction. The Journal correction passed Clippy. The type-checker correction passed the external consumer check, and its instrumented gate job was still running when this record was captured. [Draft PR 41](https://github.com/kallistoteles/behavior-ir-core/pull/41) · [Current hosted run](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48393754365)

## Source and gate coverage

Two separate research branches provide verified CI inputs. The baseline uses all 1,631 Native954 files, seven existing CI support files and 44 verified fixtures that the gate suite reads outside the native source inventory. The candidate adds the Core patch. The checkout trees were verified against these exact inputs and exclude the protected historical artifacts. The runs use the repository's existing read-only Core CI workflow on Ubuntu 24.04. A verified merge-tree hash binds each run to the candidate tree. [Original and expanded checkout trees](evidence/endpoint149/verified-fixture-trees.json) · [Fixture bindings](evidence/endpoint149/test-fixtures.json)

| Hosted run | Result |
| --- | --- |
| [48388968827](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48388968827) | Consumer passed. Clippy stopped before compilation of the Verify tests could finish because a historical compatibility fixture was absent from the source-only checkout. |
| [48389654041](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48389654041) | Consumer passed after adding the fixture closure. Clippy flagged the size of the Journal entry enum. |
| [48390297139](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48390297139) | Consumer, formatting and Clippy passed after the Journal fix. The workspace tests aborted on a debug-stack overflow in the existing deep-builder recovery test. |
| [48392086243](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48392086243) | The same test with temporary phase markers localized the overflow to builder construction, before serialization or recovery. |
| [48393754365](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48393754365) | The type-checker frame split passed the consumer suite. The full gate result was pending at capture time. |

The fixture closure also passed three isolated local checks with the exact fixture files. These cover 13 incremental validation controls, 31 scalable-execution evidence controls and 23 resulting-state determinism protocol cases. The full consumer logs record 143 passes across 31 test groups for the first three runs. [Fixture checks](evidence/endpoint149/local-fixture-check.json) · [Hosted test evidence](evidence/endpoint149/hosted-evidence.json)

## Code changes found by native verification

The private Journal envelope shares a single Serde schema for borrowed publication and boxed recovery. This removes its inline owned record without allocating a box on the borrowed write path. The file/directory synchronization, strict reader, support methods and cache ordering retain their existing code. The amended native test checks the complete published bytes and fresh reopen in both journal formats. [Journal patch](inputs/endpoint149/journal-entry-layout.patch) · [Exact publication frame](evidence/endpoint149/journal-frame.json)

The type checker now dispatches operators before entering the non-operator matcher, checks the children in their original order, and builds the typed parent in a separate frame after descent. This keeps the parent construction frame off the recursive path and leaves the original operator rules in use. The prospective clean commit restores the original integration test after the diagnostic. [Type-checker patch](inputs/endpoint149/typecheck-descent.patch) · [Clean composed patch](inputs/endpoint149/composed149-clean.patch)

The original research branch and production source remain separate from the draft branches. The hosted checks do not qualify the frozen performance workload on its prescribed hardware. Native release acceptance, whole-source correspondence and the full lifecycle are open. The readiness ledger remains at **15 of 52 requirements complete**.
