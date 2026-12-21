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

## Recovery through delivery

The composition checks connect the archived recovery route to the actual receipt
produced by the compiled acceptance handler and then to the public delivery method.
Each capture is bound to the same frozen source and matched against its earlier
published evidence index. The earlier recovery checks still require the Store to
recognize the original publication before the committed route can install a receipt.

The joined reader checked 1,029 committed-delivery combinations and 21
noncommitting-delivery combinations. It varied the full history coordinates and
read failures at acceptance and delivery, and distinguished write failures from
final flush failures. The committed-delivery reader used the actual status,
history and receipt from the preceding compiled handler. The noncommitting
delivery reader called the compiled exact-head comparison. Three bypassed
guards were rejected.

Four statements over the captured committed-delivery table passed a fresh Lean
kernel check. After a successful flush, a recovered action becomes ready only if
the accepted event and head matched when acceptance was installed and the head
still matches at delivery. An older accepted result can still be delivered. A
failed write or flush retains the original receipt and undelivered state.

These are normal-return Session control-flow checks under the named Store,
serialization, library and sink contracts. Full Rust correspondence and
production storage qualification remain release criteria.
[Production release decision](release-candidate.md#production-release-criteria-still-open)

```sh
python3 -B verify-recovered-continuation.py recovered-continuation-evidence.tar.xz \
  recovered-continuation-evidence.json --lean /path/to/lean
```

[Verifier](evidence/release-recovered-continuation/verify-recovered-continuation.py) · [Evidence archive](evidence/release-recovered-continuation/recovered-continuation-evidence.tar.xz) · [Evidence index](evidence/release-recovered-continuation/recovered-continuation-evidence.json)

## Original read delivery after a schema and program migration

A Journal held three retained noncommitting observations from wire 0.7
before migrating to wire 0.8. The original value, binding refusal and
division-by-zero error survived recovery in a fresh process. For each
observation, a partial write and a final flush failure left the original
bytes available for retry. The exact retry succeeded. The retained operation
required its original historical program, and passing the pre-migration
head as the expected current head was refused.

The two delivery routes preserved their respective authority. The old
live Session sent its original response and remained quarantined when the
other Journal handle advanced history. Fresh recovery independently
established the new head and reproduced the original observation under
the historical program. Its next read then used the target schema and
program and returned 4, while the old read retained 3. All six Journal
files had identical bytes across recovery, and neither route created a
new event.

The four full responses and their diagnostics also agreed with the
packaged CLI on separately supplied snapshots. Changing the valid
target expression produced 5 and changed its complete response.
This is native evidence for this P4/P6/P7 composition through the public
Session and CLI. The general representation relations and P8 proof,
and interruption qualification on production storage, remain open.

[Reproduction archive](evidence/release-observation-migration/observation-migration.tar.xz) · [Artifact manifest](evidence/release-observation-migration/observation-migration.json)
