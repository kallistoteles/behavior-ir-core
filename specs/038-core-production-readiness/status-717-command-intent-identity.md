# Checked command intent identity writer

The isolated Rust trial `a4c33b44c34abee7d781ca1f69c24e41a58f4403` changes the loop in `admit/hash.rs` to expose its ordered checked writes to strict extraction. It retains the domain, declaration digest, count framing, field order, scalar encoding and first error. The original loop failed strict translation because the translator cannot handle its early returns. The review patch reproduces the exact trial from Stage 716.

Fifteen new and 174 reused roots passed fresh Lean kernel replay. The writer proof checks that the actual Rust loop writes the declaration digest, the checked four-byte field count and each name and value in declaration order. It ties the exact returned bytes to the input of the digest under the named SHA-256 contract and buffer-capacity premise. The scalar proof checks the stored-value branches, including empty and present options, signed integers, string length checks and rejection of entities and exact values. Decimal normalization remains a named operation and length premise. The earlier archive traversal proofs retain their typed intent constructor and bag contracts.

Separate optimized baseline and trial libraries agree on 5,004 public record observations and all 74 existing tests pass. A standalone encoder recomputes 396 distinct identities for 1,636 accepted command occurrences across record versions 0.7 and 0.8. Both builds accept all 96 new correctly encoded controls and reject all 96 with a changed preimage, including omitted domain separator, swapped declaration bytes, reversed count bytes and a changed value byte.

This evidence concerns a separate source trial. The released candidate still requires constructor and bag correspondence, whole-release qualification and durability checks on the intended storage device. The trial does not carry a new latency measurement.

[Evidence index](evidence/intent-writer717/archive-index.json) · [Independent packet verifier](evidence/intent-writer717/verify_packet.py) · [Exact review patch](evidence/intent-writer717/checked-intent-writer.patch)
