# Checkpoint002 — public Session and authority controls

The public behavior-engine facade now exports Session, Establishment, SessionStatus, Confirmed and DeliveryError. Existing exports remain; the deliberate API inventory is144 items. An external consumer establishes, prepares, commits and delivers through this facade.

Sixteen actual Store protocol tests pass. New controls exercise two genuine Store writers, a later accepted event after a lost acknowledgement, no backend call from an obsolete parent, partial output retry, externally retained legacy migration support, required trusted-v2 authority, wrong candidate payload, frozen signed retry before/after publication, and three distinct occurrences including duplicate commands in an unchanged-content transition. Archived trusted replay can establish the resulting prefix.

The latest source-bound run also passes scoped Store/consumer Clippy with warnings denied, workspace formatting, changed consumer formatting and public-surface validation. Earlier failed receipts are retained and classified in [session-protocol-002.json](evidence/session-protocol-002.json). A failed broad extra consumer formatting check concerned preexisting research031 files; those historical sources were not changed. The canonical gate itself is unchanged.

This increment closes T021 only. Session still delegates ordinary runtime validation; source correspondence, actual K composition, a supported durable adapter, durable request/result/support, the complete observation bridge and complete-operation latency remain open. Baseline canonical004 predates Session; no final-source full quality pass is claimed.
