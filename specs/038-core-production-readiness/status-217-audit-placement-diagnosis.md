# Stage 217 — Placement of benchmark comparison files

The stage compares two locations for the auxiliary gzip files produced by the benchmark before and after each timed operation. Both arms use the same executable and write the complete durable Journal and reply to the same ext4 guest device. Only the auxiliary archive uses tmpfs in the second arm. Gzip encoding, file synchronization and the independent comparison are exercised in both arms. Every cohort measures 128 operations after eight warmups on the 256-object, 128-event workload. [Audit](evidence/audit-placement217/audit.json) · [Raw receipts and analysis code](evidence/audit-placement217/archive-index.json)

| Run | Auxiliary archive | Complete p50 (ms) | Complete p95 (ms) | Commit sync tail median (ms) | Reply sync tail median (ms) |
| --- | --- | ---: | ---: | ---: | ---: |
| 03 | Same ext4 device | 55.67 | 63.96 | 23.07 | 3.46 |
| 04 | Separate tmpfs | 55.04 | 67.77 | 25.37 | 4.01 |
| 05 | Separate tmpfs | 56.44 | 69.30 | 43.81 | 3.82 |
| 06 | Same ext4 device | 56.39 | 78.34 | 37.76 | 4.44 |

The tail median is computed among the seven slowest complete operations of each cohort. Subtracting separate-memory p95 from same-device p95 gives -3.82 ms in the first pair and 9.03 ms in the reversed pair. The pairwise results do not consistently support shared audit-file storage as a cause of both the complete latency tail and the time in commit sync calls. The median time in commit sync calls among the seven slowest operations was higher with the separate memory archive in both pairs.

All four main runs reproduce 3,248 frozen products and 544 matched pairs of full observations. Each recovers the exact original reply after a fresh process starts without append. The post-run verifier checks the original compressed observation bytes as well as authoritative products. Copies of the auxiliary observations are materialized on ext4 only after all timed cohorts. Two additional smoke runs check the bindings and exactness of both placements before the main campaign. The initial smoke attempt exposed a path serialization error in the supervisor's receipt. Both smoke runs were repeated with the corrected receipt writer before either main pair began.

The refreshed preflight observed 368.2 GiB free on the guest data mount and 388 MiB on its root. The prior root reserve and expired allocations still prevent admission under the historical resource profile. The visible ext4 data device is virtual and the underlying device and interruption configuration are unverified. Qualification remains open against the per-cell p95 limit of 65 ms on the final durable configuration. [Acceptance decision](status-208-resident-latency-target.md) · [Frozen candidate result](status-214-corrected-candidate-latency.md)
