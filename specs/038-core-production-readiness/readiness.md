# Current production-readiness assessment

**Production release remains on hold.** The corrected v0.17.0 preview is
`a654a15ee016754f1afd7bb98ba1cdd66a923f5b`, tree
`2e757a4734527cc6aaefed97de7172d145b59fc4`. Use the
[release acceptance matrix](release-acceptance.md) and
[task ledger](tasks.md) for the complete requirements.

| Release gate | Verified evidence | Remaining decision evidence |
| --- | --- | --- |
| Quality and compatibility | One invocation passed all 13 canonical gates and five release stages on the corrected source. Its four output files match the published package. [Canonical release check](release-candidate.md#full-canonical-check-of-the-corrected-preview) · [Legacy recovery](release-prefix-replay.md#archive-read-recovery-on-the-corrected-mixed-source-preview) | Retain the package and verify the full release evidence independently. |
| Resident latency and lifecycle | On the corrected preview, two of five frozen trials met 65 ms p95 on guest ext4. The campaign matched 3,721 original products, 682 complete observations, six no-append cold restarts and 16 lifecycle prefix recoveries. [Preview deployment rehearsal](release-candidate.md#full-frozen-guest-rehearsal-of-the-versioned-preview) | Meet 65 ms p95 in every frozen trial on the intended host and storage and reproduce the original products and recovery results. |
| Storage interruption | The corrected source's collector matched all 11 native recovery rehearsals. [Device kit](evidence/release-legacy-source-relocation/device-capture-kit.tar.xz) | Qualify actual interruption on the intended device and retain the independent receipts. |
| Whole-source correspondence | The corrected source inventory and complete compiler comparison are bound to this tree. [Source inventory](release-conformance.md#source-inventory-of-the-corrected-preview) · [Compiler comparison](release-prefix-replay.md#whole-store-compiler-capture-of-the-correction) | Close the applicable P1–P8 roots on the final shipped tree. [Required relations](contracts/correspondence.md#expected-roots) |
| Independent acceptance | A fresh download of the published kit reproduced the corrected package and its scoped guest evidence. [Audit command](#reproduce-the-decision-inputs) | Independently assess the full P1–P8 correspondence and deployment qualification, then record acceptance for the exact shipped tree. |

The earlier qualification baseline at `3c5e126609f2c3785505667619fb3a4cffbfa5df`
retains its own package, latency results and recovery evidence.
[Earlier package and build](release-candidate.md#review-the-exact-release-source)

The fixture-corrected predecessor `02936f349569b0e466331d2ed6f23a57bb824734` retains its package, clean rebuild
and controlled guest results. [Earlier package](release-candidate.md#package-with-the-consumer-fixture-correction) · [Earlier guest matrix](release-candidate.md#guest-rehearsal-for-the-fixture-corrected-kit)

## Release closeout

Use the corrected build's
[deployment kit](evidence/release-legacy-source-relocation/qualification-kit.tar.xz)
for the intended-host run. Verify the archive using the
[manifest](evidence/release-legacy-source-relocation/manifest.json) and follow its
`DEPLOYMENT.md`. The timing run needs a dedicated ext4 test volume
with 20 GiB available. Keep the separately captured host profile beside
the result directories.

The corrected preview produced the following guest results.

| Frozen trial | Guest p95 | 65 ms gate |
| --- | ---: | --- |
| 2 objects, 8 events | 36.581 ms | Pass |
| 256 objects, 8 events | 100.998 ms | Miss |
| 2 objects, 128 events | 32.281 ms | Pass |
| 256 objects, 128 events | 86.200 ms | Miss |
| 256 objects, 8 events again | 84.130 ms | Miss |

[Corrected guest receipt](release-candidate.md#full-guest-rehearsal-of-the-corrected-preview) · [Earlier selected-candidate receipt](evidence/release-backend-predecessor-deployment/report.json)

1. Run the five frozen trials on the intended host. If a trial misses,
   use its measured phases to target the work responsible for the miss.
2. On the intended storage configuration, complete the interruption and
   recovery checks on the dedicated test volume.
3. Close the remaining actual-source relations and have the exact package,
   correspondence and deployment results independently accepted together.
4. Qualify the final versioned commit, then use the ordinary main branch
   and annotated release tag workflow. [Main integration preview](release-candidate.md#main-integration-preview-for-the-next-release) · [Corrected deployment kit](evidence/release-legacy-source-relocation/qualification-kit.tar.xz)

[Corrected deployment kit](evidence/release-legacy-source-relocation/qualification-kit.tar.xz) · [Corrected device capture kit](evidence/release-legacy-source-relocation/device-capture-kit.tar.xz) · [Acceptance matrix](release-acceptance.md)

## Check the deployment host

Download the corrected [deployment kit](evidence/release-legacy-source-relocation/qualification-kit.tar.xz)
and follow its `DEPLOYMENT.md`. Capture the expected host and mount
profile separately, then run qualification on the intended ext4 volume.
The runner checks the endpoint and pinned runtime and starts with the
21-product smoke case and exact restart.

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
| P1 Admission and normalization | [Migration admission](release-conformance.md#migration-admission-and-ordered-structural-errors) | T039 open. Complete native representation and exact diagnostics across supported wire, read, request and authority inputs. |
| P2 Exact reference execution | [Compiled action order and first failure](release-conformance.md#action-ordering-and-first-failure) | T040 open. Complete native expression, action, read and migration semantics with all original observations. |
| P3 Preserved work | [Prepared views and dependency evidence](release-prepared-views.md) · [Ordered aggregate fallback](release-prepared-views.md#ordered-aggregate-and-membership-fallback) · [Selected-source row observation reuse](release-prepared-views.md#prepared-row-observations-on-the-selected-source) | T041 open. Complete reuse and invalidation relation over the actual indexes, dependencies and reference fallback. |
| P4 Session | [Recovery authority and Session establishment](release-session-restart.md) · [Migration continuation on the selected source](release-session-restart.md#continuing-after-migration-delivery) · [Migration reconciliation on the selected source](release-migration-restart.md#recognition-and-continuation-on-the-selected-source) | T042 open. Complete native continuation, acceptance and reconciliation authority across supported Session routes. |
| P5 Repository and durability | [Journal publication and device procedure](release-journal-publication.md) · [Restored inventory](release-journal-publication.md#restored-journal-inventory-and-the-expected-endpoint) · [Exact predecessor check](release-journal-publication.md#exact-predecessor-across-memory-and-journal) | T043 open. Complete backend publication and recovery correspondence under the declared storage premises. |
| P6 Original observations and delivery | [Delivery checks on the frozen CLI](release-conformance.md#partial-output-and-retry-on-the-frozen-cli) · [Migration byte delivery](release-session-protocol.md#fragmented-migration-delivery-and-interrupted-flush) · [Selected-source invocation observations](release-conformance.md#exact-retained-invocation-observations-on-the-selected-source) | T044 open. Complete native construction and delivery of all eight original observations and their identities. |
| P7 Origin-to-endpoint replay | [Pinned replay during migration](release-prefix-replay.md#pinned-replay-during-a-concurrent-schema-migration) · [Historical read replay](release-prefix-replay.md#historical-read-replay-authority) · [Replay counter correspondence](release-candidate.md#replay-counter-correspondence) · [Replay dependency correspondence](release-candidate.md#replay-dependency-correspondence-for-the-packaged-preview) | T045 open. Complete native replay of the archived prefix and its dependencies under the required authority. |
| P8 Whole-operation composition | [Selected migration composition](release-deployment-lifecycle.md#cross-profile-and-approved-migration-recovery-on-the-selected-source) | T046 open. Compose the applicable closed P1–P7 relations across all advertised operations and recovery paths. |

The current public operation matrix binds the corrected package's
24 CLI commands and 85 inventoried Store, Session and backend
methods to the applicable correspondence obligations. It records
the tested five-profile cases and the remaining native relations.
[Public operation matrix](release-operation-matrix.md)

## Reproduce the decision inputs

From the Core evidence checkout, verify the selected candidate with:

```sh
python3 -B specs/038-core-production-readiness/evidence/release-predecessor-closeout/verify-selected-candidate.py
```

The audit verifies the uninterrupted release check and cross-checks its
four assets against the earlier package and independent rebuild. It
also rechecks the frozen guest workloads and restarts, downstream
test results, snapshot recovery, the recorded ext4 interruption
and disk-full results, the controlled lifecycle matrix, the [selected
public coverage](coverage-index.md#public-callable-coverage-on-the-selected-source),
the cross-profile and approved migration checks, the main integration
preview, its deployment kit, its [scoped source proofs](release-candidate.md#scoped-source-proofs-on-the-versioned-preview)
and its [full release check](release-candidate.md#full-release-check-on-the-versioned-preview),
and the worker placement comparison.

Pass `--dist /path/to/dist` to compare all four files in an extracted
v0.17.0 preview or archived v0.16.0 distribution. The audit uses the
release manifest's commit to select the matching checked build.
Pass `--lean /path/to/lean` to recheck the 138
scoped predecessor, prepared-row, migration and invocation statements with
Lean 4.30.0. Pass `--inspect-images` to reconstruct the 102
guest ext4 prefixes with `e2fsck` and inspect their files with
`debugfs`. The basic audit needs Python 3.11 or later. These
additional checks use scratch files.

To include new host results in the same review, supply
`--deployment CAMPAIGN EXPECTED_PROFILE` and
`--device-evidence DEVICE_EVIDENCE`. Use the separate profile saved before
the timing run and the output from the device capture kit.

Exit 2 means the evidence verified and the production decision remains on
hold. Exit 1 means evidence verification failed. Closing the release still
requires the intended-host workload and interruption results, the eight
whole-source relations and independent final acceptance.

[Current decision receipt](evidence/release-predecessor-closeout/decision.json) · [Uninterrupted release check](evidence/release-selected-full-check/full-release-check.tar.xz) · [Independent rebuild](evidence/release-predecessor-closeout/rebuild-manifest.json)

## Qualification history

The earlier readiness page retains the chronological stages and their
original measurements. [Archived readiness assessment](https://github.com/kallistoteles/behavior-ir-core/blob/e1afdb84847dbae8aa0c303c5550c97733f5be37/specs/038-core-production-readiness/readiness.md)
