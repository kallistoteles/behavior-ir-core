# Current production-readiness assessment

**Production release remains on hold.** The repaired v0.17.0 preview is the current review candidate.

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

The rebuilt endpoint matched 21 original products and two complete observations
and recovered the exact response after restart without appending an event in
the guest smoke test. Use the rebound kit for the full intended-host run.
[Smoke receipt](evidence/release-legacy-read-recovery/guest-smoke.json).

The five frozen trials must each meet p95 ≤ 65 ms on the intended host.
[Deployment kit](evidence/release-read-recovery-deployment/qualification-kit.tar.xz)
[Release acceptance](release-acceptance.md) · [Read replay evidence](release-conformance.md#legacy-read-query-failure-replay)

The device collector was rebuilt against this candidate’s release libraries.
It matched all 11 native recovery cases and rejected all three changed
recovery controls in quiesced snapshots. The actual interruption
campaign remains open. [Device capture kit](evidence/release-read-recovery-device-review/device-capture-kit.tar.xz) · [Snapshot rehearsal](evidence/release-legacy-read-recovery/device-rehearsal.json)

A fresh compiler build reproduced all four release assets. The source
inventory now binds the repaired tree to both build profiles. All 119
selected Session bodies match exactly. The 108 unique archived replay
bodies match after source-span normalization. [Current source inventory](evidence/release-read-recovery-correspondence/source-inventory.tar.xz) · [Compiler correspondence](evidence/release-read-recovery-correspondence/compiler-correspondence.tar.xz)

The exact package matched the previous preview in all 433 frozen public
cases. The external consumer passed 143 tests. The two independent
histories reproduced all 16 isolated checkpoints and 22 CLI replays. [Exact package comparison and prefix receipts](evidence/release-read-recovery-public-compatibility/public-compatibility.tar.xz)

## Acceptance status on the current candidate

The reviewed Python wheel is built from Behavior revision
`5b71b57fa0a4e1c56ed6dbe8f430d3f27abc40f5`. The complete Behavior release check passed.
The installed CLI matches the reviewed Core binary byte for byte, and both
GitHub drafts provide the same frozen qualification kit. The offline Core
review returned `hold`.
[DH preview](https://github.com/kallistoteles/behavior-ir/releases/tag/untagged-f5fcdde12a39cd8d0baa) ·
[Behavior release receipt](evidence/release-read-recovery-safety-coverage/behavior-release-check.json) ·
[Cross-package verification](evidence/release-read-recovery-review/published-preview-chain.json).

| Criterion | Current evidence | Outstanding evidence |
| --- | --- | --- |
| SC-001 Whole supported surface | The [current correspondence table](release-acceptance.md#correspondence-remaining-on-the-shipped-preview) binds the scoped results to the shipped source. | All eight complete native correspondence roots remain open. |
| SC-002 Quality and compatibility | Core passed 13 canonical gates and four packaging checks. The exact rebuild matched all four preview files, and the full Behavior gate passed for the wheel above. | This criterion has passing evidence for the frozen preview. |
| SC-003 Interruption, concurrency and retry | The candidate reproduced the archived native recovery and competing-writer outcomes. [Recovery evidence](release-acceptance.md#success-criteria). | Run the authorized physical storage interruption campaign on the intended device. |
| SC-004 Discriminating controls | The published controls cover selected dependency, history, proof and timing cases. [Control coverage](release-acceptance.md#success-criteria). | Qualify the controls for every remaining source correspondence and composition boundary. |
| SC-005 Resident latency | Two of five trials met 65 ms p95 on guest ext4. The three misses were 82.57, 83.64 and 79.00 ms p95. [Exact guest results](release-candidate.md#full-guest-rehearsal-of-the-read-recovery-preview). | Run all five frozen trials on the intended host, with eight warmups and 128 samples per trial. Each trial must meet 65 ms p95. |
| SC-006 Independent reproduction | A separate build reproduced the distribution, and the offline reviewer verified the exact package and qualification kit. | Independently reproduce and accept the shipped source, full correspondence and intended-host evidence together. |

[Full functional requirements and decision evidence](release-acceptance.md) ·
[Operational handoff](release-handoff.md).

## Earlier qualification runs

The preceding corrected v0.17.0 preview was
`a654a15ee016754f1afd7bb98ba1cdd66a923f5b`, tree
`2e757a4734527cc6aaefed97de7172d145b59fc4`. Use the
[release acceptance matrix](release-acceptance.md) and
[task ledger](tasks.md) for the complete requirements.

That preview’s deployment plan starts by selecting the intended Linux host and a
dedicated ext4 test volume. Use the same corrected package for timing,
storage recovery, and independent review. The guest rehearsal passed
two of five timing trials. The 65 ms p95 gate applies separately to
each intended-host trial. Full P1–P8 correspondence and independent
final acceptance are still open.
[Deployment procedure](#check-the-deployment-host) · [Evidence review](#reproduce-the-decision-inputs)

| Release gate | Verified evidence | Remaining decision evidence |
| --- | --- | --- |
| Quality and compatibility | One invocation passed all 13 canonical gates and five release stages on the corrected source. Its four output files match the published package. [Canonical release check](release-candidate.md#full-canonical-check-of-the-corrected-preview) · [Legacy recovery](release-prefix-replay.md#archive-read-recovery-on-the-corrected-mixed-source-preview) | Retain the package and verify the full release evidence independently. |
| Resident latency and lifecycle | On the corrected preview, two of five frozen trials met 65 ms p95 on guest ext4. The campaign matched 3,721 original products, 682 complete observations, six no-append cold restarts and 16 lifecycle prefix recoveries. [Corrected deployment rehearsal](release-candidate.md#full-guest-rehearsal-of-the-corrected-preview) · [Corrected-source synchronization timing](release-candidate.md#synchronous-storage-on-the-corrected-preview) | Meet 65 ms p95 in every frozen trial on the intended host and storage and reproduce the original products and recovery results. |
| Storage interruption | The corrected source's collector matched all 11 native recovery rehearsals. [Device kit](evidence/release-legacy-source-relocation/device-capture-kit.tar.xz) | Qualify actual interruption on the intended device and retain the independent receipts. |
| Whole-source correspondence | The corrected source inventory and complete compiler comparison are bound to this tree. [Source inventory](release-conformance.md#source-inventory-of-the-corrected-preview) · [Compiler comparison](release-prefix-replay.md#whole-store-compiler-capture-of-the-correction) | Close the applicable P1–P8 roots on the final shipped tree. [Required relations](contracts/correspondence.md#expected-roots) |
| Independent acceptance | A fresh download of the published kit reproduced the corrected package and its scoped guest evidence. [Audit command](#reproduce-the-decision-inputs) | Independently assess the full P1–P8 correspondence and deployment qualification, then record acceptance for the exact shipped tree. |

The earlier qualification baseline at `3c5e126609f2c3785505667619fb3a4cffbfa5df`
retains its own package, latency results and recovery evidence.
[Earlier package and build](release-candidate.md#review-the-exact-release-source)

The fixture-corrected predecessor `02936f349569b0e466331d2ed6f23a57bb824734` retains its package, clean rebuild
and controlled guest results. [Earlier package](release-candidate.md#package-with-the-consumer-fixture-correction) · [Earlier guest matrix](release-candidate.md#guest-rehearsal-for-the-fixture-corrected-kit)

## Release closeout

Use the current [qualification kit](evidence/release-read-recovery-deployment/qualification-kit.tar.xz) on the intended host and
follow the [deployment commands](evidence/release-read-recovery-deployment/DEPLOYMENT.md). Preserve the separately
captured host profile with the reviewed results on independent storage. Use the
[device capture kit](evidence/release-read-recovery-device-review/device-capture-kit.tar.xz) for the physical interruption campaign.

1. Run the five frozen trials on the intended host and ext4 volume. Each
   trial must meet 65 ms p95 and reproduce the frozen products and recovery.
2. Complete the interruption and recovery checks on the intended storage
   configuration using the dedicated test volume.
3. Close the remaining actual-source relations and have the exact package,
   correspondence and deployment results independently accepted together.
4. Qualify the final versioned commit, then use the ordinary main branch
   and annotated release tag workflow.
[Acceptance matrix](release-acceptance.md)

## Check the deployment host

Capture the expected host and mount profile separately from the kit and
result directories before timing. The runner checks the endpoint and
pinned runtime and starts with the 21-product smoke case and exact restart.
[Qualification procedure](evidence/release-read-recovery-deployment/DEPLOYMENT.md)

## Review the corrected build

The full corrected guest campaign reproduced every original product
and all 22 process restarts. Two of five timed trials met the 65 ms
p95 target. The three 256-object trials measured 101.00, 86.20 and
84.13 ms. The combined reviewer checked these results and 11 native
recovery rehearsals against the same guest profile.
[Corrected guest results](release-candidate.md#full-guest-rehearsal-of-the-corrected-preview) · [Deployment review instructions](release-candidate.md#review-the-corrected-preview-and-deployment)

## Earlier guest latency comparisons

The historical comparison below covers the preceding runtime tree. [Earlier guest matrix](release-candidate.md#guest-rehearsal-for-the-fixture-corrected-kit)

The earlier selected build also passed all 16 controlled action and
migration recovery schedules at 256 objects. Fresh processes
recovered the original replies and Journal inventory after faults
at 1, 8, 32 and 128 operations. [Selected-source lifecycle matrix](release-deployment-lifecycle.md#composed-failure-runs-on-the-selected-candidate)

Values are p95 in milliseconds. Each measured trial has eight warmups
and 128 observations. The two 256-object, eight-event trials are distinct
positions in the frozen run.

| Guest campaign | 2 objects, 8 events | 256 objects, 8 events | 2 objects, 128 events | 256 objects, 128 events | 256 objects, 8 events again | At or below 65 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Data volume, initial | 23.973 | 70.135 | 23.173 | 62.928 | 58.630 | 4/5 |
| Data volume, repeat | 24.091 | 73.206 | 24.302 | 82.785 | 65.776 | 2/5 |
| Data volume, observed | 24.607 | 68.355 | 25.052 | 80.644 | 62.250 | 3/5 |
| Root volume, initial | 73.908 | 93.308 | 23.105 | 57.111 | 62.953 | 3/5 |
| Root volume, repeat | 33.986 | 97.190 | 23.735 | 85.767 | 85.502 | 2/5 |
| Data volume, latest | 56.097 | 82.652 | 48.510 | 69.224 | 68.738 | 2/5 |

The first 256-object, eight-event trial missed in all six corrected
guest campaigns. Its p95 ranged from 68.355 to
97.190 ms. [Frozen workload and threshold](inputs/performance.json) ·
[Latest data-volume replay](release-candidate.md#full-guest-data-volume-campaign-after-cache-cleanup)

The two guest passes with highest p95 of 61.422
and 63.063 ms belong to
`42003d56d72d38ef83177634b52a956372626cd4`. Each passed all five
trials for its own endpoint. [Original guest pass](evidence/release-host-review/guest-host-review.json) ·
[Packaged guest pass](evidence/release-host-review/packaged-host-review.json)

## Actual-source correspondence

The corrected compiler comparison covers the complete Core and Store captures. The source inventory records the files, schemas and entry points that the proofs must cover. [Corrected compiler comparison](release-prefix-replay.md#whole-store-compiler-capture-of-the-correction) · [Corrected source inventory](release-conformance.md#source-inventory-of-the-corrected-preview)

The linked reports identify their checked source and scoped results. Each full
obligation remains open. [Required relations and premises](contracts/correspondence.md#expected-roots)

| Root | Verified scope | Remaining work |
| --- | --- | --- |
| P1 Admission and normalization | [Corrected module admission](release-conformance.md#module-admission-on-the-corrected-release-package) · [Migration admission](release-conformance.md#migration-admission-and-ordered-structural-errors) | T039 open. Complete native representation and exact diagnostics across supported wire, read, request and authority inputs. |
| P2 Exact reference execution | [Compiled action order and first failure](release-conformance.md#action-ordering-and-first-failure) · [Independent transition comparison](release-conformance.md#independent-transition-comparison-on-the-corrected-package) | T040 open. Complete native expression, action, read and migration semantics with all original observations. |
| P3 Preserved work | [Prepared views and dependency evidence](release-prepared-views.md) · [Ordered aggregate fallback](release-prepared-views.md#ordered-aggregate-and-membership-fallback) · [Corrected snapshot reuse and fallback](release-snapshot-reuse.md) | T041 open. Complete reuse and invalidation relation over the actual indexes, dependencies and reference fallback. |
| P4 Session | [Recovery authority and Session establishment](release-session-restart.md) · [Migration continuation on the selected source](release-session-restart.md#continuing-after-migration-delivery) · [Migration reconciliation on the selected source](release-migration-restart.md#recognition-and-continuation-on-the-selected-source) | T042 open. Complete native continuation, acceptance and reconciliation authority across supported Session routes. |
| P5 Repository and durability | [Journal publication and device procedure](release-journal-publication.md) · [Corrected Journal byte limit](release-journal-publication.md#encoded-size-limit-on-the-corrected-release) · [Restored inventory](release-journal-publication.md#restored-journal-inventory-and-the-expected-endpoint) · [Exact predecessor check](release-journal-publication.md#exact-predecessor-across-memory-and-journal) | T043 open. Complete backend publication and recovery correspondence under the declared storage premises. |
| P6 Original observations and delivery | [Delivery checks on the frozen CLI](release-conformance.md#partial-output-and-retry-on-the-frozen-cli) · [Migration byte delivery](release-session-protocol.md#fragmented-migration-delivery-and-interrupted-flush) · [Selected-source invocation observations](release-conformance.md#exact-retained-invocation-observations-on-the-selected-source) | T044 open. Complete native construction and delivery of all eight original observations and their identities. |
| P7 Origin-to-endpoint replay | [Pinned replay during migration](release-prefix-replay.md#pinned-replay-during-a-concurrent-schema-migration) · [Historical read replay](release-prefix-replay.md#historical-read-replay-authority) · [Replay counter correspondence](release-candidate.md#replay-counter-correspondence) · [Replay dependency correspondence](release-candidate.md#replay-dependency-correspondence-for-the-packaged-preview) · [Independent isolated-prefix comparison](release-prefix-replay.md#independent-state-reconstruction-at-isolated-prefixes) | T045 open. Complete native replay of the archived prefix and its dependencies under the required authority. |
| P8 Whole-operation composition | [Corrected five-profile composition](release-deployment-lifecycle.md#five-wire-versions-on-the-corrected-release-build) | T046 open. Compose the applicable closed P1–P7 relations across all advertised operations and recovery paths. |

The current public operation matrix binds the corrected package's
24 CLI commands and 85 inventoried Store, Session and backend
methods to the applicable correspondence obligations. It records
the tested five-profile cases and the remaining native relations.
[Public operation matrix](release-operation-matrix.md)

## Reproduce the decision inputs

The [current combined review](evidence/release-read-recovery-review/README.md) checks the exact
read-recovery package, the 13 canonical gates and four packaging checks,
and the pinned qualification and device kits. Supply the intended-host
resident and lifecycle results, the independently captured profile and
the device captures when available. It keeps release acceptance open
until the remaining correspondence and independent review are complete.

### Earlier corrected preview review

From the Core evidence checkout, review the corrected preview and
compare all four distribution files against the corrected package.

```sh
spec=specs/038-core-production-readiness
python3 -B "$spec/evidence/release-legacy-source-relocation/review-release.py" \
  --dist /path/to/corrected-dist
```

The reviewer needs Python 3.11 or later and the four archives and
manifest in its evidence directory. Omit `--dist` to check the packaged
distribution alone. Exit 2 means the evidence was verified and
production remains on hold. Exit 1 means evidence verification failed.
[Corrected archive inventory and reviewer](release-candidate.md#review-the-corrected-preview-and-deployment)

For the complete canonical run, extract `canonical-check.tar.xz` into
a fresh directory. Review its original log and compare the same
distribution. The expected receipt records 13 passing gates, five
release stages, 1,799 workspace tests and 143 separate consumer tests.

```sh
python3 -B /path/to/canonical-check/review-release-check.py \
  /path/to/canonical-check /path/to/corrected-dist
```

[Canonical archive manifest](evidence/release-corrected-canonical-check/manifest.json) · [Canonical archive](evidence/release-corrected-canonical-check/canonical-check.tar.xz)

The preceding corrected preview's combined reviewer can also read
its deployment results with the profile independently captured before timing.

```sh
python3 -B "$spec/evidence/release-legacy-source-relocation/review-release.py" \
  --dist /path/to/corrected-dist \
  --deployment /path/to/resident /path/to/lifecycle /path/to/expected-deployment.json \
  --device-evidence /path/to/device-cases
```

A positive `ready_for_independent_deployment_review` requires all five
trials at or below 65 ms p95 and complete physical interruption
evidence from that deployment. Full P1–P8 correspondence and independent
final acceptance still govern the release decision.
[Release acceptance](release-acceptance.md#remaining-work-for-release)

## Qualification history

The earlier selected candidate has a separate
[consolidated verifier](release-candidate.md#run-the-consolidated-release-review)
and [decision receipt](evidence/release-predecessor-closeout/decision.json).
Its deployment options apply to that candidate's archive layout.

The earlier readiness page retains the chronological stages and their
original measurements. [Archived readiness assessment](https://github.com/kallistoteles/behavior-ir-core/blob/e1afdb84847dbae8aa0c303c5550c97733f5be37/specs/038-core-production-readiness/readiness.md)
