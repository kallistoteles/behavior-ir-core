# Exact identity preimages through public module admission

The actual Rust sources for module construction and both module identity formats are now checked together on tree `f991097c41674442399c5141b2b660d536ddb47b`. This is the tree qualified in the resident latency and Journal recovery runs.

The new proof follows the successful path from public in-memory admission through the ordered identity table and into the exact Legacy or CommandIntents hash preimage. This removes the opaque whole-hash contracts from that proof. Legacy saturates its count at the unsigned 32-bit maximum. CommandIntents preserves the checked length behavior. The construction proof preserves the earlier refusal path when diagnostics have already accumulated. The separate count and text refusal roots are checked on the combined source.

Ten proof roots replay in a fresh Lean kernel, which also refuses the substituted public-admission proof. The count agreement now applies at representable inputs, so it avoids requiring every arbitrary mathematical list to fit a native counter. The successful construction proof takes the size bounds for the selected format. Ordered map access and iteration, capacity, string borrowing, SHA-256, and the remaining semantic phases are explicit premises. The exact-source native comparison for 35 module results and 474 identities is retained in the earlier evidence for this same tree.

[Evidence index](evidence/combined-module-identity669/archive-index.json) · [Receipt verifier](evidence/combined-module-identity669/verify_packet.py)
