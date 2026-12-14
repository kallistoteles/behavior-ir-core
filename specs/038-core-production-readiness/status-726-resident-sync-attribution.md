# CPU and durable sync attribution for the resident tail

The two instrumented runs use the same release libraries as the
[interleaved comparison](status-724-paired-resident-archive-diagnosis.md).
Each has 128 measurements after eight warmups on the frozen 256-object,
128-event workload. The diagnostic wrappers forward the actual `fsync`
and `flock` calls and preserve their return values and `errno`. The harness
times these calls and reads thread CPU time during commit and delivery.

| Source | Complete p50 (ms) | Complete p95 (ms) | Commit wall (ms) | Commit sync (ms) | Commit CPU (ms) | Commit lock (ms) | Delivery sync (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Earlier qualified source | 57.307 | 69.030 | 55.062 | 14.068 | 25.533 | 0.033 | 3.787 |
| Archive candidate | 56.656 | 92.081 | 62.886 | 15.198 | 25.609 | 0.034 | 5.528 |

The commit and delivery columns report medians across the seven slowest
complete operations in each run. Each column has its own median.
For the earlier qualified source, the slowest-seven median differs from the overall median by +14.687 ms of commit wall time outside measured calls, +0.542 ms in commit sync calls and +0.015 ms of commit thread CPU. Prepare wall time increases by 11.728 ms. For the archive candidate, the slowest-seven median differs from the overall median by +21.527 ms of commit wall time outside measured calls, +1.453 ms in commit sync calls and +0.483 ms of commit thread CPU. Prepare wall time increases by 12.175 ms. These measurements locate most of the additional commit wall
time outside the recorded calls. Scheduling and other blocking during that
interval remain possible sources.

Every measured commit preserved the four sync calls for support and Journal
publication. Every measured delivery preserved its two sync calls. Both
measured cohorts and the two smoke runs matched the original product
manifests, and all four fresh-process restarts returned the original response
without appending to the Journal.

The timing wrappers make this a diagnostic on guest ext4. The
[original acceptance results](status-720-archive-release-qualification.md)
still govern the release candidate. The [audit](evidence/archive-resident-attribution726/diagnostic-audit.json)
retains the individual sync and CPU readings and the exact operation indexes
used for the slowest-seven medians. The
[offline verifier](evidence/archive-resident-attribution726/verify_packet.py) derives the reported values
and checks source, product and restart bindings from the
[evidence index](evidence/archive-resident-attribution726/archive-index.json).
