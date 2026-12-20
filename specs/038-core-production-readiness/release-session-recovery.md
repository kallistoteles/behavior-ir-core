# Session recovery support on the frozen candidate

The checked source is commit `42003d56d72d38ef83177634b52a956372626cd4`
and tree `919aa091db78e3a2331f121c0ccd27f77c0e8010`. It is the same candidate
used for the Session publication, preparation and latency checks.
[Release candidate](release-candidate.md) · [Session publication and receipt checks](release-session-chain.md)

| Route | Checked behavior |
| --- | --- |
| Action | Session rejects invalid or replacement IDs and freezes the exact original ID before calling the support backend. It supplies the original parent, bundle, response and context. Only an acknowledged support write permits the ordinary commit. A support error leaves the action quarantined, with the original retained for retry. The checked ordinary commit and retry guards both block this state. |
| Noncommitting observation | Session checks that the archived event is the exact original parent and retains the original response with neither a bundle nor an authorization context. An acknowledged write enters `ObservationUndelivered`. An uncertain write leaves the original ID and response available for retry. No route calls the ordinary commit. |

A fresh Lean kernel checked ten statements over 2,880 action and 3,840
observation cases in the finite normal-return model. The same equations reject
an altered ID guard, premature preparation before support acknowledgement,
and loss of the undelivered state. A substituted proof is rejected in fresh
kernel replay. The evidence also binds the candidate's 126 previously passing
native Session, authority, migration and journal tests. They exercise both
before-write and after-write faults, original-ID retry and fresh recovery.

The broad Aeneas translation stopped on a Store loop. The scoped extraction
keeps the archived history read and Store calls as explicit boundaries. Its
full Aeneas translation also failed, so the checked route tables use a bounded
reader over the strictly extracted Rust IR. Operation ID validation, the
provenance callback, Store, the support backend and the named Rust library
operations retain their contracts in this model. The proof covers the order of
calls and the support record passed across the boundary. It leaves physical
persistence, restart reconstruction and the remaining P1–P8 obligations open.

The [evidence index](evidence/release-session-recovery/session-recovery-evidence.json)
binds the [replay archive](evidence/release-session-recovery/session-recovery-evidence.tar.xz)
to the exact source, captures, route tables and native results. Run
`reproduce_recovery.py` in the unpacked archive with Lean 4.36.0-rc2.
