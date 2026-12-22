# Current production-readiness assessment

**Production release remains on hold.** The release candidate is the v0.17.0
preview at `57a6f053087b26e554daf79c4617479dbc2022bc`, tree
`acf696bfce094e11b2af31ffe2f3fb80326d4efc`. Use the
[release acceptance matrix](release-acceptance.md) and
[task ledger](tasks.md) for the complete requirements.

| Release gate | Verified on the v0.17.0 preview | Remaining decision evidence |
| --- | --- | --- |
| Quality and compatibility | All 13 canonical gates and five release stages passed. A fresh exact build matched the four distribution files. The published Behavior consumer passed its paired Python and full workflow suites against the preview. [Exact preview build](release-candidate.md#full-release-check-on-the-versioned-preview) · [Downstream consumer](release-conformance.md#consumer-compatibility-on-the-exact-v0170-preview) | Reproduce final quality and correspondence checks for the approved release tree. |
| Resident latency and lifecycle | Two of five frozen trials met 65 ms p95 on guest ext4. The campaign matched 3,721 original products, 682 complete observations, six no-append cold restarts and 16 lifecycle prefix recoveries. [Preview deployment rehearsal](release-candidate.md#full-frozen-guest-rehearsal-of-the-versioned-preview) | Meet 65 ms p95 in every frozen trial on the intended host and storage and reproduce the original products and recovery results. |
| Storage interruption | The preview has guest ext4 interruption and disk-full evidence. The portable collector reproduced 11 recovery cases and saved the actual native replies. [Guest interruption checks](release-journal-publication.md#guest-interruption-recovery-on-the-exact-v0170-preview) · [Device capture kit](release-journal-publication.md#capture-recovery-on-the-intended-device) | Qualify interrupted publication and exact recovery on the intended device. |
| Independent acceptance | The source-bound preview evidence can be reproduced through the consolidated audit. [Audit command](#reproduce-the-decision-inputs) | Independently assess the full P1–P8 correspondence and deployment qualification, then record acceptance for the exact shipped tree. |

The earlier qualification baseline at `3c5e126609f2c3785505667619fb3a4cffbfa5df`
retains its own package, latency results and recovery evidence.
[Earlier package and build](release-candidate.md#review-the-exact-release-source)

The fixture-corrected predecessor `02936f349569b0e466331d2ed6f23a57bb824734` retains its package, clean rebuild
and controlled guest results. [Earlier package](release-candidate.md#package-with-the-consumer-fixture-correction) · [Earlier guest matrix](release-candidate.md#guest-rehearsal-for-the-fixture-corrected-kit)

## Release closeout

Use the v0.17.0 preview and its matching kit for the intended-host run.
The [downloadable deployment kit](evidence/release-integration-deployment-preview/deployment-preview.tar.xz)
measures the complete LegacySync operation, verifies the original products
and checks recovery. Check the [archive digest](evidence/release-integration-deployment-preview/manifest.json)
before extraction. For a fresh host, the Nix runtime paths are in
`qualification-kit/nix-runtime-paths.txt` inside the nested
`qualification-kit.tar.xz` under `staging/`. Realise those paths from the
approved Nix cache or store, then follow the outer `DEPLOYMENT.md`. The
timing run needs a dedicated ext4 test volume with 20 GiB available.
Keep the independently captured host profile beside the run directory.

The guest results for the selected predecessor remain available for comparison.

| Frozen trial | Guest p95 | 65 ms gate |
| --- | ---: | --- |
| 2 objects, 8 events | 32.542 ms | Pass |
| 256 objects, 8 events | 77.055 ms | Miss |
| 2 objects, 128 events | 23.526 ms | Pass |
| 256 objects, 128 events | 73.361 ms | Miss |
| 256 objects, 8 events again | 70.769 ms | Miss |

[Selected-candidate guest receipt](evidence/release-backend-predecessor-deployment/report.json) · [Matched staging-sync comparison](release-candidate.md#matched-staged-file-synchronization-comparison)

The selected build also passed all 16 controlled action and migration
recovery schedules at 256 objects, with faults at the 1, 8, 32 and 128
operation points. Each fresh process recovered the original reply and
left the Journal inventory intact. [Selected-source lifecycle matrix](release-deployment-lifecycle.md#composed-failure-runs-on-the-selected-candidate)

1. Run the five frozen trials on the intended host. If a trial misses,
   use its measured phases to target the work responsible for the miss.
2. On the intended storage configuration, complete the interruption and
   recovery checks on the dedicated test volume.
3. Close the remaining actual-source relations and have the exact package,
   correspondence and deployment results independently accepted together.
4. Qualify the final versioned commit, then use the ordinary main branch
   and annotated release tag workflow. [Main integration preview](release-candidate.md#main-integration-preview-for-the-next-release) · [Versioned deployment kit](release-candidate.md#frozen-deployment-workload-for-the-versioned-preview)

[Preview deployment kit](release-candidate.md#frozen-deployment-workload-for-the-versioned-preview) · [Device procedure](release-journal-publication.md#evidence-from-the-deployment-device) · [Acceptance matrix](release-acceptance.md)

## Check the deployment host

On the intended Linux host, download the [deployment archive](evidence/release-integration-deployment-preview/deployment-preview.tar.xz)
and [host preflight script](inputs/preflight-release-host.py). Provision
the pinned Nix runtime using the kit's instructions. Run the preflight
against an existing directory on the dedicated ext4 test volume.

```sh
python3 -B preflight-release-host.py deployment-preview.tar.xz \
  /path/on/dedicated/ext4 --host-label your-host \
  --worker-cpu 4 --controller-cpus 6 7 > expected-deployment.json
```

Choose CPU IDs available on the target host. On exit 0, pass
`expected-deployment.json` to the full runner in the kit's
`DEPLOYMENT.md`. The preflight checks the archive, mount, CPU placement,
pinned runtime and available storage, then runs the frozen smoke and
fresh restart in a temporary directory on the test volume. The smoke
checks 21 original products and exact recovery without appending.
The full campaign measures the five resident trials and all lifecycle
prefixes. The interruption procedure exercises the intended device.

## Versioned release preview

The v0.17.0 preview passed all 13 canonical quality gates and reproduced all
four distribution assets. In its full guest campaign, 2 of
five timed trials passed 65 ms p95. All original products and recovery
outcomes matched. Use the kit bound to this exact preview for its
intended-host run. [Versioned guest rehearsal](release-candidate.md#full-frozen-guest-rehearsal-of-the-versioned-preview) · [Versioned kit](release-candidate.md#frozen-deployment-workload-for-the-versioned-preview)

The repeat after disk cleanup also passed two of five trials. The
three 256-object trials measured 76.34–92.99 ms p95. All original
products and restart checks matched. [Repeat guest rehearsal](release-candidate.md#frozen-guest-rehearsal-after-storage-cleanup)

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

The versioned preview has an additional optimized compiler correspondence check. [Packaged compiler correspondence](release-candidate.md#compiler-correspondence-for-the-packaged-preview)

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
