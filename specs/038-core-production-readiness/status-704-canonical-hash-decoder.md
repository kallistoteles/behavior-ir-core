# Canonical SHA-256 text decoding through archived decision replay

The exact Rust trial `3749767742b70046922b7dfa1fd231291ecab1c7` decodes the canonical lowercase SHA-256 text in one traversal. Strict translation captures the length and prefix guards, lowercase nibble classification, indexed pair decoding and record-error adapter. A previous loop form with a direct return on an invalid digit reached an unsupported compiler path. Returning the result through the loop exit yields a complete strict extraction.

Seven new roots and 16 rebound roots pass in a fresh Lean kernel. The source-bound correspondence derives the exact 32 output bytes under the named byte-view, prefix and formatting contracts. The parser refuses the wrong prefix, length or digit and the record validator preserves the diagnostic. The composed proof supplies the hash check to the shared header and archived action replay route. A substituted kernel proof is refused, and the unchanged parser theorem rejects a model that bypasses the canonical prefix.

Independent optimized baseline and trial builds match all 10,101 observations. They cover 1,443 accepted inputs and 8,658 refusals. The oracle checks every decoded byte and the exact public text and borrowed-record outcomes. The matrix includes ASCII substitutions at every position, multibyte text, length boundaries and all 256 byte values with representative placement.

This hash parser trial is separate from the packaged candidate. Whole typed-body validation, current validator correspondence and full production qualification remain open.

[Review patch](evidence/canonical-hash704/canonical-hash.patch) · [Evidence manifest](evidence/canonical-hash704/archive-index.json) · [Packet verifier](evidence/canonical-hash704/verify_packet.py) · [Production readiness assessment](readiness.md)
