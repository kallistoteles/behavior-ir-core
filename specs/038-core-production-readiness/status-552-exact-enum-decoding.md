# Stage 552 — Exact ordered enum decoding

The enum-section proof establishes the value and first refusal returned by the extracted Rust `wire::decode_module_enums` on the explicit generic list-loop candidate from [Stage 551](status-551-ordered-list-decoder.md). The subject is commit `a8f819ba25fdcc51dea9aab088058f0d146498bd`, tree `d5700c0ecc138a5844cc7483d35c69566b473240`. It covers the root read and the exact `Vec<WEnum>` in source array order. It also checks the returned root object with the `enums` key consumed.

Each entry opens the object, reads the identifier, reads and decodes the array of string values, reads the location, and checks for unknown keys. A refusal in any reached step is returned in that order. The proof composes the checked ordered list decoder and the exact object closure law. It preserves empty arrays, vector contents and order, and the behavior of accepting string values without applying identifier validation to those values.

Four roots and their declaration dependencies pass replay into a new default Lean kernel. A forged proof fails kernel replay. A second control changes enum values to use the identifier filter, and Lean rejects the corresponding equivalence proof at the enum entry. The evidence records the generated Rust extraction, Lean sources, complete declaration-closure axiom list, and replay receipts.

The theorem takes explicit premises for object opening and identifier and location reads, as well as array accessor, formatter, and map representation laws. The extraction retains external boundaries for location decoding, identifier recognition and path construction. Composing this result with the public module decoder and independently relating the remaining premises to actual Rust and library behavior are open. Stage 551 supplies native exact comparisons on this same Rust source.

The [evidence packet](evidence/commit-and-enums555/archive-index.json) contains the proof and both controls. Run `python3 -B verify_packet.py` from that directory to check the published bindings and receipts.
