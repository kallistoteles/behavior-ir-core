# The remaining resident latency budget

The 256-object endpoint misses both latency targets in the retained four-cell run. I recalculated the nearest-rank percentiles from all 128 measured operations per cell, with the original warmups, outcome checks, and file hashes verified. The new checker exits with status 1 when the frozen targets are unmet. [Measured matrix](status-135.md) · [Per-cell calculations](evidence/phase-budget137.json) · [Checker](inputs/recovery137/phase_budget.py)

| At 256 objects | Complete p50 / p95 | After subtracting preparation from each sample | After subtracting commit and recovery from each sample |
| --- | ---: | ---: | ---: |
| 8 prior steps | 117.03 / 134.34 ms | 89.19 / 106.13 ms | 36.83 / 52.89 ms |
| 128 prior steps | 111.13 / 129.03 ms | 83.43 / 99.00 ms | 34.87 / 42.10 ms |

The subtraction is sample-by-sample arithmetic on measured intervals. It assumes every other interval keeps its observed cost. It does not predict the timing of a new implementation. Even removing all preparation would leave both medians above 50 ms. If preparation, decode, and delivery stay at the measured costs, a uniform cap applied to each observed commit interval would have to be 13.17 ms and 15.13 ms respectively for the two large cases to meet the median target. The measured median commit costs were 79.32 ms and 76.26 ms.

The two large cells differ much more in establishment and restart time than in resident timing. This favors investigating work repeated on each transition before optimizing history traversal for the resident target. Earlier instrumentation measured two event hash calls at 13–15 ms combined, and the support and event file/directory barriers at 15–16 ms combined. Those observations came from two earlier transitions. Either isolated reduction would still leave most of the median gap. The next comparison needs the combined endpoint and should attribute preparation work alongside the CPU work in commit/recovery with both durable publications present. [Earlier source attribution](status-131.md)

The composed build retains the measured endpoint sources and replaces Journal with the exact source from the published parser fix. Its preflight refused the build before spawning the compiler when root free space fell below the existing 6 GiB reserve. No new endpoint timing or composed restart result was obtained. [Build controller](inputs/recovery137/compose.py) · [Admission result](evidence/compose137-admission.json)
