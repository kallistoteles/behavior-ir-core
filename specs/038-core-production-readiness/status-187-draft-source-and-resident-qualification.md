# Stage 187 — Exact PR 45 resident and source coverage checks

The exact PR 45 build passed all four resident latency targets on diagnostic tmpfs. The independent audit matched 3,029 files to the frozen original manifests, checked 546 complete observations, reconstructed the journal identities, and reproduced five original replies after reopening in fresh processes without appending an event. [Independent matrix audit](evidence/qualify187/audit.json) · [Draft PR 45](https://github.com/kallistoteles/behavior-ir-core/pull/45)

## Resident transactions

| Objects | Starting history | p50 | p95 |
| ---: | ---: | ---: | ---: |
| 2 | 8 | 6.31 ms | 6.69 ms |
| 2 | 128 | 6.48 ms | 7.38 ms |
| 256 | 8 | 47.74 ms | 53.13 ms |
| 256 | 128 | 49.08 ms | 55.75 ms |

Each cell contributed 128 timed operations after eight warmups. The interval includes request decoding, preparation, durable-publication calls, and reply delivery calls through the diagnostic filesystem. Independent reference work and full observation audits have separate recorded intervals. The earlier PR 44 run reached 46.57 ms p50 and 56.09 ms p95 on the longest cell. The two resident runs were separated in time. The paired Stage 186 measurements are the comparison for cold recovery. [Frozen workload, raw timings and retained manifests](evidence/qualify187/archive-index.json) · [Paired recovery comparison](status-186-immutable-action-replay.md)

All five fresh recoveries returned the exact reply bytes. The two large cases recovered in 10.14 s and 19.32 s. The exact files checked in the fresh runs include the invocation, bundle, commit arguments, transition record, before and after history references, full post-state and original Safety outcomes. [Native history audit](evidence/qualify187/native-audit.json)

## Coverage and current decision

The source inventory now binds the actual PR 45 commit and tree, including exact `invocation.rs` and `invocation/replay.rs` blobs. The pinned extractor regenerated 71 Rust catalogs and 19 schemas across 15 competency families and formats 0.4–0.8. The verifier checked 180 inputs, including 145 from the candidate tree. The first extractor attempt failed to import its existing guarded-reader module. The corrected run used the same pinned extractor through the original tooling checkout. The inventory records pending per-family semantic comparisons and whole-source proof obligations. [Coverage inventory](evidence/qualify187/coverage-candidate.json.gz) · [Inventory summary](evidence/qualify187/coverage-candidate-summary.json)

The hosted consumer gate passed on the exact draft merge tree. The canonical repository gate remained live at the cutoff. PR 44 remains the qualification candidate while that verdict is open. The physical run was still inadmissible because both disk floors were unmet and both allocations had expired. Production readiness remains open. [Hosted run](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48500211639) · [Physical preflight](evidence/qualify187/physical-admission.json) · [Readiness ledger](readiness.md)
