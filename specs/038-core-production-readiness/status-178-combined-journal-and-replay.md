# Stage 178 — Combined Journal and replay qualification

Draft PR 44 combines the Journal staging ownership fix and the cold replay digest reuse on the selected Stage 160 baseline. All four frozen resident workloads met both diagnostic latency targets on private tmpfs. The exact combined source reproduced 546 complete observations, 3,029 archived products and five original replies in fresh processes. [Draft PR 44](https://github.com/kallistoteles/behavior-ir-core/pull/44) · [Independent audit](evidence/compose178/audit.json)

## Exact combined source

The candidate is `1147eeb8f6c2615618512c0b2a0a41e537ac126b`, tree `5f62f11a6a3b963be1ce3b8405a27ce98aee449e`. The delta from the selected baseline contains exactly three Store source blobs from PRs 42 and 43. The uninstrumented build reused verified Core and Verify libraries and rebuilt Store, Engine, Models and the endpoint. The build rechecked all input bytes and pinned compiler and linker identities. [Source binding](evidence/compose178/draft.json) · [Reproduction archive](evidence/compose178/archive-index.json)

Both regressions pass in the same complete Store unit suite. The suite passed 99 active tests, with five pre-existing ignored diagnostics. It checks the occupied staging path, the exact retry and the forged submitted digest. The Journal implementation has the exact bytes used for the Stage 177 local ext4 process matrix and its source-bound proof. The digest change has the exact bytes used for Stage 176 and the prior replay checks. Whole-source repository and replay correspondence remain open. [Store unit suite](evidence/compose178/store-unit.json) · [Journal ownership](status-177-journal-staging-ownership.md) · [Replay digest checks](status-175-replay-action-digest.md)

The first test launcher used the wrong profile filename and stopped before running tests. The corrected launcher used the declared diagnostic profile and ran the same compiled test executable. The original controller and the correction are retained in the archive.

## Frozen resident workloads

Each row uses eight warmups and 128 measured operations. Product latency includes request decoding, preparation, recoverable Journal commit, and the actual response write and sync. The separate audit evaluates all eight original observations. The cold column is the native recovery interval in a fresh process. Fresh recovery returned the exact reply and left the history unchanged in every cell and the smoke. [Diagnostic profile](evidence/compose178/diagnostic-profile.json) · [Full matrix](evidence/compose178/matrix.json.gz)

| Objects | Initial events | Product p50 / p95 | Audit included p50 / p95 | Cold recovery |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 8 | 6.50 / 7.37 ms | 61.82 / 68.82 ms | 0.66 s |
| 256 | 8 | 47.29 / 49.71 ms | 219.50 / 239.88 ms | 12.33 s |
| 2 | 128 | 6.47 / 7.26 ms | 63.33 / 70.62 ms | 1.23 s |
| 256 | 128 | 46.57 / 56.09 ms | 222.53 / 255.80 ms | 21.70 s |

The 256-object, 128-event median was 46.57 ms in this run. The two Stage 176 draft runs measured 52.50 and 50.71 ms for the same workload. This sequential run leaves causal attribution and repeatable margin unresolved. [Previous exact-source matrix and paired check](status-176-replay-draft-qualification.md)

## Qualification still required

The Journal-only draft consumer job reports **success** and the repository job reports **in progress** at the evidence cutoff. [Hosted run](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48480197009)
The combined draft consumer job reports **success** and the repository job reports **in progress** at the evidence cutoff. [Hosted run](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48482029418)

Physical qualification remains open. The preflight measured 0.94 GiB free on the root filesystem against 8 GiB required and 3.56 GiB free on the data filesystem against 3.73 GiB required. Both recorded allocations have expired. The physical run did not start. The qualification baseline stays at Stage 160 while the combined tree proceeds through review. [Fresh physical admission](evidence/compose178/admission.json) · [Readiness ledger](readiness.md)
