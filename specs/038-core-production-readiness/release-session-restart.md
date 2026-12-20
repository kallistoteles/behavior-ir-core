# Session restart recovery on the frozen candidate

The checked source is commit `42003d56d72d38ef83177634b52a956372626cd4`
and tree `919aa091db78e3a2331f121c0ccd27f77c0e8010`. Both captured function
bodies match the released source at their compiler-recorded positions.
[Release candidate](release-candidate.md) · [Recovery support](release-session-recovery.md)

| Recovery route | Checked behavior |
| --- | --- |
| Committed action | Reestablish the expected Session and require the complete original response and exact historical parent. Compare the successor's bundle, authorization context, state and previous record before passing the original inputs to Store. Session installs acceptance only after Store reports recognition of the existing publication. |
| Uncommitted action | Require an absent successor, the exact current parent and current behavior, and an exact source match for v2 support. Restore the original bundle, context, response and operation ID as a frozen pending action in quarantine. The restart route makes no commit call. |
| Noncommitting observation | Require an observation envelope, no commit bundle or context, an exact archived parent and the original response and diagnostics. Refuse an allowed action on this route. Restore an undelivered observation tied to its original parent and ID. This route makes no commit call. |

The checker walked 254 abstract normal-return branches in `Session::recover`
and 51 in `recover_observation`. These counts include compiler-duplicated paths
and symbolic alternatives. They measure checker coverage. Five inverted guards
were rejected, covering historical replay, predecessor identity, the Store's
existing-publication result, current source equality and allowed-action refusal.
All 126 native tests passed in a fresh run across the five Session, authority,
migration and Journal suites.

Strict Charon capture succeeded on the candidate. Aeneas stopped at a
higher-ranked callable type. The replay uses a bounded reader of the captured
Rust IR and a separate set of expected arguments and gates. It abstracts
unwinding, library internals, Session establishment, the Core replay and Store
callbacks. Store idempotency and physical persistence remain separate
obligations. This evidence does not close P4 or qualify deployment.

Unpack the [replay archive](evidence/release-session-restart/session-restart-evidence.tar.xz)
and run `python3 -B restart/check_controls.py restart/ReleaseSessionRecoverRestart.llbc`.
The output matches `restart/restart-checks.json`. The [evidence index](evidence/release-session-restart/session-restart-evidence.json)
binds the captured source, compiler receipts and native test log.
