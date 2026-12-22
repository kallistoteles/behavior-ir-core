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

## Journal advancement during delivery

The corrected candidate ran six native schedules on guest ext4.
A committed action and a retained binding refusal each used a real
Journal with separate Session and writer handles. The writer either
left the head fixed or committed a successor inside the Session sink's
final flush. With a successor, the flush either succeeded or reported
failure after the successor was committed. Each route also received
a write returning zero after its first short write.

An interrupted write retried. A zero-byte write stopped before flush.
A failed flush preserved the original response and the undelivered
status even when the head had moved during the call. A fresh sink got
the complete original bytes. With a fixed head the live Session returned
to Ready. With a successor, it delivered and entered Quarantined. The
action receipt still named the original event, and the refusal carried
no acceptance receipt.

A separate process reopened each Journal. It recovered the same response
and reproduced the independently expected event sequence and final rows.
All Journal files were byte-identical across reopen and redelivery. A
recovered old action still could not continue. Recovering a refusal against
the independently established current head allowed the Session to proceed
from that head. All six schedules reproduced identically in a separate
directory. The report checker rejected three altered products (response,
continuation status and event set).

These runs cover the Session's handling of the selected sink results and a
real competing Journal writer. Whole P6 correspondence and interruption
qualification on deployment storage remain open.
[Reproduction archive](evidence/release-delivery-flush-schedules/delivery-flush-schedules.tar.xz) · [Artifact manifest](evidence/release-delivery-flush-schedules/delivery-flush-schedules.json)

## Commit acceptance through delivery on the corrected candidate

A strict compiler capture from the corrected release connected the
public `commit` and `retry_pending` calls through the change attempt,
receipt construction and public delivery. The checker carried the
actual pending input, history, retained response and receipt through
the same captured Session state. It checked the exact backend commit
arguments and confirmed that Session freezes the pending input before
calling either Store commit route.

The composed reader checked 8,232 delivery combinations across fresh and
already-accepted Store results, both context modes, the checked history
mismatches and unavailable reads at three observation points, and the
named sink outcomes. It also checked 18 refusal and Store-error cases.
An accepted response could still be delivered when a later head differed.
Continuation required exact accepted-event and acceptance-head reads, a
successful write and flush, and a matching current head at delivery.
Failures preserved the exact original receipt where present.

In a separately compiled Rust control the reconstructed history carried
the parent position in place of the accepted event position. The
checker rejected that receipt and its event lookup. A fresh Lean kernel
checked the captured readiness table against the independent rule and
rejected a substituted proof term.

The checks assume the named Store, library, serialization and sink
boundary results. The complete support-publication and recovery path,
P4 and P6 composition across all profiles, and deployment qualification
remain open.
[Reproduction archive](evidence/release-acceptance-to-delivery/acceptance-to-delivery.tar.xz) · [Artifact manifest](evidence/release-acceptance-to-delivery/acceptance-to-delivery.json)

## Recovery support before commit on the corrected candidate

A single strict extraction connects `commit_with_recovery` to the actual
captured commit and delivery functions. The checker validates the support
record's operation ID, original parent, bundle, response, context and
provenance at the backend boundary. When persistence reports success,
the same Session record continues into commit. When it reports failure,
the checker verifies that the Store commit route has no call, the
operation ID stays pinned and the original pending material stays intact.

The capture passed 324 composed delivery cases and 36 cases with failed
support persistence. A further 22 cases exercised front-door refusals,
provenance errors, stale or unavailable heads and Store errors. Four
sequences ran an initial support failure, a rejected different-ID
attempt and a successful retry with the same support. Their 12 delivery
checks preserved the original response and receipt. The two
noncommitting retention sequences saved the original observation
without issuing a Store commit.

A separately recompiled control with an empty retained response was
rejected at the support boundary. A fresh Lean kernel checked the
captured completion and continuation table against its expected rule
and rejected a substituted proof.

The inputs include named results from the backend, provenance and sink.
The actual Journal's related support retry schedules are recorded
separately. Full P4–P6 correspondence and interruption qualification on
deployment storage remain open.
[Journal retry schedules](release-journal-publication.md#completing-a-retained-support-barrier-on-retry) · [Reproduction archive](evidence/release-support-to-delivery/support-to-delivery.tar.xz) · [Artifact manifest](evidence/release-support-to-delivery/support-to-delivery.json)

## Recovery authority after restart on the corrected candidate

A fresh strict extraction tied `Session::recover` and the noncommitting
observation recovery route to the corrected source. The checker walked
305 normal-return exits under the named boundary model. It checked the
actual arguments to replay, archive lookup, Store confirmation and
receipt installation. Recovered actions with an existing event require
the exact original bundle and context, parent and previous record, and
a Store reply marked already accepted. A pending action with an absent
event keeps the exact frozen request and can retry only from its
established original parent and admissible source. Observation recovery
retains the response without calling Store commit.

Sixteen action exits installed the accepted receipt. Eight kept their
original request quarantined for retry without a Store attempt. Four
retained a noncommitting response. The remaining exits rejected the
request or delegated it to the observation route. A separate compilation
that failed to freeze the pending retry was rejected on all eight
affected exits. The other 297 exits reproduced their original categories.

A fresh Lean kernel checked the captured exit signatures against their
independent authority rule and rejected a substituted proof. The
Session establishment, replay, Store and library calls still retain their
named contracts. Whole P4, P7 and P8 correspondence, and qualification on
deployment storage, remain open.
[Reproduction archive](evidence/release-frozen-restart-correspondence/frozen-restart-correspondence.tar.xz) · [Artifact manifest](evidence/release-frozen-restart-correspondence/frozen-restart-correspondence.json)

## Session establishment and origin validation on the corrected candidate

A fresh extraction of the corrected candidate followed the public
`Session::open` method into its actual origin-validation method.
The reader checks that the original program and full origin reference
reach the snapshot constructor, and that exact reconstructed facts
reach the initial reference check. An error in either operation stops
establishment before replay.

There were 422 cases across empty and eight-event prefixes. Each of the
three history comparisons exercised all 31 nonempty mismatch masks of
the five reference fields. The other cases checked individual failures
and which failure takes precedence when two stages fail. Ready required
successful replay, the archived policy audit, seeding at the exact head
and a final matching head read.

A separate Rust compilation substituted the current program for the
origin program. The checker rejected the call with the wrong program
at both prefix lengths. A fresh Lean kernel checked the captured gate
order and the successful empty-prefix route against their stated
properties. The wrong-proof control failed.

The snapshot reconstruction, initial reference comparison, replay,
policy and library operations retain their named boundary contracts.
Whole P4 and P7 correspondence and qualification on deployment
storage remain open.
[Reproduction archive](evidence/release-frozen-session-admission/frozen-session-admission.tar.xz) · [Artifact manifest](evidence/release-frozen-session-admission/frozen-session-admission.json)

## Continuing after migration delivery

The strict capture uses source `02936f349569b0e466331d2ed6f23a57bb824734`. It follows
`MigrationSession::into_session` through the actual Session current-history check,
`Store::current_history` and `Store::head`. It checks the Store argument and the
position and exact head used to reconstruct history. Refusals preserve their
exact diagnostic and leave the program unchanged.

The 5,600 cases compare the exact wire program, behavior version,
semantic profile and schema. They include all changes to the five history
coordinates and the named backend, missing-head and history-reconstruction
failures. Only the two cases with the exact program and exact observed head
returned a Session. The 100 distinct signatures, plus two authority
properties, passed a fresh Lean kernel check. The separate compilation with
changed diagnostic text failed the reader. A table accepting an obsolete head
and a substituted theorem proof also failed.

In four Journal schedules, a migration reply was delivered before the handoff.
A separate writer could publish a successor in that gap. The obsolete Session
then returned `SESSION_HISTORY_MOVED`. Changing wire metadata while preserving
behavior identity, profile and schema gave `SESSION_PROGRAM_MISMATCH`, including
when the other writer had already advanced the Journal. Both repetitions matched
ordinary reference execution and the original Journal files.

The proof uses the named program projections, backend read, history
reconstruction and library contracts. Full P4 and P8 correspondence and
qualification on the intended filesystem remain open.

[Strict capture, kernel replay and native results](evidence/release-migration-continuation-head/migration-continuation-head.tar.xz) · [Manifest](evidence/release-migration-continuation-head/manifest.json)

## Session lifecycle correspondence on the exact v0.17.0 preview

The runtime source comparison covers 353 entries across the workspace
manifest, lockfile, Cargo configuration and crates. Alongside the
version update, the one Rust source change adds the repository check
that a result-state position equals its event position.

All 119 compiler-emitted bodies from the Session and MigrationSession
modules matched the audited reference in the deployment build. A second
comparison used the packaged Linux musl compiler profile and shared
dependency inputs. All 119 bodies matched there as well, including
preparation, support retention, commit, restart, delivery and retry.
The fresh Linux executable reproduced the archived package byte for
byte, and its Session capture matched the retained package capture.

The archived lifecycle checks were rerun from eight published packets.
Six included fresh Lean kernel checks. These cover establishment,
preparation, support and commit, restart authority, delivery and
migration byte delivery within their original boundary contracts. The
full P4 relation still requires the Store, history reconstruction,
semantic execution and library dependencies under those contracts.

[Session comparison and reproduction record](evidence/release-integration-preview-session/manifest.json)

## Recognizing an accepted Store event on the exact v0.17.0 preview

Session delegates action recovery to Store and requires an already
accepted result before installing receipt information. The packaged
Store compiler capture has 879 normal control-flow blocks. The 163
reachable after matching the existing event exclude the backend
publication call and the success assignment for a fresh commit.

The only successful assignment in that region carries the existing
event's record identity and result state. A fresh Lean kernel checked
13 graph properties, including the required comparisons of the
original bundle and parent, the stored bundle digest, the previous
record and the independently read canonical history. The v2 route
requires historical decision reproduction and an accepted evidence
check before reaching that receipt. The graph follows normal compiler
successors. The backend, history, library and verification callbacks
retain their documented contracts.

Six existing native recovery cases passed against the preview
deployment libraries. They include late retry after a newer commit,
a backend write-counter check, lost acknowledgement and retained
context and command occurrences. The complete P4 and P5 relations,
including device effects, remain open.

[Store retry certificate and native receipts](evidence/release-integration-preview-store-retry/manifest.json)

## Delivery and next preparation on the exact v0.17.0 preview

Probes linked to the packaged Linux musl release reproduced the
complete original replies and Journal inventories in six archived
action and refusal schedules and ten archived migration-byte
schedules. They cover final flush failures, interrupted or partial
writes, and another writer advancing the Journal during delivery.

Two additional schedules first completed delivery, then let a
separate writer append an event that kept the exact state digest and
changed the history reference. The old Session refused its next
preparation without appending an event. Fresh recovery reproduced the
original bytes with the original receipt where present. Both
schedules repeated with the same results.

The packaged Store compiler capture connects success and failure
returns to the transport calls, exact history comparison and the
fresh check at the next preparation. A fresh Lean kernel checked
31 normal-path graph claims and eight model claims and rechecked the
six archived byte-loop claims. A successful flush acknowledges the
supplied sink. Complete P6 and P8 correspondence, the physical
storage premises, and production qualification remain open.

[Packaged delivery and subsequent preparation evidence](evidence/release-integration-preview-delivery-composition/manifest.json)

## Journal advancement during Session preparation on the v0.17.0 preview

A second native Journal writer advanced the exact head at the first state
read of an invocation. The reader had already begun preparation at the
established parent. The earlier compiled check covers the initial and
final head comparisons. The native schedule now exercises the window
between them with a real publication.

The packaged-library probe ran 36 schedules across decoded requests, raw
documents and capability intents in the legacy and CommandIntents
profiles. Twelve stable controls preserved the original allowed or
refused observation. The 24 advancing schedules all returned
`SESSION_HISTORY_MOVED` and quarantined the old Session with no published
operation of its own. Twelve of those successors had identical state
content to the parent. Six of those were v0.8 command-only events with one
recorded command intent each.

A new process checked the independently expected complete head, then
reproduced the exact observation and diagnostics for the request at that
head. Each reopen preserved the entire Journal file inventory. The 36
schedules reproduced byte for byte. The verifier rejected an incorrect
refusal receipt.

These schedules cover an interleaving in P4 and P8 for two selected
program profiles. The complete native admission, recovery and
composition relations and deployment-device qualification remain open.

[Reproduction archive](evidence/release-integration-preview-prepare-race/preview-prepare-race.tar.xz) · [Artifact manifest](evidence/release-integration-preview-prepare-race/manifest.json)

## Read query errors across process restart

The repaired release libraries exercised overflow during query membership
under wire 0.7 and 0.8. The packaged CLI matched the complete original
Session response and diagnostics in both profiles. The legacy record retains
the rows that reproduce the same error. The current record retains the
structured numeric failure. The extracted read record and the invocation
both replay in the packaged CLI.

Each profile has one uninterrupted retention and one worker exit after the
original observation was retained and before its reply. Four fresh Session
recoveries reproduced the original answer. On each recovery a partial write
and a final flush failure left the exact response available for another
attempt. The exact retry succeeded. The Journal kept its original genesis and
head and added no event. Its files matched the uninterrupted run byte for byte.
The selected checks use a guest process restart. The intended device and the
full native correspondence remain open. [Reproduction archive](evidence/release-read-recovery-session/session-overflow.tar.xz) · [Receipts](evidence/release-read-recovery-session/results.json)

## Session establishment on a moving head

The repaired release libraries exercised each of nine normal head-read
positions at both an empty prefix and a two-event prefix. A separate
Journal writer advanced the exact history before the selected read,
while preserving the content-state digest. All 18 in-flight opens
refused the earlier head. In each case a fresh Session at the exact new
head prepared the next invocation with the same bytes as the in-memory
reference. The Journal gained only the competing writer's event and
preserved every prior file. Both full runs reproduced their receipts
byte for byte. The earlier sibling check also refused a different event
identity at the same state and position.

Five compiled bodies bind the complete history comparison, selected
establishment gates and next preparation to the same exact packaged
source. The kernel checked six laws using nondecreasing authoritative
head observations and the complete final comparison. Four changed
compiled inputs and an incorrect theorem type failed their checks.
The full P4 and P7 relations remain open across the Store, policy, replay
and representation premises. [Reproduction archive](evidence/release-read-recovery-session-head/session-head-movement.tar.xz) · [Results](evidence/release-read-recovery-session-head/summary.json)

## Continuation after an uncertain recovery read

Both native builds of the v0.17.0 read-recovery preview reproduced ten
action and migration schedules. Each recovered the accepted operation
in a fresh Journal instance, forced an original-response flush failure
and then delivered the original bytes with the same receipt.

A failed read of the accepted event or the current head preserved the
accepted event and reply. It withheld continuation. A separate process
also advanced the Journal during the current-head read while preserving
state identity. That case preserved both events and withheld continuation
from the older recovery. A failed head read after successful delivery
left the Session quarantined even when its acceptance-time receipt had
observed the then-current head.

Fresh recovery reproduced the original event and response without
appending. The original operation could continue after fresh checks
when its full history was still current. The advancing scenarios
preserved the newer head and withheld continuation for the older event.

The compiler reader tied these checks to ten bodies from the exact
package capture. Its normal-return projection matched 81 combinations
of read and delivery outcomes. A fresh Lean kernel checked six statements
and refused a substituted proof. Three changed compiler passages and
an altered saved receipt also failed their checks. The retained Store,
library and transport contracts bound the scope of the projection.
Complete P4, P6 and P8 correspondence remains open.

[Reproduction archive](evidence/release-read-recovery-continuation/recovered-session-continuation.tar.xz) · [Verification summary](evidence/release-read-recovery-continuation/summary.json) · [Checksums](evidence/release-read-recovery-continuation/SHA256SUMS)
