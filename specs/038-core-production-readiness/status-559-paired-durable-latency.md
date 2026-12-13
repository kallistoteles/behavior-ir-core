# Stage 559 — Paired durable latency

The complete p95 remained above 65 ms for both traced release binaries, at 82.87 ms for the baseline and 81.81 ms for the single-normalization candidate. The six measured product sync calls show the largest timing difference between typical and slow transitions in both cohorts. The earlier untraced acceptance and paired results remain [Stage 553](status-553-assembly-qualification.md) and [Stage 556](status-556-one-action-normalization.md).

The diagnostic used the exact baseline and candidate binaries from Stage 556, in that order. Both ran on the same guest boot and local ext4 device. Each executed the frozen action on one entity with 256 total objects, an eight-step starting history, eight warmups and 128 retained transitions. Both reproduced the 692 frozen retained files and 136 complete original observations, and a fresh process recovered each exact response and final history without appending.

Every transition matched six product sync calls, comprising two for original recovery support, two for the journal event, and two for response delivery. A further two sync calls belong to the separate post-delivery reader audit. Across both cohorts, 2,176 calls matched by order, path and publication identity. The trace checker rejected deletion of a final barrier and substitution of a reader barrier for event publication.

| Interval | Baseline p50 | Baseline p95 | Candidate p50 | Candidate p95 |
| --- | ---: | ---: | ---: | ---: |
| Complete durable product | 70.62 | 82.87 | 65.66 | 81.81 |
| Commit with recovery support | 45.53 | 55.90 | 41.91 | 53.66 |
| All six product sync calls | 20.03 | 28.88 | 18.62 | 31.55 |
| Complete operation with those six observed durations subtracted per sample | 50.44 | 54.82 | 47.24 | 51.61 |

Times are milliseconds. Among the seven slowest complete transitions in each cohort, the median sum of the six product sync calls rose by 10.06 ms for the baseline and 20.26 ms for the candidate, compared with the other 121. The median of the complete operation with those same durations subtracted rose by 2.57 ms and 0.77 ms. The two groups are held fixed for these comparisons. Medians of the separate intervals need not add to the complete median.

Most of the traced tail separation is therefore associated with the durability intervals. The baseline's largest individual increase was the recovery-support sync pair. The candidate had more variable intervals affecting different sync pairs, so the aggregate increase cannot be attributed to one stage from these medians. Trace durations measure wall time as observed by the system-call tracer, which includes scheduling effects. The arithmetic subtraction estimates remaining measured work in these cohorts. It does not model a modified durable implementation or establish a portable device floor. The deployable performance and power-loss conditions remain open.

The [evidence packet](evidence/paired-durability-and-enums559/archive-index.json) contains both raw traces, exact product bindings, and the complete calculation. Run `python3 -B verify_packet.py` from that directory to recompute the comparisons and rejection controls.
