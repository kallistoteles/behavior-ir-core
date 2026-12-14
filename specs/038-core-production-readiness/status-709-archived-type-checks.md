# Exact enum and nominal checks for command archives

The exact Rust trial `1a94c0c551879257bbb7016a01d9b8b679c6ce22` makes the existing per-type checks explicit. The enum route checks the closed descriptor, name and nonempty distinct domain before reading the claimed identity. The nominal route checks the closed descriptor, name, primitive type, explicit scale member and operation and scale bounds before reading the claimed identity. Each route checks the name set only after the claimed identity matches the computed one.

Twelve new and 62 reused roots pass in a fresh Lean kernel. The source-bound correspondence derives the exact selection, first refusal and returned name set for one descriptor under the named closed JSON readers, primitive decoder, identifier, collection, digest and representation contracts. It reuses the already proved canonical hash text decoder. The proof rejects widening the decimal scale bound above 28. Strict translation succeeded after exposing the two typed readers and expressing the nominal scale and hash branches as ordinary functions.

Independent optimized builds agree across 1,588 public decoder observations in both archived and current record formats, including 838 additional type cases. The new corpus generates identities independently and covers both sides of the operation and scale limits, duplicate domains and names, unsupported descriptor kinds and precedence among simultaneous errors. There were 157 acceptances and 1,431 refusals. All 74 existing tests pass across six command, record and replay suites.

The proof covers an individual typed archive entry on the trial tree. The catalog traversal and its order and uniqueness composition, remaining archive decoding and full release qualification remain open.

[Review patch](evidence/archive-types709/archived-type-checks.patch) · [Evidence manifest](evidence/archive-types709/archive-index.json) · [Packet verifier](evidence/archive-types709/verify_packet.py) · [Production readiness assessment](readiness.md)
