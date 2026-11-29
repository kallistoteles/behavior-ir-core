# Production readiness — open implementation ledger

Source baseline: 95e11e3e9f24d2346c2e468df1e12f7f0b05acb8. This is an implementation tracker, not a release approval.

| Requirement | State | Current evidence / remaining work |
|---|---|---|
| FR-001/002 complete language and observations | Open | Existing generic production interpreter; no complete actual-source refinement to the new kernel. |
| FR-003 reuse authority | Open | Existing private Store snapshots/Pending;037 source proof covers normalized finish only. |
| FR-004 P1–P8 | Open |037 P2/P3 fragment; native generic normalization/session/repository/observations/history/composition remain. |
| FR-005 session facade | Open | No production Session integration. |
| FR-006 durability | Open | Memory backend shipped; Linux filesystem adapter test-only. |
| FR-007 command bags | Existing contract; rerun needed | Canonical multiset and per-intent multiplicity identity must remain. |
| FR-008 independent prefix establishment | Open | Existing replay can be reused; structural open is insufficient. |
| FR-009 compatibility/trust | Required default | LegacySync retained, CompactNext unactivated. |
| FR-010 physical delivery | CLI repair tested; composition open | Four actual process delivery controls pass; session/recovery composition remains. |
| FR-011 release validation | Open | Boundary regressions pass; canonical001 passed fmt/Clippy and921 tests, then WallLimit in1000-event replay. QA002 pending. |
| FR-012 complete performance | Open | No production millisecond result established; QA timing is not endpoint latency. |
| FR-013 resources | Admitted and supervised | Neww039; opt0/QA-opt1 conditions retained; closed compiled target reclaimed with manifest. |
| FR-014 complete release | Open | Cannot complete until all required rows pass. |

Current engineering evidence: [checkpoint-001.md](checkpoint-001.md). Source-level whole-Core, session, durable integration, full QA and performance rows remain open.
