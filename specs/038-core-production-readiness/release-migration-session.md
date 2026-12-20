# Migration Session on the frozen candidate

The checked source is commit `42003d56d72d38ef83177634b52a956372626cd4` and
tree `919aa091db78e3a2331f121c0ccd27f77c0e8010`. Both strict Charon captures
bind thirteen function bodies to their exact released source spans.
[Release candidate](release-candidate.md) · [Session establishment and delivery](release-session-protocol.md)

| Route | Checked behavior |
| --- | --- |
| Preparation and authorization | Check the current head before and after preparation, preserve the original source, target, request, time and response, and bind authorization only to an unattempted prepared migration. |
| Commit and retry | Freeze the original operation and quarantine the Session before calling Store with the original inputs and authorization. Acceptance receives the original parent and the returned publication. The retry gate requires a frozen quarantined operation without a receipt. |
| Delivery and continuation | Forward the exact retained migration bytes, including the newline. The continuation path requires a ready Session, the exact target on accepted migration or the established source on refusal, and a successful current-head check. Program comparison includes wire representation, behavior version, semantic profile and schema identity. |
| Recovery support | Pin the original operation ID and verify the full historical parent and reproduced response before saving the exact typed record. Acknowledgement precedes the ordinary commit. Failed acknowledgement leaves the original material quarantined. Refusal retention creates an undelivered observation without calling commit. |

There are 1,750 protocol cases and 5,776 support-retention cases in the
normal-return model. Seven Lean statements equate the compiler-derived
protocol outcome tables to an independently written decision model. A fresh
kernel accepted all seven roots and rejected a substituted proof. Eight
bypassed guards were rejected across the two captures. All 126 native tests
passed in a fresh run, including migration recovery, refusal, wrong-program
and delivery-failure cases.

Aeneas stopped at locally quantified or dynamic library types, so the exact
captures were read by bounded checkers. These checks cover named callback
arguments, results, sequencing and preserved state. The Store's migration
semantics, canonical serialization, record-binding implementation, sink and
storage effects remain explicit callback contracts. Migration restart
reconstruction, whole P4 and deployment qualification remain open.

Unpack the [replay archive](evidence/release-migration-session/migration-session-evidence.tar.xz)
and run `python3 -B migration-replay/reproduce.py --lean /path/to/lean` with
Lean 4.36.0-rc2. The [evidence index](evidence/release-migration-session/migration-session-evidence.json)
binds both captures, source spans, controls and native receipts.
