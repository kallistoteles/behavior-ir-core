# Semantic failure validation order and trace outcome trial

The unchanged semantic failure validator on the published Stage 721 Rust tree
checks the error code first, then the node identity, then each operand in
stored order. For each operand it checks the identity before canonicalizing
the value. The source-bound Lean proof establishes the exact first refusal with
its diagnostic and the order of the checks.

The original Rust body and canonical hash parser translate under the strict
tool configuration. The selector adds the precise standard-library
`str::as_bytes` body, whose byte view is checked by the existing narrow string
primitive. The theorem names the storage, string, display and canonical JSON
relations it consumes. The canonical JSON formatter and its error display
remain explicit boundaries. A fresh kernel accepted 13 roots. Both the
wrong-proof control and a model that skips a refused operand fail.

The full parent trace outcome path remains open. The first strict extraction
of that path stopped because the string byte-view pass lacked the actual
standard-library body. Including the string implementation exposed an
unsupported function-pointer lifetime at the JSON `as_str` call. The
[trace trial](evidence/semantic-failure-order723/direct-trace-outcome.patch)
uses direct typed JSON matches for lifecycle identities and skipped outcomes.
Extraction then reaches separate derived-deserializer and shared-borrow join
limits. The failures and the exact options for all four extractions are
retained.

The separate trace trial matches the Stage 721 compiler output in 5,396 native
observations through text, owned and borrowed validation. This includes the
earlier 5,274 cases and 122 focused cases across both record generations.
The added cases cover command site completeness, typed lifecycle identities,
skipped predicates and the first diagnostic for structured failures.
The Rust trial is scoped to native compatibility. The 13 proofs apply to the
unchanged Stage 721 semantic failure validator. Full trace outcome
correspondence and whole production qualification remain open.

The [evidence index](evidence/semantic-failure-order723/archive-index.json)
binds the extraction receipts, the Lean proof and both native products.
The [offline verifier](evidence/semantic-failure-order723/verify_packet.py)
checks those bindings and the exact compatibility counts.
