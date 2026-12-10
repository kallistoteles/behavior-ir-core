# Stage 191 — PR 46 resident and recovery qualification

PR 46 is the candidate for the remaining release qualification. Both hosted checks passed on its exact tree. The four resident cells met the 50 ms p50 and 100 ms p95 thresholds on tmpfs, and the original observations matched throughout. PR 45 is the comparison baseline. The candidate includes the indexed migration replay measured in Stage 189. [Draft PR 46](https://github.com/kallistoteles/behavior-ir-core/pull/46) · [Hosted CI](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48506943359) · [Migration replay results](status-189-migration-replay-index.md)

| Population | Initial history | PR 45 p50 / p95 | PR 46 p50 / p95 | PR 46 cold recovery |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 8 | 6.31 / 6.69 ms | 6.57 / 7.08 ms | 0.61 s |
| 256 | 8 | 47.74 / 53.13 ms | 46.70 / 50.90 ms | 10.59 s |
| 2 | 128 | 6.48 / 7.38 ms | 6.37 / 6.87 ms | 1.09 s |
| 256 | 128 | 49.08 / 55.75 ms | 47.19 / 50.95 ms | 18.85 s |

Each resident cell has eight warmups and 128 samples. The complete timed interval covers request decoding, preparation, publication and response delivery through the diagnostic filesystem. Complete observation checking and the independent reference arms have separately recorded intervals. PR 45 and PR 46 ran at different times. The registration of PR 46 as the next qualification candidate rests on observed acceptance margins and exact output, with the paired migration result providing the migration-specific timing evidence. [Independent matrix audit](evidence/qualify191/audit.json)

The independent audit matched 546 complete original observation pairs, 3,029 original files and all five fresh-process recovery replies. Reopening kept the original history and appended no record. At 256 objects and 128 initial records, establishment took 9.07 seconds. The lifecycle receipts retain the operation spans, memory and storage separately from the warm-operation quantiles. [Frozen workload, raw samples and recovery records](evidence/qualify191/archive-index.json)

The exact source build binds the changed replay implementation and the unchanged linked runtime to PR 46. The separate integration test is pinned to the same Git tree and was part of hosted CI. The regenerated source inventory binds the 15 tracked families and formats 0.4–0.8. The first inventory run stopped because a test pin shadowed the digest helper. The corrected run verifies the same frozen inputs and separately records the new integration test outside the runtime inventory. Semantic coverage still requires the source correspondence per family. [Source inventory](evidence/qualify191/coverage-candidate-summary.json)

The original physical admission is still closed because both disk floors are unmet and both allocations have expired. Complete source correspondence, the physical release gate and integrated lifecycle qualification remain open. [Original physical preflight](evidence/qualify191/physical-admission.json) · [Readiness ledger](readiness.md)
