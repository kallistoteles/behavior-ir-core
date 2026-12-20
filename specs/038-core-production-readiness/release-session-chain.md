# Session publication and receipt checks on the frozen candidate

The checked source is commit `42003d56d72d38ef83177634b52a956372626cd4`
and tree `919aa091db78e3a2331f121c0ccd27f77c0e8010`. The checks extend the
published commit and retry proofs through the Session's exact-head check,
Store attempt and acceptance handler on that same source.
[Session entry checks](release-session-entry.md) · [Release candidate](release-candidate.md)

| Phase | Checked result |
| --- | --- |
| Exact head | A fresh attempt requires a successful read whose complete HistoryRef matches. A moved head quarantines the Session with the existing error. A failed read quarantines it and returns the original error. |
| Store attempt | Session becomes quarantined and freezes the original pending material before calling Store. It supplies the original program, evaluated state and bundle. If authorization context is present, it calls Store with that exact context. A Store error leaves the original frozen and returns the error. |
| Acceptance | A successful Store result reaches acceptance with the original pending parent. Session derives the confirmed history from the accepted result and parent store, installs the matching receipt, and enters `CommittedUndelivered`. |
| Continuation | Session reads the accepted event at its resulting position, then reads the current head only if the event matches. Continuation requires two exact references. A read failure preserves the original receipt and disables continuation. |

A fresh Lean kernel checked 21 statements, including the entry proofs and
compositions across the checked Session phases. The three strict captures
cover 315 control-flow and equality cases. The equality checks exercise all
32 combinations of matching and differing history coordinates. Nine altered
control flows and a substituted proof fail replay. All 126 existing native
Session, authority, migration and journal tests passed on this candidate.

Aeneas stopped at a borrow cycle for the full methods. The evidence uses a
bounded reader of the captured, borrow-checked Rust IR and proves the resulting
normal-return routes against separate Lean models. The reader models the
necessary Rust library behavior and observes named Store calls at their
boundaries. Store publication, history acquisition and the exact behavior of
those callbacks remain separate obligations. P4 also still requires the
remaining Session paths, including establishment, preparation, authorization
attachment and recovery.

The [preparation and authorization evidence](release-session-preparation.md) checks those entry routes on this same candidate.

The [evidence index](evidence/release-session-chain/session-chain-evidence.json)
binds the [replay archive](evidence/release-session-chain/session-chain-evidence.tar.xz)
to the exact source, captures, native tests and proofs. Run `reproduce_chain.py`
from the unpacked archive with Lean 4.36.0-rc2 to regenerate the tables and replay
all nine controls and the fresh-kernel check.
