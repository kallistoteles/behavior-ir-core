# Stage 176 — Hosted checks and exact replay-draft qualification

Draft PR 42 passed the repository and consumer gates. Its exact source also reproduced all 546 complete observations, the archived 3,029 products, and the five original replies after fresh-process recovery. Three of the four resident workload cells met both diagnostic latency targets. The first 256-object, 128-step cell missed the median target at 52.50 ms. [Draft PR 42](https://github.com/kallistoteles/behavior-ir-core/pull/42) · [Hosted run](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48474930657) · [Independent audit](evidence/draft176/audit.json)

## Exact source

Both hosted jobs checked out the same GitHub merge commit. Its tree equals the tested draft tree and its two parents are the selected Stage 160 commit and the draft. The unchanged repository gate finished 13 stages with 2,002 Rust pass occurrences, 42 Python checks, and 34 pre-existing ignored occurrences. The separate consumer job recorded 143 Rust pass occurrences. Both jobs report zero failures. [Hosted evidence and merge-tree binding](evidence/draft176/hosted.json)

The local release build used the published, formatted Rust sources from PR 42, including the regression under its test configuration. It reused the byte-verified, unaffected Core and Verify libraries and rebuilt Store, Engine, Models and the uninstrumented endpoint with the pinned compiler and linker. The original Stage 165 harness and archived independent expected products bound both release subjects. [Draft tree](https://github.com/kallistoteles/behavior-ir-core/tree/480d633c3c7efd66dd86507ca86881a6d2e93e9f) · [Build and frozen inputs](evidence/draft176/archive-index.json)

## Complete resident workload

Each resident cell used eight warmups and 128 samples. The smoke used two measured operations. Product latency includes request decoding, preparation, recoverable journal commit and the requested reply's actual write and sync. Full original observation materialization, independent reference work and their timings are recorded separately. All runs used private tmpfs. [Diagnostic profile](evidence/draft176/diagnostic-profile.json) · [Matrix](evidence/draft176/matrix.json)

| Objects | Initial events | Product p50 / p95 | Audit included p50 / p95 | Cold recovery |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 8 | 6.52 / 7.02 ms | 61.74 / 63.47 ms | 0.67 s |
| 256 | 8 | 47.95 / 55.51 ms | 222.52 / 247.37 ms | 12.68 s |
| 2 | 128 | 6.64 / 7.67 ms | 62.76 / 69.67 ms | 1.22 s |
| 256 | 128 | 52.50 / 61.88 ms | 237.36 / 269.94 ms | 23.04 s |

The expected product manifests come from the already published Stage 165 freeze. The independent recheck also reconstructed the bundle and event identities from the retained bodies. It compared each complete candidate observation with its separate ordinary reference, including the original Safety outcome, and verified every fresh receiver delivered the exact reply without appending an event. [Independent archive comparison](evidence/draft176/independent.json) · [Identity and duration audit](evidence/draft176/audit.json)

## Long-cell confirmation

The 256-object, 128-step case was repeated with the selected Stage 160 binary and the exact draft binary in a declared order. Both arms used the original 128-sample workload and produced the exact 812 archived files.

| Arm | Product p50 / p95 | Cold recovery |
| --- | ---: | ---: |
| Stage 160 | 51.40 / 58.76 ms | 26.19 s |
| PR 42 draft | 50.71 / 58.29 ms | 23.00 s |

Both arms exceeded the 50 ms median target in the repeat. The draft saved 3.19 seconds on cold recovery and had a 0.69 ms lower operational median in this pair. Together with Stage 175, the draft has repeatable cold-recovery evidence. The 256-object resident median still has inadequate margin. Stage 160 stays the qualification baseline and PR 42 is the reviewed candidate with hosted and scoped exactness evidence. [Paired raw receipts](evidence/draft176/archive-index.json) · [Initial cold-recovery study](status-175-replay-action-digest.md)

Source-level P7 and P8 composition and the required physical storage and lifecycle gates remain open. The fresh ext4 admission check found about 0.95 GiB free on the root filesystem against 8 GiB required, about 3.56 GiB free on the data filesystem against 3.73 GiB required, and two expired recorded allocations. The physical run did not start. [Physical admission](evidence/draft176/admission.json) · [Readiness ledger](readiness.md)
