# Stage 216 — Time in commit and reply synchronization

The corrected Journal runtime ran the 256-object, 128-event workload on the local ext4 guest. Every cohort used eight warmups and 128 measured operations. Across five diagnostic cohorts the audits matched 4,060 frozen products, 680 pairs of complete original observations and five fresh process recoveries without append. [Audit](evidence/commit-attribution216/audit.json) · [Raw receipts and analysis code](evidence/commit-attribution216/archive-index.json)

| Diagnostic cohort | p50 (ms) | p95 (ms) |
| --- | ---: | ---: |
| ext4-control | 56.55 | 73.36 |
| ext4-traced | 64.21 | 105.62 |
| tmpfs-traced | 44.98 | 49.79 |
| ext4-wrapped | 57.27 | 78.34 |
| tmpfs-wrapped | 38.63 | 41.82 |

The trace identifies four commit sync calls in order: support file, support directory, event file and event directory. Delivery adds two more calls for the reply file and its directory. The broad trace reached the predeclared 64 MiB limit during establishment. The narrower trace retained sync, write and rename calls and completed. Tracing changed the elapsed times, with ext4 p95 of 105.62 ms versus 73.36 ms for the control. The elapsed time by phase below comes from the lighter instrumentation around the existing sync and lock calls.

| Ext4 with call timing | Median of 128 operations (ms) | Median of the seven slowest complete operations (ms) |
| --- | ---: | ---: |
| Commit elapsed | 38.79 | 56.91 |
| Commit thread CPU | 25.13 | 25.42 |
| Four commit sync calls | 13.24 | 32.03 |
| Event file sync | 3.88 | 14.46 |
| Support directory sync | 2.60 | 6.46 |
| Lock calls during commit | 0.03 | 0.03 |
| Two reply sync calls | 3.65 | 8.58 |

The slowest operations spent more elapsed time in commit and reply sync calls. Commit thread CPU was about 25 ms in both groups, with about 0.03 ms in lock calls. Commit elapsed time after subtracting the measured sync intervals was 25.22 ms across all samples and 25.47 ms in the slow group. Sync intervals can include CPU time and scheduling, so these call measurements do not measure raw device latency.

The tmpfs runs provide a volatile control. Release latency remains open against the per-cell p95 limit of 65 ms. The uninstrumented frozen corrected-tree campaign met the limit in three of five cohorts on this guest. Qualification requires the final supported durable deployment configuration. [Acceptance decision](status-208-resident-latency-target.md) · [Frozen campaign](status-214-corrected-candidate-latency.md)
