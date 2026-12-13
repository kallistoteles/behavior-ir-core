# Stage 555 — Resident commit phases

The 256-object, 8-step history cohort took 56.94 ms p50 and 71.99 ms p95 with private wall-time instrumentation. All 692 retained products, 136 complete original observations and one fresh-process no-append restart matched the frozen original. This is diagnostic evidence on the guest. The release acceptance record remains [Stage 553](status-553-assembly-qualification.md).

The trial is tree `e4763955c15b74dba042e8957795c3a6a1527988`, derived from the exact assembly source. The patch adds an in-process timer to existing scopes and records the measurements separately after delivery. It keeps the original timer boundaries, barriers and post-delivery comparison. The first eight of the 136 operations are warmups. The table shows milliseconds. The slowest seven are selected by complete product latency from the 128 timed transitions.

| Interval | p50 | p95 | Other 121 median | Slowest 7 median |
| --- | ---: | ---: | ---: | ---: |
| Complete durable product | 56.94 | 71.99 | 56.89 | 77.69 |
| Commit with recovery support | 39.46 | 52.59 | 39.37 | 59.58 |
| Recovery provenance | 4.95 | 5.70 | 4.94 | 5.12 |
| Support assembly | 0.55 | 0.68 | 0.55 | 0.57 |
| Support save, including its durable publication | 11.93 | 13.26 | 11.93 | 18.65 |
| Canonical encoding within support save | 2.44 | 2.76 | 2.44 | 2.45 |
| Reader-shape check and decode within support save | 1.25 | 1.49 | 1.25 | 1.25 |
| Commit after saving support | 21.05 | 22.78 | 21.03 | 21.96 |
| Rederivation within commit after support | 2.09 | 2.33 | 2.09 | 2.26 |
| Event hashing within commit after support | 4.85 | 5.23 | 4.85 | 5.05 |
| Incremental child validation within commit after support | 0.22 | 0.34 | 0.22 | 0.26 |
| Backend acceptance within commit after support | 7.75 | 9.18 | 7.75 | 7.90 |
| Remaining work within commit after support | 6.04 | 6.56 | 6.04 | 6.28 |

Support save shows the largest increase across complete-latency groups in this run. Its encode and decode times were similar between groups. [Stage 554](status-554-resident-durability-tail.md) associated the largest tail difference in a separate traced cohort with the event sync pair. These observations associate slow operations with different durable publication phases across the two runs. Stage 555 did not trace individual filesystem calls.

The measured scope contains work that repeats on ordinary transitions. For example, action commit computes the same MuHash normalization once for the state identity and again for the journal head. Stage 556 evaluates reuse of that calculation while preserving the original state, head and recovery bytes. Per-operation latency, exact products, and recovery are measured using the frozen comparison workload in both orders. Deployment qualification remains open.

The [evidence packet](evidence/commit-and-enums555/archive-index.json) holds per-operation intervals, exact manifests, source changes and the analysis. Run `python3 -B verify_packet.py` from that evidence directory to recompute the timing table and check the recorded identities.
