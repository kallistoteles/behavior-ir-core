# Stage 202 — Exact source for unaccepted action retry

Session now requires the original admitted source when v2 recovery would retry an unaccepted action. The prior code granted retry authority to a module with the same behavior hash and altered source locations. Recovery of an already accepted action still restores its exact historical response and detached diagnostics. [Draft PR 46](https://github.com/kallistoteles/behavior-ir-core/pull/46) · [Rust change](https://github.com/kallistoteles/behavior-ir-core/commit/12f26d89817208b801660a1cfc5b6e6d84981f7b)

The signed regression exercises both sides of the actual acceptance boundary using the existing test backend with explicit before-write and lost-ack outcomes. Before a Store write, a relocated current module receives `SESSION_HISTORY_MOVED`. The exact original module can retry once. After a successful write with a lost acknowledgment, recovery under the relocated current module recognizes the original event, returns the authenticated receipt and delivers the original bytes. Both cases retain three command occurrences, including the duplicate, and end with one transition. [Native and Lean receipts](evidence/session-source202/archive-index.json)

| Native suite | Passed |
| --- | ---: |
| `session_protocol` | 23 |
| `journal_backend` | 23 |
| `session_documents` | 4 |
| `migration_response` | 14 |

All 64 scoped tests passed. The existing Linux Journal suite exercises archived-source recovery, real writer contention, corrupt support and v1 semantic recovery. Scoped setup retries restored missing fixture binds and handled two transient storage-monitor scans of owned temporary files. Failed attempts are retained. The hosted repository and external consumer jobs passed on a checked-out tree identical to the exact draft revision. The repository reported 2,005 pass occurrences and 34 pre-existing ignored occurrences. The consumer job reported 143 passes. [Hosted gates](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48723827742) · [Native and Lean receipts](evidence/session-source202/archive-index.json)

The source recognizer checks the complete diff of the Rust recovery function and binds the changed branch to its Lean guard. Four separately stated types and four fresh roots pass. They cover the exact v2 parent, behavior and source conditions, the legacy v1 semantic route, reconciliation of an accepted event, and a rejected weaker guard. The model takes typed equality, exact wire-byte representation and existing Store idempotency as premises. Complete P4 and P8 still require the admitted release, backend and runtime composition. [Scope and result](evidence/session-source202/proof.json)

The exact candidate catalog covers 71 Rust files, 19 schemas and 15 families and binds the two modified source and test files. All 180 pinned scanner inputs were verified, with 145 matched to Git. Per-construct outcome and Safety coverage remain open. [Candidate inventory](coverage-release-candidate.json.gz) · [Inventory receipt](evidence/session-source202/coverage-release-candidate.json)

The v2 equality check runs during recovery of an unaccepted action. Stage 201's 51.99–52.28 ms medians apply to its separate WAL prototype and workload. The release acceptance record still tracks the 50 ms target and the scope of any performance trade-off. [Stage 201](status-201-reuse-decoded-replay-facts.md) · [Readiness ledger](readiness.md)
