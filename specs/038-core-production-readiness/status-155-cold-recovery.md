# Cold recovery spends most of its time revalidating archived data

On the frozen 256-object input with 264 events, scoping Core's existing normalization memo across Session establishment reduced fresh-process recovery from **45.29 to 31.41 seconds** on tmpfs. The uninstrumented candidate returned the exact original response and history and preserved all 267 input files byte for byte. The change is one production line with an extended regression test. [Exact candidate](https://github.com/kallistoteles/behavior-ir-core/commit/098fba198dbfb1331264a93811a4c5b46274654c) · [Uninstrumented control](evidence/restart155/264-events-original.json.gz) · [Uninstrumented candidate](evidence/restart155/264-events-candidate.json.gz)

## Where recovery spends its time

Shortening the retained history to ten events gave two uninstrumented recoveries around 0.10 s with two objects and 2.3 s with 256 objects. Each restart copied a fixed prefix and the exact operation support into a new owned directory. It took the expected origin and head from the independently retained run, compared the response digest, and verified that the journal files remained byte-identical. [Recovery runner](inputs/restart155/run.py) · [Stage 154 product evidence](status-154-paired-journal.md)

| Objects | Events at recovery | Total | Journal open | Behavior replay | Data replay | Full-snapshot checks |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 10 | 0.10 s | 0.01 s | 0.07 s | 0.05 s | 0.002 s |
| 256 | 10 | 2.29 s | 0.21 s | 1.68 s | 1.11 s | 0.14 s |
| 256 | 32 | 5.85 s | 0.60 s | 4.86 s | 3.20 s | 0.33 s |
| 256 | 144 | 25.07 s | 2.57 s | 22.11 s | 14.05 s | 1.43 s |
| 256 | 264 | 46.42 s | 4.77 s | 41.24 s | 27.07 s | 2.51 s |

The intervals overlap. Data replay sits inside behavior replay and full-snapshot checks are included in session establishment. On the 264-event run, range checking took 11.05 s inside data replay. Archived-evidence checks ran twice per event and took 9.81 s across those two passes. Full-snapshot checking took 2.51 s including acquisition. Its Core snapshot rule checks took 0.16 s. This identifies repeated archived-data work as the larger cost in this workload. [Source-bound attribution](evidence/restart155/independent.json)

## Reusing normalization during establishment

Session establishment now enters the Store's existing normalization scope. It retains at most two successful candidate normalizations and verifies an exact content match before reuse. The range, data, behavior, authority and response checks still run in their original order. The scope lasts for the establishment call, so the new receiver still derives the prefix from the supplied data.

| Events | Normalizations, control → reuse | Recovery time, control → reuse |
| ---: | ---: | ---: |
| 10 | 140 → 49 | 2.31 → 1.73 s |
| 144 | 1,882 → 585 | 25.21 → 17.28 s |

The ten-event row uses the medians of two observations per mode. The 144-event row is one paired diagnostic using the same instrumented executable with the memo scope disabled and enabled. A separate uninstrumented build took 16.89 s at 144 events and 31.41 s at 264. Both modes also reject a wrong expected head and missing original operation support with the same errors. The test on the draft branch extends the existing comparison of observations, events, support, history and seed data with a normalization-count check. [Paired scope comparison](evidence/restart155/independent.json) · [Rejection controls](evidence/restart155/reject-controls.json) · [Candidate build and branch identity](evidence/restart155/candidate-source.json)

## Correctness scope and release status

The Lean model proves that equal key counts and exact matches on the record, read facts, and remaining header fields determine the same lookup map. A deterministic normalizer therefore returns the cached success for that same input. Counterexamples show why both the field-count guard and the read-facts comparison matter. The two proof files were checked in fresh processes with trust level 0. The mathematical statement models the lookup guard. Native serde and Arc correspondence, the full archived-evidence proof and P7/P8 composition remain open. [Lookup proof](inputs/restart155/RestartMemo.lean) · [Independent root and counterexamples](inputs/restart155/RestartMemoAudit.lean) · [Source and kernel bindings](evidence/restart155/candidate-source.json)

The hosted consumer passed 143 test occurrences on the exact candidate tree. The full repository gate was running at publication. The trial uses isolated tmpfs on the same host as Stage 154. The frozen ext4 qualification and the resident-transition median target remain open. The production-readiness ledger remains at **15 of 52 tasks complete**. [Draft PR](https://github.com/kallistoteles/behavior-ir-core/pull/41) · [Hosted run](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48424372916) · [Readiness ledger](readiness.md)
