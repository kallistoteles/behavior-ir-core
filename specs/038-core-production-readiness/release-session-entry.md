# Session entry checks on the frozen release candidate

The checked source is commit `42003d56d72d38ef83177634b52a956372626cd4` and tree
`919aa091db78e3a2331f121c0ccd27f77c0e8010`. The Rust `Session::commit` and
`Session::retry_pending` bodies were acquired with Charon's normal borrow and
type checks. The production tree used for the quality and latency runs is the
same source. [Release candidate](release-candidate.md)

| Entry | Normal-return control flow checked |
| --- | --- |
| Fresh commit | A prepared Session checks the exact-current boundary before delegating the original attempt. A failed head check preserves its returned error. Other statuses refuse the attempt with the existing code and message. |
| Retry | Only a quarantined Session with a frozen pending action and no confirmed result delegates the attempt. The entry reaches Store's idempotent attempt before any separate current-head check. Other states refuse with the existing code and message. |

The structured Rust IR reader evaluated 60 fresh-commit cases and 30 retry
cases across the supported statuses, presence of a confirmed receipt and
absent, mutable or frozen pending material. Fresh commit also varies the
head check result. The Lean model checks the exact route, returned result
category and order of calls, including the document-scope lifetime in the
normal path. A fresh kernel accepted six statements. The same correspondence
rejects changed fresh-status, confirmation and frozen-pending guards. A
substituted proof fails kernel replay.

Aeneas stopped at a borrow cycle when translating the two complete methods.
The checked route tables come from the captured structured Rust IR and a
bounded reader with explicit Rust library models. The reader treats actual
head checking and Store attempts as named call boundaries and tracks exact
error propagation across them. Native heap behavior, unwinding, the memo
scope's internal effects and the callee implementations remain proof
obligations. This evidence covers the entry routes of P4.

All 126 native tests passed on the same release source across Session
protocol, Session documents, replay authority, migration response and the
journal backend. The tests exercise failed and uncertain publication,
retry, authorization and recovery through the existing public paths.

The [Session publication and receipt checks](release-session-chain.md) extend this evidence through the exact-head, attempt and acceptance phases on the same release source.

The [evidence index](evidence/release-session-entry/session-entry-evidence.json)
binds the [replay archive](evidence/release-session-entry/session-entry-evidence.tar.xz)
to the captured IR, six checked statements, negative controls and native receipts.
The archive includes `reproduce.py`, which regenerates the route tables and
runs the proofs and controls with Lean 4.36.0-rc2.
