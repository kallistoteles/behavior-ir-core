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

## Delivery and exact history on the corrected candidate

A fresh strict Charon capture used release source
`5d4e3c5a577e9419ea7337163afbbe7a9889e3ef`. The two public delivery
wrappers, their byte-oriented helpers and the noncommitting route's
actual current-history check were included. The reader covered
15,840 normal-return combinations. It compared all 32 masks of changes
to the five history coordinates, a failed head read, and the named
successful, failed-write and failed-flush sink results. It checked the
order of sink calls, the original reply and receipt, the expected
diagnostic and which session fields each path retains.

An isolated control recompiled the Rust methods with only the stale-head
diagnostic changed. The checker rejected the resulting trace. Lean
checked equality between the captured readiness table and the expected
rule. A fresh kernel accepted that declaration without additional
axioms and rejected a substituted proof term.

The finite route comparison relies on the stated head-read,
serialization, library and sink contracts. Full P6 across every
observer and byte encoder, and deployment storage qualification,
remain open.
[Reproduction archive](evidence/release-delivery-source-correspondence/delivery-source-correspondence.tar.xz) · [Artifact manifest](evidence/release-delivery-source-correspondence/delivery-source-correspondence.json)

## Fragmented migration delivery and interrupted flush

On the fixture-corrected source `02936f349569b0e466331d2ed6f23a57bb824734`, both public
migration delivery methods pass the original text to the respective
Session byte helper. The optimized compiler captures bind the complete
byte slice, including the original final newline. Both byte helpers
reach flush only after a successful `write_all`. Returned I/O failures
leave the undelivered route and its original acceptance information
available for retry.

The pinned Rust compiler also captured the default `Write::write_all`
loop specialized for a sink that supplies `write` without overriding
`write_all`. The branch checker follows the input slice through positive
short writes and retry after `Interrupted`. A successful zero-byte
write on a remaining suffix yields a write error. An interrupted flush
returns an error from Session. A helper control routing a failed write
to flush and a changed standard-loop length update both failed.

A fresh Lean kernel checked six properties of the byte model. They
cover preservation of the original prefix, retaining the suffix after
an interruption, zero progress, preservation of a write error, and
completion only with all original bytes and successful flush. The
model uses the sink's successful write count under the standard Write
contract. The native fixtures check that the accepted bytes are exactly
the reported prefix. A control that accepted flush failure and a
substituted proof term were both rejected.

Ten guest ext4 schedules per run exercised one committed migration and
one refused migration. Each route covered fragmented successful writes,
zero progress, a broken pipe, an interrupted flush and a failed flush.
The eight failed deliveries retained the original response and exact
receipt where applicable. Delivery with a fresh sink and ten fresh
process recoveries returned the exact reply and left all Journal files
unchanged. Both repetitions produced identical reports and files.

Extract the archive and run `python3 -B verify.py .` to recheck the
native traces and compiler branches. Run `python3 -B check_kernel.py
--lean /path/to/lean` with Lean 4.30.0 for a fresh proof check. This
covers migration delivery over the named Write and byte-representation
premises. Full original-observation construction under P6 and actual
deployment qualification remain open.

[Native traces, compiler capture and byte proof](evidence/release-migration-byte-delivery/migration-byte-delivery.tar.xz) · [Manifest](evidence/release-migration-byte-delivery/manifest.json)

## Preparation on the corrected candidate

A strict capture of `5d4e3c5a577e9419ea7337163afbbe7a9889e3ef`
followed the decoded-request, raw-document and intent preparation
entrypoints. The translator reproduced all four earlier Lean
function and type files byte for byte. The checked method bodies
forward the request, program, context or evidence and exact
evaluated parent through the appropriate Store call. A fresh
kernel accepted the three forwarding equations. The controls with
an omitted parent or context and the substituted proof failed.

A separate strict capture reproduced the 88 original normal-return
routes for beginning preparation, finishing it and attaching
authorization. The resulting table passed seven fresh kernel checks.
The reader also exercised 256 combinations of
the two state coordinates and five history coordinates across the
two bundle formats. The legacy format required the exact state
reference. The version-two format also required the exact history
reference. The 223 mismatches quarantined
the preparation and retained the original pending and observation
fields.

The checks rely on the named current-head, invocation, authorization,
document-scope and Rust library contracts. Full P4 and deployment
qualification remain open.

[Reproduction archive](evidence/release-frozen-preparation/frozen-preparation.tar.xz) · [Manifest](evidence/release-frozen-preparation/manifest.json)

## Current-head checks around preparation

A fresh capture of the same candidate connects all three public
preparation methods to the actual Session current-head check,
`Store::current_history` and `Store::head`. The reader verifies
which backend is read and which captured head and position reach
history reconstruction. It checks all five history coordinates,
including changes between the two head reads. Backend errors,
a missing head and history reconstruction errors retain their
specific outcomes.

The 537 routes exercised non-ready sessions, failed first
reads, invocation failures, the second head check and successful
preparation. Cases that failed a gate retained the original pending
and observation fields. The six successful action cases installed
the exact pending parent and bundle. The three successful
noncommitting cases retained the exact original observation and
returned Ready. The Store invocation received the corresponding
original request, context or evidence, and evaluated state.

The 24 distinct control signatures passed a fresh Lean kernel check
against the independent preparation rule. A theorem representing an
omitted second head read and a substituted proof term were both
rejected. The evidence assumes the named backend, history
reconstruction, invocation and Rust library contracts. Full P4 and
qualification on deployment storage remain open.

[Reproduction archive](evidence/release-preparation-head/preparation-head.tar.xz) · [Manifest](evidence/release-preparation-head/manifest.json)
