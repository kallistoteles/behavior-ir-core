# Checkpoint004 — original action response after restart

Session::commit_with_recovery saves an immutable original operation record before the first Store attempt. An uncertain support acknowledgement blocks commit, replacement authorization and changed operation IDs until the same support record crosses its persistence barrier. Existing exact pending retry handles subsequent uncertain Store acceptance.

Session::recover establishes an independently expected prefix, restores the original typed InvocationRecord through actual Core replay, checks historical Store facts, and reconciles the exact original bundle/context with actual committed history. An accepted old result can be delivered after later writers or a current-program change; obsolete continuation stays quarantined. An unaccepted original can retry only at its exact current parent/program. Core event/history/command identities remain unchanged.

The journal stores support under its existing stable lock and file-sync/rename/directory-sync protocol. A regression exposed retained operation data without genesis being treated as an absent target. Opening now returns an integrity error and preserves support.

The latest source-bound run passed41 selected tests: four journal unit controls,15 journal integration tests,18 Session protocol tests, two Core replay-restoration tests and two public consumer tests. This includes32 real publication exits, four operational-error subprocesses, support-ack faults, trusted-v2 disk/context recovery and corruption controls. Scoped Clippy, workspace/changed-consumer formatting and147-item public surface checks pass. Earlier failures and exact sources are retained in [operation-recovery-001.json](evidence/operation-recovery-001.json).

The overarching production goal remains active. This closes the allowed-action InvocationRecord recovery seam only. Full eight-observation diagnostics/provenance, reads/refusals, migrations and dedicated schema-change recovery, complete language/native mathematical correspondence, final canonical validation, endpoint performance and deployment qualification remain. No production-ready or millisecond result is claimed.
