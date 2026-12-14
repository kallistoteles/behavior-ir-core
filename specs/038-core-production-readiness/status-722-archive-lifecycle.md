# Archive release candidate lifecycle on guest ext4

The exact Stage 720 candidate `42003d56d72d38ef83177634b52a956372626cd4` recovered each of
the 16 original responses byte for byte and preserved every file name and byte
in each journal. The two independent auditors bind the results to the same
source tree as the resident campaign and packages. [Resident qualification](status-720-archive-release-qualification.md)

| Objects | Initial events | After 1 (s) | After 8 (s) | After 32 (s) | After 128 (s) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 8 | 0.056 | 0.083 | 0.175 | 0.582 |
| 2 | 128 | 0.522 | 0.560 | 0.657 | 1.034 |
| 256 | 8 | 1.037 | 1.548 | 3.033 | 9.376 |
| 256 | 128 | 8.622 | 9.128 | 10.892 | 15.973 |

Each cell is one fresh process on guest ext4 with ordinary filesystem cache
state. The evidence includes the cost to establish the resident session, the
sums for the first operations, restarted process peak RSS and journal bytes.
The 65 ms p95 acceptance test applies to the frozen resident operation.

All 16 lifecycle executions match their expected outcomes. They exercise
a competing writer, failed response write and flush, process abort after
commit, policy and program changes, recovery of an earlier release's journal,
and refusal of changed retained evidence. Independent membership models match
48 complete observations.

The intended device's power-loss behavior and complete actual-source
correspondence remain open. The
[audit](evidence/archive-lifecycle722/audit.json) and
[raw receipt index](evidence/archive-lifecycle722/archive-index.json) bind the measured and
reference products. The [verifier](evidence/archive-lifecycle722/verify_packet.py) reproduces the
audits when given the repository containing the referenced Git objects.
