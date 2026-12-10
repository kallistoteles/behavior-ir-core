# Stage 194 — Resident computation after PR 46

On the exact PR 46 source with temporary timing probes, the largest measured work inside preparation was resolved invocation at 10.29 ms. The response reproduction check took 7.84 ms inside commit with recovery. Governance candidate work took 5.23 ms across preparation and commit, including one fresh normalization and four lookups. The probes ran on tmpfs to separate these costs from the ext4 publication delays. [Independent phase audit](evidence/attribution194/audit.json)

| Inclusive interval | Median | Calls per measured operation |
| --- | ---: | ---: |
| Complete operation | 51.41 ms | 1 |
| Prepare | 18.29 ms | 1 |
| Resolved invocation inside prepare | 10.29 ms | 1 |
| Build bundle inside prepare | 4.81 ms | 1 |
| Commit with recovery | 31.57 ms | 1 |
| Exact response reproduction inside commit | 7.84 ms | 1 |
| Store commit inside commit with recovery | 17.48 ms | 1 |
| Decision reproduction inside Store commit | 2.52 ms | 1 |
| Governance candidate work across prepare and commit | 5.23 ms | 4 |
| Fresh candidate normalization inside candidate work | 3.05 ms | 1 |
| Journal support publication inside commit with recovery | 3.69 ms | 1 |
| Journal event publication inside Store commit | 0.18 ms | 1 |
| Delivery | 1.51 ms | 1 |

The warmed run uses 256 objects, eight initial events, eight warmups and 128 samples. The complete p50/p95 is 51.41/55.60 ms with instrumentation. The earlier uninstrumented tmpfs run was 46.70/50.90 ms on the same frozen workload. The runs were sequential and include any probe effect. The spans overlap and their medians do not add to a complete latency. The probe captured two file syncs and two directory syncs per operation within the Journal write path. Both were microsecond-scale on tmpfs. [Probe scopes, build and raw samples](evidence/attribution194/archive-index.json)

The large run and the two-operation check matched 714 original files and 138 complete observation pairs. Both fresh processes delivered the original response with the exact terminal history and no append. The instrumented binary is a separate build, and the published runtime candidate remains PR 46. [Candidate qualification](status-191-migration-candidate-qualification.md)

The ext4 p50 gap remains about 20 ms at 256 objects. The measured WAL storage-seam saving of 8.69–9.55 ms leaves a separate computation budget. The main work to address in that budget is the reproduction of an already checked response and repeated construction and lookup of its governance candidate. Changes at those boundaries still need a native relation preserving exact observations, authorization, error order and the full parent history. [Physical timing](status-192-ext4-resident-matrix.md) · [Storage-seam result](status-193-physical-cost-and-recovery.md)
