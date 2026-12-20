# Session establishment and delivery on the frozen candidate

The checked source is commit `42003d56d72d38ef83177634b52a956372626cd4` and
tree `919aa091db78e3a2331f121c0ccd27f77c0e8010`. The two strict compiler
captures bind five Session methods to their exact released bodies.
[Release candidate](release-candidate.md) · [Restart recovery](release-session-restart.md)

| Route | Checked behavior |
| --- | --- |
| Establishment | Session validates the independent origin and head, requires the full actual coordinates to match, checks the origin program even for an empty prefix, reproduces the prefix and audits archived evidence. It seeds the exact current program and rechecks the full head before returning `Ready` with no pending work or receipt. Errors preserve the first failing gate. |
| Committed delivery | The public wrapper forwards the original serialized response bytes. A failed write or flush returns the original acceptance receipt and preserves the undelivered state. After a successful flush, continuation requires both the receipt's current marker and equality with the full current history. |
| Noncommitting delivery | The wrapper forwards the original response bytes. Failed delivery preserves the original response and retention data. A successful flush permits continuation only after the current-history gate. There is no acceptance receipt or commit in this route. |

The checker reproduced 122 establishment paths, including zero-transition
cases, all five changed history coordinates and pairs of competing refusals.
It also reproduced 3,360 delivery cases across the public wrappers and their
byte-oriented helpers. The source checks distinguish a write error from a flush
error and retain the original response, confirmation and pending fields as
required. They rejected six bypassed guards. All 126 native tests passed in a
fresh run across the Session, authority, migration and Journal suites.

Strict Charon capture succeeded for both scopes. Aeneas stopped at a dynamic
I/O type in delivery and a locally quantified type in thread-local support in
establishment. The replay compares normal-return routes against separate expected
calls, outcomes and state. Historical replay, the Store's seed and origin
verification, canonical encoding, formatting, sink calls and Rust library
operations keep their named contracts. The evidence covers the Session gates
and their inputs and outputs. Whole P4, complete origin-to-endpoint replay and
deployment qualification remain open.

Unpack the [replay archive](evidence/release-session-protocol/session-protocol-evidence.tar.xz)
and run `python3 -B protocol-replay/replay_protocol.py`. The output matches
`protocol-replay/protocol-controls-final.json`. The [evidence index](evidence/release-session-protocol/session-protocol-evidence.json)
binds both captures, the source spans and the native test log.

The frozen range, behavior replay success and legacy evidence audit now have
separate compiled route checks. [Origin-to-endpoint replay](release-prefix-replay.md)
