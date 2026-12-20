# Guest device and scheduler measurements for the resident tail

Two instrumented runs of the archive candidate recorded **63.270 ms** and
**59.942 ms** p95 at 256 objects and 128 starting events. Each run measured
128 operations after eight warmups. The 403.346 ms p95 failure remains in the
original assessment. The largest operation in this diagnostic took 81.357 ms.
The severe tail was absent from both newly observed cohorts.
[Original failure](release-candidate.md)

| Cohort | p50 (ms) | p95 (ms) | Measured operations above 65 ms | Largest operation (ms) |
| --- | ---: | ---: | ---: | ---: |
| First | 58.453 | 63.270 | 4 | 81.357 |
| Second | 57.472 | 59.942 | 2 | 67.970 |

The 81.357 ms operation spent 63.381 ms in commit. Four sync calls accounted
for 33.194 ms of that interval, including 22.455 ms in event file sync.
The commit thread used 29.092 ms of CPU and recorded 0.817 ms of runnable wait.
The longest operation in the second cohort used 33.385 ms of thread CPU during
commit and spent 12.729 ms in its commit sync calls. These cases show separate
contributions in two observed tails. The earlier cohorts recorded greater
runnable wait. [Earlier scheduler measurement](status-727-guest-scheduler-attribution.md)

The measurement links the exact candidate libraries from source tree
`919aa091db78e3a2331f121c0ccd27f77c0e8010` to the existing instrumented endpoint.
The endpoint worker uses guest CPU 0. The controller and a separate sampling thread
run on CPUs 6 and 7. The sampler reads guest block-device counters and
I/O pressure at roughly 50 ms intervals. Each reported counter interval brackets
the measured phase and covers device activity from all guest processes.
[Linux block statistics](https://docs.kernel.org/block/stat.html) · [Linux I/O pressure](https://docs.kernel.org/accounting/psi.html)

All 1,645 expected product bindings and three fresh-process recoveries matched
across the timed cohorts and smoke case. Production latency and durability
qualification remain open on the intended filesystem and storage stack.
The [measurement summary](evidence/guest-device-latency730/measurement-summary.json)
and [offline verifier](evidence/guest-device-latency730/verify_packet.py)
retain the complete original product bindings and the raw phase and device
samples in the [evidence packet](evidence/guest-device-latency730/archive-index.json).
