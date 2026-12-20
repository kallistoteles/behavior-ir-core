# Ordered current-record reason checks

The isolated candidate `09f5808e380cce8ff2ab378ebaf7bf5fb5d186b2`
checks each reason in array order with a checked index. The per-entry check
borrows that item only for the existing rule that rejects explicit null in
`path` or `details`. The scan stops at the first rejection. Its result flows
through the current-record validator after the header check and before trace
validation and common evidence validation.

The initial iterator and indexed variants both reach the translator's limit
on nested borrows. Isolating the per-entry borrow allows direct translation.
Clippy then found the inherited `while let` loop in trace projection. The
final Rust tree uses `for` at that site, and the same projection proof checks
the newly extracted loop. Both earlier extraction failures and the lint
failure remain in the packet.

Twenty proof statements replay in a fresh kernel. The four new statements
check the indexed reason, the scan's first refusal, the raw reason field and
composition through the current-record validator. A model that skips the
first reason error fails the correspondence. The proof names its JSON,
collection and Option primitive contracts. Three application phase contracts
remain for decode, trace validation and the shared validator.

Separate optimized binaries match all 5,498 complete public record cases.
The 12 new cases cover valid reason paths, explicit null in either field and
precedence over competing common-record errors in both current profiles.
The five existing projection tests and scoped release-profile Clippy pass on
the same tree. [Release candidate assessment](release-candidate.md)

The [review patch](evidence/current-record-reasons731/current-record-reasons.patch)
is restricted to `record.rs`. The
[offline verifier](evidence/current-record-reasons731/verify_packet.py)
checks the native, extraction, proof and lint receipts and their source bindings.
