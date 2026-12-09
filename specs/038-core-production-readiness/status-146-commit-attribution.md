# Status 146 — what the composed endpoint spends on one-object changes

2026-12-09 · Two uninstrumented changes in a 256-object store took **88.45 and 82.94 ms**. Both exceeded the 50 ms median target in the minimized two-action diagnostic. The same actions repeated with Store probes took **85.60 and 82.11 ms**. Both executables matched all 22 retained original files, reproduced the eight original observations and recovered the original response and exact history in a fresh process without appending an event. [Uninstrumented control](evidence/endpoint146/baseline.json.gz) · [Instrumented control](evidence/endpoint146/instrumented.json.gz)

## The larger measured intervals

| Instrumented interval | Finish | Activate |
| --- | ---: | ---: |
| Complete action | 85.60 ms | 82.11 ms |
| Preparation | 26.43 ms | 22.53 ms |
| Governance candidate construction and validation within preparation | 14.92 ms | 12.15 ms |
| Commit with recovery | 52.66 ms | 53.03 ms |
| Original response provenance within commit | 9.53 ms | 10.24 ms |
| Reconstructability check within provenance | 7.88 ms | 8.14 ms |
| Support and event file/directory syncs within commit | 13.82 ms | 14.73 ms |
| Four canonical document hashes within commit | 7.43 ms | 7.03 ms |
| Rederive Store decision within commit | 3.72 ms | 3.75 ms |
| Journal serde, canonical encoding and strict guard within commit | 6.04 ms | 4.81 ms |
| Journal refresh within commit | 0.16 ms | 0.78 ms |
| Delivery | 5.90 ms | 5.89 ms |

Intervals are inclusive. The reconstructability check is part of provenance. The candidate and canonical hash counters can overlap, and Journal refresh is inside Journal access. The source probe independently confirmed two file syncs and two directory syncs within commit for each action. Each support document was about 331 KB, each event about 121 KB, and each original response about 104 KB. These sizes describe the retained payloads. [Trace](evidence/endpoint146/trace.txt) · [Checked phase totals](evidence/endpoint146/summary.json)

The frozen 256-object matrix still needs larger combined gains. Holding each sample's other intervals fixed, commit would have to be capped at **7.90 ms** for the eight-step case and **14.64 ms** for the 128-step case to reach the 50 ms median. The subtraction is arithmetic from distinct matrix samples. It leaves out any interactions between phases. The two-action trace indicates that a useful optimization has to reduce work before the barriers too. It points first to constructing the governance candidate, then to recovery reconstruction and canonical hashing. The resident history checks each took under 1 ms in this diagnostic. This measurement leaves cold replay and the causes of the matrix's between-run timing variation open. [Matrix phase budget](evidence/endpoint146/budget.json) · [Frozen matrix](status-145-frozen-ext4-diagnostic.md)

## Reproduction and limits

The uninstrumented binary is the composed release endpoint from Status 145. The instrumented build reused its exact Core and Verify libraries, added counters to seven isolated Store source files, and rebuilt Store, Engine, Models and the endpoint at optimization level 3. The trace parser checks that the durations fit within their enclosing phases, confirms the two support and event barriers, and directly compares the 22 retained files for each binary. The same separate bounded ext4 diagnostic allocation was used, with at most 12 MiB of planned growth for each two-action run. The ordinary canonical qualification profile remains in force. [Build receipt](evidence/endpoint146/build.json.gz) · [Runner](inputs/endpoint146/minimal.py) · [Trace checker](inputs/endpoint146/trace_summary.py)

This is source attribution for two actions. The full actual-source proofs, lifecycle and performance qualification, deployment qualification and independent acceptance remain open. The ledger remains at **15 complete and 37 open**.
