# Stage 225 — Current candidate acceptance and exact-recovery control

The guarded candidate at `92376ff45bd1af663613ea731f96867998e3df04` passes the native release quality gates, reproduces its packages from two exact checkouts, and meets the **65 ms p95** criterion in each of the five measured guest ext4 cohorts. The highest p95 is 62.10 ms. The candidate remains under qualification. [Requirement matrix](evidence/current-candidate225/matrix.json) · [Quality and packages](status-220-guarded-journal-release-qualification.md) · [Latency](status-221-guarded-journal-resident-latency.md)

| Criterion | Current evidence | Remaining work |
| --- | --- | --- |
| SC-001 | open | P1–P8 and complete per-construct exact comparisons |
| SC-002 | candidate native pass | Carry canonical gates forward to the final shipped tree |
| SC-003 | guest recovery pass | Confirm the actual deployment device and close checked repository composition |
| SC-004 | partial | Extend discriminating actual-source controls and theorem checks across P1–P8 |
| SC-005 | guest latency pass | Reproduce the numeric pass on the intended deployment configuration |
| SC-006 | reproducible candidate packages | Qualify deployment and all native source/effect correspondence |

The guest recovery record includes 188 reconstructed disk images, 16 restart comparisons and 16 lifecycle process outcomes. These exercise atomicity, exact replies and history preservation under the recorded ext4 model. The intended deployment device and complete native P1–P8 relations remain open. The matrix reads each published input from Git and verifies its binding to this runtime. It records all 14 functional requirements and six success criteria. [Disk reconstruction](status-219-guarded-journal-disk-recovery.md) · [Restart matrix](status-222-guarded-journal-restart-lifecycle.md) · [Lifecycle controls](status-223-guarded-journal-lifecycle-controls.md)

## Compiled control for exact reply recovery

The production runtime refuses the two changed observations with `SESSION_OPERATION_OBSERVATION_INVALID`. A separately compiled control uses the same archived drivers and fixture bytes and removes only the two exact text comparisons from ordinary Session recovery. Both builds reproduce every original reply and preserve the journal for each process. The changed observation differs by a leading JSON space and parses to the same value. [Control summary](evidence/current-candidate225/controls.json) · [Patch, build and native receipts](evidence/current-candidate225/archive-index.json)

| Recovery path | Current runtime with changed observation | Compiled control with changed observation |
| --- | --- | --- |
| Committed action | Refused without output | Accepted and emitted canonical bytes |
| Noncommitting observation | Refused without output | Accepted and emitted canonical bytes |

The control isolates the byte comparison in the tested recovered invocation paths. It leaves the other provenance, parent, bundle and semantic replay checks in place. The candidate itself is unchanged. The result strengthens the scoped recovery evidence from Stage 224 and leaves the complete P6 relationship open. [Earlier exact-reply boundary](status-224-exact-recovered-replies.md)
