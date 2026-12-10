# Stage 193 — Physical cost and process recovery

The 256-object median miss reproduced twice in a two-operation check on the exact PR 46 binary. The 2-object control on ext4 and the 256-object control on tmpfs met the thresholds. Each check used the original complete observations and fresh recovery. Two samples per check serve as a fast reproduction. The 128-sample resident result remains the qualification evidence. [Short runs and final timing basis](evidence/physical193/audit.json) · [Complete ext4 matrix](status-192-ext4-resident-matrix.md)

| Short check | Complete p50 / p95 |
| --- | ---: |
| 256 objects, ext4, first | 60.28 / 63.37 ms |
| 256 objects, ext4, repeat | 57.72 / 62.89 ms |
| 2 objects, ext4 | 20.91 / 21.18 ms |
| 256 objects, tmpfs | 39.88 / 47.10 ms |

A separate syscall trace reproduced the exact original products and recovery. Each timed operation published original support and then its event. Each publication did a staging-file sync, rename and directory sync. The four publication syncs took 15.23 and 14.60 ms. Reply delivery's own two syncs took 3.82 and 4.07 ms. The observer's later sync of the accepted event is outside the product interval. The trace diagnoses two operations and carries tracing overhead. [Trace and independent parser](evidence/physical193/archive-index.json)

## Ordered durable transport

The existing SQLite WAL prototype was remeasured on independently checked PR 46 products from the actual ext4 run. Each arm uses the same canonical bytes and writes support durably in one transaction before publishing the event in a second transaction. Both orders use eight warmups and 32 measured pairs per arm. Recovery validates 89 exact original files or values in every arm. [Measurements and checks](evidence/physical193/audit.json)

| Order | File publication p50 / p95 | WAL with FULL sync p50 / p95 | Median reduction |
| --- | ---: | ---: | ---: |
| Files first | 14.01 / 44.60 ms | 5.32 / 43.28 ms | 8.69 ms |
| WAL first | 14.53 / 83.61 ms | 4.99 / 23.99 ms | 9.55 ms |

Four process exits across the two transaction boundaries left the expected support and event. Two competing writers yielded one apply and one conflict. Equal support retry preserved the original. Missing support and reuse of the operation ID with different bytes were rejected. These timings isolate storage using already prepared products. The measured median saving is smaller than the roughly 20 ms miss in the full ext4 endpoint. That leaves a separate preparation and commit CPU budget to address. The WAL path remains a prototype with no Rust endpoint qualification.

## Exact candidate recovery

All nine existing Journal tests pass on the PR 46 source on local ext4. They exercise 72 abrupt exits across original creation, action, and legacy and trusted migration publication boundaries. Four additional operational errors check uncertain acceptance and exact retry. The tests use their existing compiled fault hooks and let each child exit at the specified boundary. The fresh runs preserve the original products under the local lock and filesystem premises. Whole-source P5 and device power-loss qualification remain open. [Fault results](evidence/physical193/process-faults.json)

The reduced sample attempt first hit the benchmark's configuration guard. The two failed fault-test builds exposed missing compiler sandbox mounts for the already pinned Core and verifier libraries. The archive retains these failures and the exact successful controllers. PR 46 remains the qualification candidate. [Readiness ledger](readiness.md)
