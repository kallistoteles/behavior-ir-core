# Wire-version selection and decoder entry

The actual public text extraction now includes the decoder entry and recursive wire length check. The checked route parses the ordinary JSON, opens the object, consumes `ir_version`, validates the unique version header, and selects the exact profile for versions 0.4–0.8. The 0.8 profile alone selects strict JSON. It runs the recursive length check before opening the strict object and consuming its version key. The emitted decoder also preserves the consumed-key list on a successful lookup.

The module length check and the later check of the reserialized command module use the same recursive specification. The public theorem composes these routes on the exact trial tree `fd73148b2a5c28d9fdb1cd9a63ce5f61ec35d3ae`. It retains contracts for the JSON parsers and header reader, the lower-level wire libraries, decoding the module body, diagnostic rendering, and downstream admission. [Strict-root source patch](evidence/wire-decoder-entry546/strict-decoder.patch)

The earlier extraction encountered a promoted constant with nested references and a borrow-context join. The second trial generated dispatch and its diagnostic table from one list, eliminating the promoted-array obstacle. The final trial confines the strict JSON root to its own call and passes strict translation. The mounted verifier models `Option::ok_or_else` using the pinned Rust standard-library body, which evaluates the error closure only for `None`.

All three Rust trials preserve **67,293** native admission reports and **28** focused text cases. The focused cases cover supported and unsupported versions, malformed JSON, a missing or non-string version, duplicate version keys, and the difference in duplicate ordinary keys between legacy and strict input. Eight Lean roots pass replay in a fresh kernel. The proof rejects an emitted caller that skips the unique-header check.

The full canonical qualification continues on the preceding formatted candidate `71b9b94c40add89303002bf015da0e46ad2aa6db`. Its status is recorded separately from this decoder trial.

[Evidence verifier](evidence/wire-decoder-entry546/verify_packet.py)
