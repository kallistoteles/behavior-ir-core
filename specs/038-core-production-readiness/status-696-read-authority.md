# Read replay module binding and combined release candidate

The exact combined candidate is `6913f619654afcaf8783ce6852f19f547fb37020`. Its complete review patch applies to the previously measured tree and reconstructs the candidate's exact Git tree. The patch changes four Rust files and two closed evidence schemas.

Strict translation and fresh Lean kernel replay establish eleven scoped results. The actual read selector preserves the original rule for an absent evaluation marker and refuses unknown markers. For either recognized read format the constructor binds a successful selector to the module's actual digest, profile and serialized representation. A malformed marker in an otherwise recognized v1 record produces a refusal instead of a replay token. The check on an existing token accepts exactly when all three module bindings agree. In particular, equal semantic digests and profiles leave the wire representation check in force.

The proofs use explicit contracts for field lookup, string and byte comparison, and canonical module serialization. The only change to the emitted function text qualifies a constant whose generated name is shadowed by the parameter named `record`. The fresh kernel rejects the wrong proof. The unchanged theorem also rejects a model that bypasses the wire representation check. A combined action replay translation encountered an unsupported higher-ranked library signature. The scoped action profile shape proof remains valid.

In an independent native probe, the prior read trial checks twelve prepared tokens from both wire formats. Each accepts the admitted source, refuses a source with the same semantic digest and profile but changed wire representation, and refuses an unrelated module. The exact read and action results in the prior stages remain tied to their own trial subjects.

The combined candidate is undergoing repository quality and resident latency qualification. The existing p95 measurement belongs to the prior selected source. Complete native-to-model correspondence and intended-device durability remain open.

[Review patch](evidence/read-authority696/release-candidate.patch) · [Evidence manifest](evidence/read-authority696/archive-index.json) · [Packet verifier](evidence/read-authority696/verify_packet.py) · [Production readiness assessment](readiness.md)
