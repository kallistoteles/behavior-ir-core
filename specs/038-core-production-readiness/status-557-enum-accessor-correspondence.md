# Stage 557 — Exact enum accessor correspondence

The extracted enum section now derives object opening, identifier reading and location-field reading from their Rust accessor bodies. Stage 552 had supplied these accessor results as premises. The subject remains the exact Stage 551 ordered-list trial, commit `a8f819ba25fdcc51dea9aab088058f0d146498bd`, tree `d5700c0ecc138a5844cc7483d35c69566b473240`. [Stage 552 replay and source binding](status-552-exact-enum-decoding.md)

- Opening an object keeps its map and path and starts with an empty consumed-key list. A different value produces the exact structural diagnostic under the path and string-conversion contracts.
- A required field lookup preserves the map and path and appends the requested key exactly once, including when that key is missing. The proof requires room for one more key in the underlying vector and the stated map and formatting laws.
- Reading a string preserves the earlier lookup refusal, selects the exact string from a matching value, and otherwise returns the string-shape diagnostic. Reading an identifier first applies those same checks, then applies the identifier test and its diagnostic. Reading a location first preserves the missing-key refusal and otherwise calls the location decoder at the field's path.
- The full enum theorem uses those accessor proofs while retaining the ordered sequence of field reads and exact consumed root object from Stage 552.

Six theorem roots replay in a fresh default Lean kernel. A forged proof fails kernel replay. A change that asserts a required lookup leaves the consumed-key list untouched also fails at the corresponding source proof. The full enum theorem continues to take lower-level map, syntax predicate, location decoding, and formatting contracts. The standalone required-read theorem supplies a bounded result for the getter. Composing that bound through reachable objects in the public admission entry, and verifying the remaining external behavior there, are open.

The [evidence packet](evidence/normalize-and-fields556/archive-index.json) records the proof sources, explicit axiom report, fresh replay, and controls. Run `python3 -B verify_packet.py` from that directory to check the bindings and receipts.
