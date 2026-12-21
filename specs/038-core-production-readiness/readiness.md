# Current production-readiness assessment

**Production release remains on hold.** The selected Core source is
`02936f349569b0e466331d2ed6f23a57bb824734` and the tree is
`d4a12eaccdc7dd1d1d3c3466aeb2e36d9050641b`. The [release acceptance matrix](release-acceptance.md)
and [detailed tasks](tasks.md) retain the full requirements.

| Release gate | Verified on the selected source | Remaining decision evidence |
| --- | --- | --- |
| Quality and compatibility | The selected source passed all 13 canonical gates, including 1,798 workspace tests and 143 consumer tests. Its clean rebuild reproduced 433 complete public CLI cases. [Checked package](release-candidate.md#package-with-the-consumer-fixture-correction) · [Clean rebuild](release-candidate.md#rebuild-the-fixture-corrected-candidate) | Close the applicable source correspondence and discriminating controls. Use the checked backend contract correction when the ecosystem adopts the candidate. [Public model consumer](release-conformance.md#public-behavior-model-consumer) |
| Resident latency and lifecycle | The selected build passed 2 of the five frozen trials on guest ext4. The run kept 3,721 original products, 682 complete observations, 6 resident restarts and 16 lifecycle recoveries. [Deployment campaign](release-candidate.md#run-the-frozen-campaign-on-the-deployment-host) | On the intended host and storage, meet 65 ms p95 on each frozen trial and reproduce the original products and recovery results. |
| Storage interruption | The earlier offline review checked 286 archived recovery receipts. The selected source recovered from actual kernel write errors on a bounded private filesystem. [Storage-full recovery](release-journal-publication.md#recovery-when-the-filesystem-is-full) [Device procedure and archive scope](release-journal-publication.md#evidence-from-the-deployment-device) | Qualify interruption and exact recovery on the intended storage. |
| Independent acceptance | The locked package was reproduced and later source-bound evidence was reviewed. [Reproduction and review](release-candidate.md#reproduce-the-candidate) | Independently assess the complete shipped source, closed proofs and deployment results together. |

The tested package at `02936f349569b0e466331d2ed6f23a57bb824734` includes the consumer fixture correction and passes the full release workflow. The new local rehearsal ran on this exact source. The six historical guest campaigns below retain source `5d4e3c5a577e9419ea7337163afbbe7a9889e3ef`. [Selected guest timings](release-candidate.md#guest-rehearsal-for-the-fixture-corrected-kit) [Checked package and exact source](release-candidate.md#package-with-the-consumer-fixture-correction)

The one-line predecessor check has a separate checked candidate at
`3c5e126609f2c3785505667619fb3a4cffbfa5df`. Its package, native checks and scoped
proof are available in the candidate record. Deployment qualification
and the overall release decision remain open.
[Backend predecessor candidate](release-journal-publication.md#exact-predecessor-across-memory-and-journal) · [Exact-candidate deployment kit and guest rehearsal](release-candidate.md#deployment-kit-for-the-exact-predecessor-check-candidate)

## Release closeout

Use the selected build and the published qualification kit on the intended
production host with its storage. The existing kit measures the complete
LegacySync operation, verifies the original products and checks recovery.
The latest guest result for the selected build was:

| Frozen trial | Guest p95 | 65 ms gate |
| --- | ---: | --- |
| 2 objects, 8 events | 34.500 ms | Pass |
| 256 objects, 8 events | 90.796 ms | Miss |
| 2 objects, 128 events | 41.954 ms | Pass |
| 256 objects, 128 events | 86.171 ms | Miss |
| 256 objects, 8 events again | 86.760 ms | Miss |

[Frozen endpoint storage diagnostic](release-candidate.md#disk-backed-and-memory-backed-diagnostic)

1. Run the five frozen trials on the intended host. If a trial misses,
   use its measured phases to target the work responsible for the miss.
2. On the intended storage configuration, complete the interruption and
   recovery checks on the dedicated test volume.
3. Close the remaining actual-source relations and have the exact package,
   correspondence and deployment results independently accepted together.

[Qualification kit](release-candidate.md#run-the-frozen-campaign-on-the-deployment-host) · [Device procedure](release-journal-publication.md#evidence-from-the-deployment-device) · [Acceptance matrix](release-acceptance.md)

## Earlier guest latency comparisons

The historical comparison below covers the preceding runtime tree. [Latest guest matrix](release-candidate.md#guest-rehearsal-for-the-fixture-corrected-kit)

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

The linked reports identify their checked source and scoped results. Each full
obligation remains open. [Required relations and premises](contracts/correspondence.md#expected-roots)

| Root | Verified scope | Remaining work |
| --- | --- | --- |
| P1 Admission and normalization | [Migration admission](release-conformance.md#migration-admission-and-ordered-structural-errors) | T039 open. Complete native representation and exact diagnostics across supported wire, read, request and authority inputs. |
| P2 Exact reference execution | [Compiled action order and first failure](release-conformance.md#action-ordering-and-first-failure) | T040 open. Complete native expression, action, read and migration semantics with all original observations. |
| P3 Preserved work | [Prepared views and dependency evidence](release-prepared-views.md) · [Ordered aggregate fallback](release-prepared-views.md#ordered-aggregate-and-membership-fallback) | T041 open. Complete reuse and invalidation relation over the actual indexes, dependencies and reference fallback. |
| P4 Session | [Recovery authority and Session establishment](release-session-restart.md) · [Migration continuation on the selected source](release-session-restart.md#continuing-after-migration-delivery) | T042 open. Complete native continuation, acceptance and reconciliation authority across supported Session routes. |
| P5 Repository and durability | [Journal publication and device procedure](release-journal-publication.md) · [Restored inventory](release-journal-publication.md#restored-journal-inventory-and-the-expected-endpoint) | T043 open. Complete backend publication and recovery correspondence under the declared storage premises. |
| P6 Original observations and delivery | [Delivery checks on the frozen CLI](release-conformance.md#partial-output-and-retry-on-the-frozen-cli) · [Migration byte delivery](release-session-protocol.md#fragmented-migration-delivery-and-interrupted-flush) | T044 open. Complete native construction and delivery of all eight original observations and their identities. |
| P7 Origin-to-endpoint replay | [Pinned replay during migration](release-prefix-replay.md#pinned-replay-during-a-concurrent-schema-migration) · [Historical read replay](release-prefix-replay.md#historical-read-replay-authority) | T045 open. Complete native replay of the archived prefix and its dependencies under the required authority. |
| P8 Whole-operation composition | [One Journal across five wire versions](release-deployment-lifecycle.md#one-journal-across-five-wire-versions) | T046 open. Compose the applicable closed P1–P7 relations across all advertised operations and recovery paths. |

## Reproduce the decision inputs

From the root of the Core evidence checkout, run:

```sh
python3 -B specs/038-core-production-readiness/evidence/release-readiness-decision/current-readiness.py --repo .
```

The audit uses evidence from `24944450080956ca84e217179861324b92242701`. It restores the
selected source, checks the package and locked rebuild, and recomputes
the five guest latency trials and recovery prefixes. It rechecks the
storage-full and migration handoff evidence, then reproduces six newer
packets covering ordered aggregate fallback, storage timing isolation,
restored Journal inventory, raw device receipts, lifecycle failure and
migration byte delivery. It also reproduces the Behavior model comparison,
the original backend manifest failure and the complete corrected
consumer run from their pinned receipts.

Pass `--dist /path/to/candidate/dist` to check a separately extracted
four-file distribution. With `--lean /path/to/lean` and Lean 4.30.0,
it also runs the twelve scoped inventory and byte-delivery theorems
through a fresh kernel. The result marks these proofs as fresh replays.
Without that option, the audit verifies their recorded results.

Exit 2 means the evidence verified and the production decision remains
on hold. Exit 1 means evidence verification failed. The published package
and the separately rebuilt distribution gave the same decision. The
audit matched 3,721 original guest products and 22 restarts. Two of
five guest trials passed the 65 ms p95 gate. The intended host and
storage qualification, the eight whole-source relations and
independent final acceptance remain open.

[Current audit result](evidence/release-readiness-decision/current-results.json) · [Earlier audit](evidence/release-readiness-decision/readiness-audit.py) · [Earlier result](evidence/release-readiness-decision/results.json)

## Qualification history

The earlier readiness page retains the chronological stages and their
original measurements. [Archived readiness assessment](https://github.com/kallistoteles/behavior-ir-core/blob/e1afdb84847dbae8aa0c303c5550c97733f5be37/specs/038-core-production-readiness/readiness.md)
