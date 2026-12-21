# Current production-readiness assessment

**Production release remains on hold.** The selected Core source is
`02936f349569b0e466331d2ed6f23a57bb824734` and the tree is
`d4a12eaccdc7dd1d1d3c3466aeb2e36d9050641b`. The [release acceptance matrix](release-acceptance.md)
and [detailed tasks](tasks.md) retain the full requirements.

| Release gate | Verified on the selected source | Remaining decision evidence |
| --- | --- | --- |
| Quality and compatibility | All 13 canonical gates passed. The instrumented check reproduced 1,798 workspace tests, 143 consumer tests and 433 complete CLI cases. [Quality](release-candidate.md#candidate-verification) · [Measured coverage](coverage-index.md#execution-coverage-of-the-frozen-candidate) | Close the applicable source correspondence and discriminating controls. |
| Resident latency and lifecycle | The selected build passed 2 of the five frozen trials on guest ext4. The run kept 3,721 original products, 682 complete observations, 6 resident restarts and 16 lifecycle recoveries. [Deployment campaign](release-candidate.md#run-the-frozen-campaign-on-the-deployment-host) | On the intended host and storage, meet 65 ms p95 on each frozen trial and reproduce the original products and recovery results. |
| Storage interruption | The offline review checked 286 archived recovery receipts. [Device procedure and archive scope](release-journal-publication.md#evidence-from-the-deployment-device) | Qualify interruption and exact recovery on the intended storage. |
| Independent acceptance | The locked package was reproduced and later source-bound evidence was reviewed. [Reproduction and review](release-candidate.md#reproduce-the-candidate) | Independently assess the complete shipped source, closed proofs and deployment results together. |

The tested package at `02936f349569b0e466331d2ed6f23a57bb824734` includes the consumer fixture correction and passes the full release workflow. The new local rehearsal ran on this exact source. The six historical guest campaigns below retain source `5d4e3c5a577e9419ea7337163afbbe7a9889e3ef`. [Selected guest timings](release-candidate.md#guest-rehearsal-for-the-fixture-corrected-kit) [Checked package and exact source](release-candidate.md#package-with-the-consumer-fixture-correction)

## Latency on the selected source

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

The links identify scoped evidence on the preceding runtime tree. Each full
obligation remains open. [Required relations and premises](contracts/correspondence.md#expected-roots)

| Root | Verified scope | Remaining work |
| --- | --- | --- |
| P1 Admission and normalization | [Migration admission](release-conformance.md#migration-admission-and-ordered-structural-errors) | T039 open. Complete native representation and exact diagnostics across supported wire, read, request and authority inputs. |
| P2 Exact reference execution | [Compiled action order and first failure](release-conformance.md#action-ordering-and-first-failure) | T040 open. Complete native expression, action, read and migration semantics with all original observations. |
| P3 Preserved work | [Prepared views and dependency evidence](release-prepared-views.md) | T041 open. Complete reuse and invalidation relation over the actual indexes, dependencies and reference fallback. |
| P4 Session | [Recovery authority and Session establishment](release-session-restart.md) · [Migration continuation on the selected source](release-session-restart.md#continuing-after-migration-delivery) | T042 open. Complete native continuation, acceptance and reconciliation authority across supported Session routes. |
| P5 Repository and durability | [Journal publication and device procedure](release-journal-publication.md) | T043 open. Complete backend publication and recovery correspondence under the declared storage premises. |
| P6 Original observations and delivery | [Delivery checks on the frozen CLI](release-conformance.md#partial-output-and-retry-on-the-frozen-cli) | T044 open. Complete native construction and delivery of all eight original observations and their identities. |
| P7 Origin-to-endpoint replay | [Pinned replay during migration](release-prefix-replay.md#pinned-replay-during-a-concurrent-schema-migration) | T045 open. Complete native replay of the archived prefix and its dependencies under the required authority. |
| P8 Whole-operation composition | [One Journal across five wire versions](release-deployment-lifecycle.md#one-journal-across-five-wire-versions) | T046 open. Compose the applicable closed P1–P7 relations across all advertised operations and recovery paths. |

## Reproduce the decision inputs

The offline audit binds the candidate package, endpoint and frozen
workload, reproduces five evidence summaries, and rejects an earlier
passing endpoint, a relabeled endpoint, a dropped repeated trial
and a claimed pass after measured misses.

```sh
python3 -B evidence/release-readiness-decision/readiness-audit.py --repo /path/to/evidence-checkout \
    --dist /path/to/corrected-candidate-package
```

[Audit result](evidence/release-readiness-decision/results.json) ·
[Release acceptance](release-acceptance.md)

## Qualification history

The earlier readiness page retains the chronological stages and their
original measurements. [Archived readiness assessment](https://github.com/kallistoteles/behavior-ir-core/blob/e1afdb84847dbae8aa0c303c5550c97733f5be37/specs/038-core-production-readiness/readiness.md)
