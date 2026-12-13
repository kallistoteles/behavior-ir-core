# Stage 554 — Resident durability trace

The complete resident transition remains above the 65 ms p95 acceptance target at 256 objects. In a separate diagnostic run, the event-journal sync pair accounted for the largest timing difference between the seven slowest transitions and the other 121. Typical transitions also spent around 32 ms on commit work outside the four measured commit sync calls.

## Exact workload and evidence

The traced run used the same locked release executable as the 256-object, 8-step history cell in [Stage 553](status-553-assembly-qualification.md). The source is commit `5be69936189cdb58a855503d3593af4ab3896f8d`, tree `4d83d67745aee32bc76a52f053634beb4f5ae5f1`. The first eight of 136 transitions were warmups. Each transition touched one entity. All 692 retained product files matched the untraced run, including the complete original observations. A fresh process recovered the final history and exact response without appending.

The trace joined eight sync calls per transition to their publication or reader operation, using order, path and file identity. Four calls belong to the commit, two to durable response delivery, and two to the reader audit after delivery. The reader audit is outside the product latency interval. Mutations that removed the final barrier or assigned the reader sync to event publication were rejected. The trace used the bounded guest diagnostic profile and did not change the Resident LegacySync contract.

## Timings

Times are milliseconds. Tail and other medians use the same groups for each row, determined by each transition’s complete latency. The p95 column ranks each row separately.

| Interval | p50 | p95 | Other 121 median | Slowest 7 median |
| --- | ---: | ---: | ---: | ---: |
| Complete durable transition | 70.67 | 80.98 | 70.54 | 82.93 |
| Prepare | 17.12 | 18.59 | 17.08 | 17.74 |
| Commit with recovery support | 45.56 | 51.41 | 45.47 | 56.50 |
| Recovery support sync pair | 6.92 | 8.13 | 6.94 | 6.90 |
| Event publication sync pair | 6.53 | 8.18 | 6.52 | 16.00 |
| End of support directory sync to start of event file sync | 16.30 | 17.65 | 16.28 | 17.20 |
| Remaining commit after the gap and both sync pairs | 15.72 | 16.83 | 15.72 | 16.63 |
| Durable response sync pair | 6.13 | 7.59 | 6.13 | 6.83 |

Subtracting each operation’s event sync pair and recomputing the rank gives 70.75 ms p95. Subtracting the support pair gives 73.33 ms. Subtracting all six product sync calls gives 55.44 ms. These are arithmetic decompositions of the traced run. The acceptance interval includes those calls. The gap and remaining commit time include work other than computation, and neither quantity identifies a specific implementation saving.

The untraced acceptance result for this cell was 93.81 ms p95. This instrumented run measured a separate set of transitions under tracing. It provides attribution within that cohort. Stage 553 remains the acceptance result for the five frozen cells, of which two met the target. Qualification on the intended durable deployment remains open.

The next scoped diagnostic instruments the existing commit phases to identify which work inside the commit could be reduced while preserving exact observations and durable publication.

The [evidence index](evidence/commit-io554/archive-index.json) binds the raw syscall trace, sample timings, exact product manifests, executable identity and analysis code. Run `python3 -B verify_packet.py` from that evidence directory to rerun the analysis and rejection controls.
