# Stage 192 — Complete resident operations on local ext4

PR 46 preserves the original observations and fresh recovery on local ext4. The two 256-object cells miss the 50 ms median target. Both satisfy the 100 ms p95 target. The two 2-object cells satisfy both limits. [Independent matrix audit](evidence/ext4-192/audit.json)

| Objects | Initial history | Tmpfs p50 / p95 | Ext4 p50 / p95 | Ext4 fresh recovery |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 8 | 6.57 / 7.08 ms | 21.39 / 60.19 ms | 0.63 s |
| 256 | 8 | 46.70 / 50.90 ms | 69.49 / 94.33 ms | 10.97 s |
| 2 | 128 | 6.37 / 6.87 ms | 22.53 / 47.85 ms | 1.18 s |
| 256 | 128 | 47.19 / 50.95 ms | 70.04 / 84.74 ms | 18.91 s |

Both runs use the same binary and the same frozen workload, including eight warmups and 128 samples per resident cell. They ran sequentially. The interval covers request decoding, preparation, durable publication calls and delivery. The independent audit matched 546 complete observation pairs and 3,029 original files, and verified all five fresh-process replies without a history append. It separately recomputes history identities, phase quantiles and the original observations. [Frozen workload, raw samples and recovery records](evidence/ext4-192/archive-index.json)

## Where the extra time appears

At 256 objects, the median complete interval increases by 22.79–22.84 ms compared with tmpfs. The commit-with-recovery interval increases by 17.47–17.51 ms and delivery by 3.86–3.89 ms. Preparation increases by 0.97–1.35 ms. The longest ext4 cell has a 46.79 ms commit-with-recovery median and a 17.85 ms preparation median. The delivery sink performs one file sync and one directory sync per sample. Journal publication barriers are inside the separate commit-with-recovery interval. These figures come from separately measured intervals and do not isolate syscall costs. [Phase quantiles](evidence/ext4-192/timing.json)

## Qualification scope

The original allocation and disk admission remain closed. This run used a separate predeclared execution-only profile for the already-built binary. Only its owned journal and result files were writable inside the ext4 run scope, on `/data` (`/dev/vdb`). The earlier frozen host definition names root ext4 (`/dev/vda2`). The new run preserved that original failed admission record, reused the workload and thresholds, and used a separate `/data` reserve. The execution cap was 384 MiB and sampled scope allocation peaked at 191.1 MiB. [Execution profile](evidence/ext4-192/profile.json) · [Launch receipt](evidence/ext4-192/launch-receipt.json) · [Original physical admission](evidence/qualify191/physical-admission.json)

The measured median misses stay open under SC-005. Physical interruption, device durability and whole-source release qualification remain open. PR 46 is still the qualification candidate. [Readiness ledger](readiness.md)
