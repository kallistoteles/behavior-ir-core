# Command wire length validation

The extracted CommandIntents caller propagates serialization refusals unchanged. When serialization succeeds, the caller passes the exact serialized value and root path `$` to the length check. It translates a length error through the decode-error reporter and proceeds only when the check succeeds. The proof composes these decisions with the public admission caller. Serialization, recursive length traversal and decode-error reporting remain explicit premises.

The private trial moves the existing serializer and its error mapping into a helper. The length-check call and surrounding public route retain their original ordering. The trial tree `b710abbf27ffca4e557eb702fb64609e1d4b6a2c` passes strict translation and matches the previous Rust candidate on **67,293 full native admission reports**, including all four-vertex graphs and five profile controls. Four Lean roots pass replay in a fresh kernel. The source-bound route proof rejects a changed JSON path of `$.commands`. [Exact Rust patch](evidence/command-wire-length542/command-serializer.patch)

A separate proof checks the numerical bound from the actual Rust closure emitted by the translator. It accepts length **4,294,967,295**, takes the structural-error branch for every greater representable length, and produces the original path and message at **4,294,967,296** under the two string-conversion contracts. These are numerical proofs over the Rust `usize` model. Three roots pass fresh kernel replay, and the proof rejects a guard that excludes the maximum valid length.

The unchanged recursive walker fails strict translation because the translator cannot represent early returns from the loops. A private trial that keeps the first result and exits the loops with `break` gets past that error and hits an internal translation failure in the array loop. The trial is diagnostic. The native recursive walk and its ordering over arrays and object keys still need source-bound correspondence.

[Evidence verifier](evidence/command-wire-length542/verify_packet.py)
