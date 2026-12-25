# Core release acceptance

**Release decision for the v0.17.0 read-recovery preview: hold production.**

[Current handoff and bounded next steps](release-handoff.md).

- **Package passed.** The fixed candidate passed all 13 quality gates and four
  packaging checks. The independent package rebuild matched all four files.
  [Exact package](evidence/release-legacy-read-recovery/preview-package.tar.xz)
- **Guest rehearsal completed.** The exact endpoint matched all frozen
  products and passed restart recovery. 2 of 5 trials met 65 ms p95.
  [Current guest measurements](release-candidate.md#full-guest-rehearsal-of-the-read-recovery-preview)
- **Production acceptance is open.** Complete P1–P8 correspondence, timing
  and interruption on the intended ext4 device, and independent final
  acceptance remain required. [Remaining work](#remaining-work-for-release)

The rebuilt endpoint matched 21 original products and two complete observations
and recovered the exact response after restart without appending an event in
the guest smoke test. Use the rebound kit for the full intended-host run.
[Smoke receipt](evidence/release-legacy-read-recovery/guest-smoke.json).

The repaired preview is `955b86227d2c04a648a508381511807786dc9631`, tree `ff8b5e69251ffc5ff1ff109e066347286261b53f`.
All 13 canonical quality gates and all four packaging checks passed on
this source. The first run passed the workspace tests and stopped when
the determinism gate could not find the isolated debug executable. After
linking that executable at the standard checkout path, the remaining
gates passed. The receipts cover 1,801 workspace tests and 143 consumer
tests. A subsequent package build matched all four preview files exactly.
[Canonical check receipts](evidence/release-read-recovery-canonical-check/canonical-check.tar.xz)
The resulting package passed all 91 independent read and standalone replay cases.
The previous package had five legacy read records missing a query universe.
The repair retains the rows needed to recompute the same failure.
The other 86 read records kept their original bytes.
[Repaired preview source](https://github.com/kallistoteles/behavior-ir-core/tree/955b86227d2c04a648a508381511807786dc9631) · [Independent read packet](evidence/release-legacy-read-recovery/independent-reads.tar.xz) · [Exact package](evidence/release-legacy-read-recovery/preview-package.tar.xz) · [Artifact checksums](evidence/release-legacy-read-recovery/SHA256SUMS)

The complete P1–P8 correspondence, timing and interruption on the intended
ext4 device, and independent final acceptance remain open. Prior measurements
and compiler comparisons retain their original source bindings.
[Qualification kit](evidence/release-read-recovery-deployment/qualification-kit.tar.xz) · [Deployment commands](evidence/release-read-recovery-deployment/DEPLOYMENT.md)
[Read replay evidence](release-conformance.md#legacy-read-query-failure-replay).

The device collector was rebuilt against this candidate’s release libraries.
It matched all 11 native recovery cases and rejected all three changed
recovery controls in quiesced snapshots. The actual interruption
campaign remains open. [Device capture kit](evidence/release-read-recovery-device-review/device-capture-kit.tar.xz) · [Snapshot rehearsal](evidence/release-legacy-read-recovery/device-rehearsal.json)
The current offline reviewer requires native capture for every listed physical
case and checks the legacy and v2 migration fixtures separately.
[Device review procedure](evidence/release-read-recovery-device-review/DEVICE-REVIEW.md) · [Verification](evidence/release-read-recovery-device-review/verification.json)

A fresh compiler build reproduced all four release assets. The source
inventory now binds the repaired tree to both build profiles. All 119
selected Session bodies match exactly. The 108 unique archived replay
bodies match after source-span normalization. [Current source inventory](evidence/release-read-recovery-correspondence/source-inventory.tar.xz) · [Compiler correspondence](evidence/release-read-recovery-correspondence/compiler-correspondence.tar.xz)

The exact package matched the previous preview in all 433 frozen public
cases. The external consumer passed 143 tests. The two independent
histories reproduced all 16 isolated checkpoints and 22 CLI replays. [Exact package comparison and prefix receipts](evidence/release-read-recovery-public-compatibility/public-compatibility.tar.xz)

The repaired overflow records survived four fresh Session recoveries
through the Journal. Failed writes and final flushes preserved the exact
response for retry, and the original Journal head did not advance.
[Session overflow recovery](release-session-restart.md#read-query-errors-across-process-restart)

The read repair now has kernel-checked retention laws and compiled checks
for fresh reads and both prepared replay routes.
[Read evidence correspondence](release-conformance.md#exact-retention-rule-for-a-failed-read-query)

The shipped Session refused an old exact head at all 18 tested read
interleavings. Fresh preparation at the new head reproduced the
independent original invocation. [Session head evidence](release-session-restart.md#session-establishment-on-a-moving-head)

The exact candidate preserved the selected Journal compiler bodies and
completed ten competing-writer and restart cases with all 20 command
occurrences. A composed kernel result binds the surviving event to its
original support under the documented storage premises.
[Current Journal evidence](release-journal-publication.md#serialized-publication-on-the-read-recovery-preview)

The exact read-recovery CLI passed the semantic and exit-status checks for
all 1,139 frozen language cases. Nine failure records add the exact query
universe and reproduce from that evidence. The other 1,130 responses match
byte for byte. The scoped comparison rebinds the archived compiler excerpts
to this candidate and identifies the three revised paths.
[Language checks](release-conformance.md#language-checks-on-the-read-recovery-preview)

## Earlier preview evidence

The preceding corrected v0.17.0 preview was `a654a15ee016754f1afd7bb98ba1cdd66a923f5b`, tree
`2e757a4734527cc6aaefed97de7172d145b59fc4`. It passed all 13 quality gates
and five release stages. The rebound kit reproduced the exact smoke
observations and original restart response. The original preview's
guest timings remain available for comparison.
[Corrected source and build](release-prefix-replay.md#historical-replay-after-a-legacy-source-relocation) ·
[Deployment kit](evidence/release-legacy-source-relocation/qualification-kit.tar.xz)

The earlier selected package at `3c5e126609f2c3785505667619fb3a4cffbfa5df`
remains the qualification baseline for the archived experiments. The
requirements below retain the source identities of those reports. The
original v0.17.0 preview has source-bound [language and reuse checks](release-conformance.md#language-correspondence-on-the-packaged-preview)
and [replay dependency checks](release-candidate.md#replay-dependency-correspondence-for-the-packaged-preview).

The corrected preview carries forward the 117 archived replay dependency
entries and 119 compiled Session bodies with their documented bindings.
The changed archive selector has its own native check and a
kernel-checked model. [Corrected replay source evidence](release-prefix-replay.md#archive-selection-correspondence-on-the-corrected-preview)

The complete Store compiler captures match for 2,425 original
items and localize the changed existing body to
`replay_behavior_with`. The complete Core captures match byte for
byte. [Whole Store compiler capture](release-prefix-replay.md#whole-store-compiler-capture-of-the-correction)

The corrected source inventory binds 71 Rust files, the default
resident and package compiler inputs, 19 schemas and the focused
legacy regression to that tree. [Corrected source inventory](release-conformance.md#source-inventory-of-the-corrected-preview)

The archived preview has a historical source-relocation compatibility
gap. The corrected candidate at `a654a15ee016754f1afd7bb98ba1cdd66a923f5b`
passed the regression and the canonical release check. Its matching
deployment kit retains the same frozen inputs and checks. [Legacy history reproduction](release-prefix-replay.md#historical-replay-after-a-legacy-source-relocation)

A complete canonical check also passed all 13 quality gates and five
release stages in one invocation. Its four distribution files match
the published corrected preview. [Canonical release check](release-candidate.md#full-canonical-check-of-the-corrected-preview)

The current endpoint recovered the exact original response and Journal
at all 16 process checkpoints. Both current builds reproduced the two
archived migration and continuation campaigns. The deployment verifier
refused the diagnostic host profile.
[Current lifecycle and migration evidence](release-deployment-lifecycle.md#restart-and-migration-recovery-on-the-read-recovery-preview)

Both current native builds reproduced all 14 archived kernel capacity
failures and seven new inode allocation failures. Retries and fresh
process recovery preserved the original results and Journal inventory.
[Storage exhaustion on the current preview](release-journal-publication.md#storage-exhaustion-on-the-read-recovery-preview)

Both current native builds reproduced the original recovery results on
all 280 archived ext4 images, including 144 incomplete-write images.
[Current archived interruption replay](release-journal-publication.md#archived-interruption-recovery-on-the-read-recovery-preview)

The current endpoint also ran both large frozen workloads on two guest
ext4 volumes with matched CPU placement and exact original products.
[Paired diagnostic timings](release-candidate.md#matched-guest-ext4-volumes-on-the-read-recovery-preview)

A dedicated trace of the same endpoint verified six measured sync calls
per operation. Both Journal and response-file syncs contribute to the
guest latency tail. The untraced 256-object runs reached 82.31 and
79.38 ms p95 with exact frozen products and recovery.
[Current synchronization timing](release-candidate.md#synchronization-on-the-read-recovery-preview)

The current native builds preserved accepted action and migration replies
through failed reads and final flushes. Continued work required the
current history checks.
[Recovery and continuation checks](release-session-restart.md#continuation-after-an-uncertain-recovery-read)

## Remaining work for release

Use the [current combined review](evidence/release-read-recovery-review/README.md) to verify that the
package, qualification results and device captures concern this candidate
and the same independently captured host profile.

Use the [current review package](evidence/release-legacy-read-recovery/preview-package.tar.xz) and attach the intended deployment results.

1. Run the five frozen trials on the intended deployment host and
   filesystem. Each trial must meet 65 ms p95. Run the interruption
   procedure on the intended storage device and compare recovered
   original results. [Rebound deployment kit](evidence/release-read-recovery-deployment/qualification-kit.tar.xz) · [Device procedure](release-journal-publication.md#evidence-from-the-deployment-device) · [Device capture kit](evidence/release-read-recovery-device-review/device-capture-kit.tar.xz)
2. Close P1–P8 on the exact shipped tree, including the remaining
   correspondence and physical storage premises. [Correspondence requirements](contracts/correspondence.md)
3. Reproduce the final build and qualification independently and record
   acceptance before merging or tagging the release. [Corrected release review](release-candidate.md#review-the-corrected-preview-and-deployment)

Run the intended-host campaign with the corrected build to determine
whether any further performance changes are needed. The guest comparison keeps the
same endpoint and observations and locates the latency tail in commit and
delivery on persistent storage. [Preview storage comparison](release-candidate.md#persistent-storage-and-the-preview-latency-tail)
The matched build comparison also places both release builds above
65 ms on the guest ext4 workload and below it on tmpfs. The preview
was faster in both adjacent ext4 comparisons.
[Matched build comparison](release-candidate.md#matched-timing-of-both-release-builds)

The packaged preview also refused 24 incomplete archive reads during
fresh Session establishment and established the original history after
each read recovered. [Archive read and retry cases](release-prefix-replay.md#session-establishment-after-an-archive-read-failure)

The corrected preview reproduced those 24 receipts and passed
36 additional read refusal and exact retry cases on the mixed-source
legacy Journal. [Corrected mixed-source recovery](release-prefix-replay.md#archive-read-recovery-on-the-corrected-mixed-source-preview)

The corrected mixed-source legacy history also established through a
schema migration and a target action. All 15 data ranges and 45
behavior replays matched, with both original replies reproduced after
reopening without an append. [Mixed-source migration evidence](release-prefix-replay.md#mixed-source-history-through-a-schema-migration)

The corrected host and package builds recovered the same 16
replies through a wire 0.4–0.8 Journal and matched every data
replay, behavior replay and command page across the 55 retained
intervals. [Profile composition evidence](release-deployment-lifecycle.md#five-wire-versions-on-the-corrected-release-build)

The current public operation matrix binds the corrected package's
24 CLI commands and 85 inventoried Store, Session and backend
methods to the applicable correspondence obligations. It records
the tested five-profile cases and the remaining native relations.
[Public operation matrix](release-operation-matrix.md)

The corrected package captures matched 72 earlier reuse and Journal
compiler excerpts. Both corrected native builds reproduced the
264-transition prepared-to-fallback campaign and its complete
observations. [Corrected prepared reuse evidence](release-prepared-views.md#prepared-reuse-on-the-corrected-v0170-preview)

## Correspondence remaining on the shipped preview

The release candidate is `955b86227d2c04a648a508381511807786dc9631`.
Every root remains open at release scope. Use the root obligations for
exact theorem, configuration and source-binding requirements.
[Correspondence contract](contracts/correspondence.md#expected-roots).

| Root | Verified on this candidate | Remaining required result |
| --- | --- | --- |
| P1 · Admission | The current package matched 143 archived module cases and 600 additional ordered-diagnostic cases across all five wire profiles. Six Lean roots cover the report given its collected diagnostics. [Admission diagnostics](release-conformance.md#admission-diagnostics-on-the-read-recovery-preview) | Establish the complete normalization and diagnostic relation for supported JSON, builders, requests, policies and migrations. |
| P2 · Reference execution | The independent read corpus reproduced 91 cases. The first-failure and retention laws have compiled guard checks. All 1,139 frozen language cases preserve their semantic result and exit status. [Language checks](release-conformance.md#language-checks-on-the-read-recovery-preview) | Relate native typed inputs and execution to the complete independent result and observations across every advertised construct and profile. |
| P3 · Preserved work | The exact canonical run passed its prepared-state and incremental-validation gates. Both current builds reproduced the 264-transition fallback campaign and matched 72 compiler excerpts. [Current prepared reuse](release-prepared-views.md#prepared-reuse-on-the-read-recovery-preview) · [Prepared candidate isolation](release-prepared-views.md#isolating-prepared-candidates-on-the-read-recovery-preview) | Establish native dependency completeness and the frame, invalidation and fallback laws for all reused facts and views. |
| P4 · Session | 119 selected compiled Session bodies match the established preview. The exact candidate recovered original read errors and refused obsolete continuations in its frozen prefix corpus. [Compiled bodies](release-conformance.md#shipped-source-after-the-legacy-read-repair) · [Prefix receipts](release-prefix-replay.md#isolated-prefixes-on-the-read-recovery-preview) · [Head-read interleavings](release-session-restart.md#session-establishment-on-a-moving-head) · [Recovery and continuation](release-session-restart.md#continuation-after-an-uncertain-recovery-read) | Prove complete establishment, preparation, acceptance and recovery composition over the public Session routes. |
| P5 · Repository | Seven compiled Journal bodies match exactly. Ten competing-writer schedules recovered the original response and command occurrences. The kernel checked the conditional persistence and retry laws. [Journal evidence](release-journal-publication.md#serialized-publication-on-the-read-recovery-preview) · [Kernel capacity checks](release-journal-publication.md#storage-exhaustion-on-the-read-recovery-preview) · [Archived interruption recovery](release-journal-publication.md#archived-interruption-recovery-on-the-read-recovery-preview) | Discharge the native repository and refresh premises for publication and retry. Qualify the actual interruption behavior on the intended device. |
| P6 · Observations and delivery | Four fresh recoveries delivered the same diagnostic response after partial write and flush failures. The current CLI regenerated 150 original envelopes and replayed 300 records. Both native builds restored all 300 original envelopes and reproduced 783 ordered comparisons. [Exact read delivery](release-session-restart.md#read-query-errors-across-process-restart) · [Observation reconstruction](release-conformance.md#invocation-observations-on-the-read-recovery-preview) | Establish complete original-byte and delivery correspondence for every observation and applicable failure path. |
| P7 · Prefix replay | The shipped CLI passed 106 immutable archive cases. The independent two-profile sequence passed 16 isolated checkpoints and 22 response replays. [Public corpus](release-conformance.md#public-compatibility-of-the-read-recovery-preview) · [Isolated checkpoints](release-prefix-replay.md#isolated-prefixes-on-the-read-recovery-preview) | Prove exact origin-to-endpoint reconstruction, authority, archival profile recognition and evidence checks across the full supported histories. |
| P8 · Composition | The exact package and paired compiler captures establish the common shipped source. The checked compositions cover selected recovery and preparation paths. [Compiler correspondence](release-conformance.md#shipped-source-after-the-legacy-read-repair) · [Restart laws](release-journal-publication.md#serialized-publication-on-the-read-recovery-preview) | Compose the closed P1–P7 relations across every supported entrypoint, continuation and delivery path. |

## Functional requirements

| Requirement | Source-bound evidence | What remains for acceptance |
|---|---|---|
| FR-001 Supported language and observable errors | The catalog covers 15 families, 71 Rust files and 19 schemas. The candidate matched 433 complete public CLI cases and completed a public Session lifecycle on each of the five wire versions. [Conformance and source inventory](release-conformance.md) · [Selected public callable coverage](coverage-index.md#public-callable-coverage-on-the-selected-source) · [Selected native execution coverage](coverage-index.md#native-execution-coverage-on-the-selected-source) · [Source-bound admission dispatch](release-conformance.md#exact-wire-dispatch-and-admission-stage-order) · [Corrected module admission](release-conformance.md#module-admission-on-the-corrected-release-package) · [Corrected-source language proof bindings](release-conformance.md#language-correspondence-on-the-corrected-candidate) · [Standalone read admission proof](release-conformance.md#standalone-read-decoding-and-admission) · [Migration decoding](release-conformance.md#migration-admission-and-ordered-structural-errors) | Compare complete results, errors and Safety outcomes for every admitted construct and attach applicable source correspondence. |
| FR-002 Exact semantics, observations and identities | The frozen operations compare all eight originals. The 10,000-case state property matched full reevaluation. The current action checks cover simultaneous assignment, intermediate overflow, phase order and discarded products on refusal. The ordinary and prepared paths also matched complete records and first failure across five resulting-state cases. [Resulting-state order](release-prepared-views.md#canonical-resulting-state-rows-and-first-failure) · [Reference query folds](release-conformance.md#reference-query-folds) · [Read projection proof](release-conformance.md#read-projection-order-and-failed-rows) · [Performance evidence](release-host-review.md) · [State property test](release-prefix-replay.md#fresh-process-replay-across-a-schema-change) · [Action ordering](release-conformance.md#action-ordering-and-first-failure) · [Checked integer evaluation](release-conformance.md#checked-integer-evaluation-and-ordered-sums) · [Selective evaluation and observed reads](release-conformance.md#selective-evaluation-and-observed-reads) · [Query predicates and resulting-state membership](release-conformance.md#query-predicates-and-resulting-state-membership) · [Exact rational bounds and explicit rounding](release-conformance.md#exact-rational-bounds-and-explicit-rounding) · [Derived values and observed reads](release-conformance.md#derived-values-and-their-observed-reads) · [First failure in uniqueness checks](release-conformance.md#uniqueness-and-first-failure-across-execution-modes) · [Independent transition comparison](release-conformance.md#independent-transition-comparison-on-the-corrected-package) | Complete numeric, first-error and ordered semantics correspondence for the full language and its original observations. |
| FR-003 Verified reuse and exact invalidation | Scoped native checks cover snapshot identity and promotion, selected dependency closure, prepared views and reference updates. The compiled checks connect retained replay to ordinary fallback, including fresh observation of creation's identity history. [Snapshot reuse](release-snapshot-reuse.md) · [Dependencies and fallback](release-dependency-closure.md#retained-replay-and-ordinary-fallback) · [Prepared views](release-prepared-views.md) · [Corrected-source prepared evidence](release-prepared-views.md#prepared-state-and-dependency-evidence-on-the-corrected-candidate) · [Invalidation](release-invalidation.md) · [Core retained invocation checks](release-session-recovery.md#core-checks-before-reusing-a-retained-invocation) · [Local ordered validation](release-prepared-views.md#local-validation-over-an-edited-child) · [Reference integrity before publication](release-reference-delta.md#reference-integrity-before-the-corrected-action-commit) · [Exact direct-selection count](release-prepared-views.md#exact-direct-selection-count-and-observations) · [Prepared view carry](release-prepared-views.md#prepared-view-carry-after-publication) · [Composed validation and carry](release-prepared-views.md#composed-validation-and-carry) | Establish the complete fact and view representation relation, including dependency completeness and the full reference path when reuse is unavailable. |
| FR-004 Shipped-source correspondence | Source-bound checks cover selected compiler routes on the candidate. A fresh kernel checked the composed recovery and delivery model. [Root obligations](contracts/correspondence.md) · [Corrected-source replay evidence](release-prefix-replay.md#replay-compiler-evidence-on-the-corrected-candidate) · [Corrected-source language proof bindings](release-conformance.md#language-correspondence-on-the-corrected-candidate) · [Recovery through delivery](release-session-restart.md#recovery-through-delivery) · [Session lifecycle on the exact preview](release-session-restart.md#session-lifecycle-correspondence-on-the-exact-v0170-preview) · [Store retry on the exact preview](release-session-restart.md#recognizing-an-accepted-store-event-on-the-exact-v0170-preview) · [Corrected-source commit and delivery](release-session-restart.md#commit-acceptance-through-delivery-on-the-corrected-candidate) · [Recovery support before commit](release-session-restart.md#recovery-support-before-commit-on-the-corrected-candidate) · [Corrected-source Session establishment](release-session-restart.md#session-establishment-and-origin-validation-on-the-corrected-candidate) · [Corrected-source restart authority](release-session-restart.md#recovery-authority-after-restart-on-the-corrected-candidate) · [Corrected-source delivery checks](release-session-protocol.md#delivery-and-exact-history-on-the-corrected-candidate) · [Compiler-wide source change audit](release-conformance.md#compiler-wide-impact-of-the-archived-replay-correction) | Close P1–P8 on this tree, including transitive representation, library and physical effect premises. |
| FR-005 Public admission and Session interface | The Rust facade exposes admission, preparation, acceptance, uncertainty, recovery and delivery. The five-version corpus exercised public entrypoints and checked older results without granting continuation. [Public Session lifecycle](release-conformance.md#public-session-lifecycle-across-wire-versions) · [One Journal across all five versions](release-deployment-lifecycle.md#one-journal-across-five-wire-versions) · [Upgrade from published v0.16.0 to the preview](release-deployment-lifecycle.md#upgrade-and-backup-restore-on-the-exact-v0170-preview) · [Session protocol](release-session-protocol.md) · [Source and response provenance](release-session-recovery.md#original-program-and-response-provenance-on-the-corrected-candidate) [Concurrent Session preparation on the preview](release-session-restart.md#journal-advancement-during-session-preparation-on-the-v0170-preview) | Close the admitted program and release evidence relation across the public authority paths in P1 and P4. |
| FR-006 Durable repository and recovery | The Linux Journal adapter has documented ownership, rename and sync premises. A source-derived Lean check ties the writer order to exact support preservation under those premises. [Writer and recovery proof](release-journal-publication.md#source-order-and-persistence-at-an-interruption) · [Corrected-source Journal evidence](release-journal-publication.md#journal-compiler-evidence-on-the-corrected-candidate) · [Exact reconstruction proof](release-journal-publication.md#reconstruction-after-reopening-a-journal) The candidate has source-bound publication checks, process exits, injected errors and exact fresh-process recovery. [Deployment runbook](../../docs/production.md) · [Journal publication evidence](release-journal-publication.md) · [Creation and first recovery](release-journal-publication.md#creation-and-first-recovery-after-journal-io-errors) [Versioned preview ext4 and disk-full recovery](release-journal-publication.md#guest-interruption-recovery-on-the-exact-v0170-preview) · [Restored Journal inventory on the exact preview](release-journal-publication.md#restored-journal-inventory-on-the-exact-v0170-preview) · [Fresh publication on the exact preview](release-journal-publication.md#fresh-store-publication-on-the-exact-v0170-preview) · [Serialized publication on the exact preview](release-journal-publication.md#serialized-journal-publication-on-the-exact-v0170-preview) · [Resident refresh after an uncertain predecessor](release-journal-publication.md#resident-journal-refresh-after-an-uncertain-predecessor) · [Historical field queries on the exact preview](release-journal-publication.md#historical-field-queries-on-the-exact-v0170-preview) · [Shared field-index buckets on the preview](release-journal-publication.md#shared-field-index-buckets-on-the-exact-v0170-preview) · [Historical reference intervals on the preview](release-journal-publication.md#historical-reference-intervals-on-the-exact-v0170-preview) · [Strict JSON reader on the preview](release-journal-publication.md#strict-json-reader-compatibility-on-the-exact-v0170-preview) [Historical row reads on the preview](release-journal-publication.md#historical-row-reads-on-the-exact-v0170-preview) · [Corrected Journal byte limit](release-journal-publication.md#encoded-size-limit-on-the-corrected-release) | Discharge the remaining P5 repository laws and exercise physical interruptions on the intended device and mount. |
| FR-007 History-backed command outbox | The archived intent route preserves the frozen command bag, and the 0.8 public Session fixture preserved both occurrences from one command-only event. [Archived command ordering](status-719-archived-intent-bag.md) · [Pinned pages and occurrence counting](release-prefix-replay.md#counting-command-occurrences-in-pinned-history) · [Restored Journal command pages](release-prefix-replay.md#paging-the-command-stream-after-restoring-a-journal) · [Historical snapshot and row checks](release-prefix-replay.md#checking-snapshots-against-their-original-state-positions) · [Public Session lifecycle](release-conformance.md#public-session-lifecycle-across-wire-versions) | Complete the outbox and identity relation across the applicable current and archived history paths. |
| FR-008 Independent origin and exact endpoint | The compiled prefix walk checks full parent and endpoint identities. The initial reconstruction checks retain exact live rows, used identities and historical declarations. [Archived CommandIntents uniqueness replay](release-conformance.md#archived-commandintents-uniqueness-replay) · [Replay starting world](release-prefix-replay.md#reconstructing-the-initial-world-for-replay) · [Corrected-source replay evidence](release-prefix-replay.md#replay-compiler-evidence-on-the-corrected-candidate) · [Corrected-source Session establishment](release-session-restart.md#session-establishment-and-origin-validation-on-the-corrected-candidate) The action write stage checks old fields against the original rows and checks exact reconstructed and stored versions. [Replay field writes](release-prefix-replay.md#applying-an-archived-actions-field-writes) The lifecycle paths check archived creation and removal results and advance only after exact completion. [Replay lifecycle](release-prefix-replay.md#applying-lifecycle-changes-and-advancing-replay) Per-call action validation reuse requires the same live record allocation and an accepted range check. [Replay validation reuse](release-prefix-replay.md#reusing-validation-of-the-same-immutable-action-record) Migration fixtures passed all selected intervals for data, behavior and reference-index replay. Reference replay checks the original sorted delta and compares touched and endpoint buckets at their historical positions. [Reference replay](release-prefix-replay.md#rebuilding-the-historical-reference-index) The compiled migration projection checks changed keys, exact parent observations, stored versions and schema advancement. [Data migration](release-prefix-replay.md#reconstructing-a-migration-under-its-target-schema) Behavior migration re-execution checks ordered outcomes, migrated values and exact historical preparation. [Behavior migration](release-prefix-replay.md#re-executing-the-archived-migration) Archived actions rederive parent facts and require exact decisions, observations and standalone reproduction. [Behavior action replay](release-prefix-replay.md#re-executing-the-archived-action) Archived policy checks preserve the genesis policy, original authorization reference and historical validation purpose. [Archived policy](release-prefix-replay.md#checking-the-original-policy-and-authorization) [Prefix replay](release-prefix-replay.md) · [Store replay authority checks](release-prefix-replay.md#historical-invocation-authority-across-native-backends) · [Exact Session endpoint checks](release-prefix-replay.md#exact-session-and-command-endpoints-across-sibling-histories) · [Historical migration authority checks](release-prefix-replay.md#historical-migration-authority-after-verifier-upgrades) · [Continuation from v0.12.0 Store history](release-prefix-replay.md#continuing-genuine-v0120-store-history) · [Pinned replay during migration](release-prefix-replay.md#pinned-replay-during-a-concurrent-schema-migration) [Historical row reads on the preview](release-journal-publication.md#historical-row-reads-on-the-exact-v0170-preview) · [Independent isolated-prefix comparison](release-prefix-replay.md#independent-state-reconstruction-at-isolated-prefixes) | Complete P7 across archived behavior, evidence policies and physical support. The host supplies its independent origin and expected head. |
| FR-009 LegacySync and existing trust | The selected candidate uses the existing public Session completion path and recorded policy boundaries. All three controlled guest campaigns completed the frozen LegacySync operation and compared its original products. [Frozen workload](inputs/performance.json) · [Session preparation and authorization](release-session-preparation.md) | Establish that every advertised operation and recovery path preserves these guarantees in P8. |
| FR-010 Output failures preserve original results | The public matrix rejected all 25 final flush failures and retried byte-exact delivery. The compiled checks distinguish write/flush failure, preserving the original receipt and undelivered state. [Public Session lifecycle](release-conformance.md#public-session-lifecycle-across-wire-versions) · [Delivery checks](release-session-protocol.md) · [Corrected-source delivery checks](release-session-protocol.md#delivery-and-exact-history-on-the-corrected-candidate) · [Corrected-source commit and delivery](release-session-restart.md#commit-acceptance-through-delivery-on-the-corrected-candidate) · [Recovery support before commit](release-session-restart.md#recovery-support-before-commit-on-the-corrected-candidate) · [Journal advancement during delivery](release-session-restart.md#journal-advancement-during-delivery) · [Delivery and subsequent preparation on the preview](release-session-restart.md#delivery-and-next-preparation-on-the-exact-v0170-preview) · [Combined publication and delivery failures](release-deployment-lifecycle.md#combined-publication-and-delivery-failures) · [Corrected-candidate failure matrix](release-deployment-lifecycle.md#composed-failure-runs-on-the-corrected-candidate) · [Migration recovery across profile changes](release-deployment-lifecycle.md#migration-recovery-across-program-and-profile-changes) · [Binary64 scaling checks](release-conformance.md#binary64-scaling-in-diagnostic-payloads) · [Binary64 rounding checks](release-conformance.md#binary64-rounding-in-diagnostic-payloads) · [Binary64 layout checks](release-conformance.md#binary64-digit-packing-and-layout-in-diagnostic-payloads) · [Replay response composition](release-conformance.md#complete-replay-comparison-response) · [Packaged replay delivery](release-conformance.md#invocation-replay-and-delivery-on-the-release-cli) · [Partial CLI output and retry](release-conformance.md#partial-output-and-retry-on-the-frozen-cli) · [Read delivery across migration](release-session-restart.md#original-read-delivery-after-a-schema-and-program-migration) · [Observation support interruption](release-journal-publication.md#noncommitting-observation-support-across-io-and-process-failures) | Close P6 across every original observation, byte encoder and supported delivery/recovery route. |
| FR-011 Final quality and reproducibility | Stage 720 and both fresh checkouts passed all 13 canonical gates. The offline Nix release check reproduced all four qualified files byte for byte. [Fresh quality](release-candidate.md#candidate-verification) A separate restored build reproduced all four package files byte for byte. The integrated review reran eight scoped correctness packets and the native recovery checks from a fresh clone. [GitHub source review](release-candidate.md#review-the-exact-release-source) · [Download and verify the exact package](release-candidate.md#download-the-candidate-package) [Exact-source qualification](status-720-archive-release-qualification.md) · [Exact-preview downstream tests](release-conformance.md#consumer-compatibility-on-the-exact-v0170-preview) · [Hosted release reproduction](release-candidate.md#check-out-the-exact-v0170-preview) · [Restored build](evidence/release-candidate-source/build-result.json) | Reproduce final source proofs and all required deployment checks independently. |
| FR-012 Complete operation and lifecycle costs | The frozen trials record resident work, establishment and recovery, with separate diagnostic/audit work and prefix memory and storage. The production campaign binds the ordered cells and original products. [Performance inputs](inputs/performance.json) · [Lifecycle results](release-deployment-lifecycle.md) · [Selected-source lifecycle matrix](release-deployment-lifecycle.md#composed-failure-runs-on-the-selected-candidate) · [Admission cost runs](release-deployment-lifecycle.md#program-and-policy-admission-costs) · [Standalone read admission costs](release-deployment-lifecycle.md#standalone-read-admission-costs) · [Program and policy preparation costs](release-deployment-lifecycle.md#program-and-policy-preparation-costs) · [Observation and identity cost runs](release-deployment-lifecycle.md#cost-of-the-original-observations-and-identity-checks) · [Publication timings](release-deployment-lifecycle.md#identity-work-inside-publication) · [Migration lifecycle timings](release-deployment-lifecycle.md#migration-recovery-across-program-and-profile-changes) | Qualify the intended host and complete the remaining uncertainty and delivery-failure measurements listed in the input contract. |
| FR-013 Owned resources and retained failures | The release record retains misses and bounded run receipts. The handoff restores a separately owned checkout from a verified archive. [Qualification record](status-720-archive-release-qualification.md) · [Release restore instructions](release-candidate.md#reproduce-the-candidate) | Confirm resource and artifact ownership, retained failures and closed process fences across the final independent run. |
| FR-014 Current-source acceptance assessment | This page maps every functional requirement and success criterion to the selected source and its evidence. [Detailed task ledger](tasks.md) | Record final acceptance only after the open implementation, proof, deployment and reproduction requirements pass. |

## Success criteria

| Criterion | Verdict on the frozen candidate | Required evidence |
|---|---|---|
| SC-001 Whole supported surface | Open | Per-construct complete comparison and applicable closed P1–P8 roots on the shipped tree. [Inventory](coverage-index.md) · [Root obligations](contracts/correspondence.md) |
| SC-002 Canonical quality and compatibility | Passed on the read recovery preview | All 13 canonical gates and four packaging checks passed for `955b86227d2c04a648a508381511807786dc9631`. The logs retain the initial debug-executable path error and the successful resumed gates. The four rebuilt files matched the published preview. [Exact canonical receipts](evidence/release-read-recovery-canonical-check/canonical-check.tar.xz) |
| SC-003 Interruption, concurrency and exact retry | Open | Complete declared schedule coverage and device interruption qualification under the advertised storage premises. The competing-process trials each published one event and recovered its original response and command occurrences exactly. Frozen native recovery also matched all 34 archived action block cuts. The migration replay matched 164 archived images across the two Journal formats. The approval-required fixture matched another 82 images. [Required approval](release-journal-publication.md#migration-with-required-approval) · [Approval-required restore and continuation](release-deployment-lifecycle.md#continuing-after-recovery-of-a-migration-that-required-approval) · [Migration images](release-journal-publication.md#archived-migration-images-in-both-journal-formats) · [Block-cut replay](release-journal-publication.md#archived-ext4-block-cuts-on-the-frozen-candidate) [Competing Session processes](release-journal-publication.md#competing-session-processes) · [Shared action and migration recovery ID](release-journal-publication.md#one-recovery-id-across-different-operation-kinds) · [Observation support interruption](release-journal-publication.md#noncommitting-observation-support-across-io-and-process-failures) · [Journal advancement during delivery](release-session-restart.md#journal-advancement-during-delivery) · [Repeated support barriers](release-journal-publication.md#completing-a-retained-support-barrier-on-retry) · [Predecessor barrier before successor publication](release-journal-publication.md#completing-the-predecessor-barrier-before-the-next-write) · [Backup and restore on the exact preview](release-deployment-lifecycle.md#upgrade-and-backup-restore-on-the-exact-v0170-preview) · [Device receipt review](release-journal-publication.md#evidence-from-the-deployment-device) · [Deployment runbook](../../docs/production.md) |
| SC-004 Discriminating controls | Open | Exact-source controls for every required correspondence and composition boundary. The published subsets include changed dependencies, old heads, checked receipts and inconsistent timing. [Dependency controls](release-dependency-closure.md) · [Recovery controls](release-session-restart.md#recovery-through-delivery) · [Corrected-source restart authority](release-session-restart.md#recovery-authority-after-restart-on-the-corrected-candidate) · [Host review controls](release-host-review.md) |
| SC-005 p95 ≤ 65 ms per frozen resident cell | The exact read-recovery preview passed 2 of 5 guest ext4 trials. [Current measurements](release-candidate.md#full-guest-rehearsal-of-the-read-recovery-preview) | Run all five measured trials on the intended supported host with eight warmups and 128 samples per trial. Preserve earlier guest misses and report establishment and recovery separately. [Frozen inputs](inputs/performance.json) · [Independent review of a saved campaign](release-candidate.md#review-the-corrected-preview-and-deployment) |
| SC-006 Independent reproduction | Open | Fresh native quality and the full locked Nix release check completed. Independent end-to-end validation of the final source, proofs, deployment assumptions and original outcomes remains open. [Candidate restore and package verification](release-candidate.md#reproduce-the-candidate) · [Consolidated release review](release-candidate.md#run-the-consolidated-release-review) · [Latest evidence review](evidence/release-frozen-review/README.md) · [Pinned evidence reproduction](release-candidate.md#reproduce-the-pinned-release-evidence) |
