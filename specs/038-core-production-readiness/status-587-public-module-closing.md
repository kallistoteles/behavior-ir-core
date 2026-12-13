# Stage 587 — Public read block and module closure

The public Rust text entry now composes the declaration slots with the exact optional read block and root closure. The root needs ten slots after the version in the command profile and nine in legacy profiles, allowing one for actions and two for reads. Both optional lookups use the same JSON map and key. Missing `reads` in the command profile refuses after the first lookup. Other paths preserve the exact read product or first error and the recorded allowed keys. Closure checks the remaining root keys after a successful read block.

This binds the unchanged Stage 580 source at commit `a4a26247c32c06f9a6f268862b1dda8ce4534f74`, tree `e488df7a89b628867c275e97495b8d06869170a8`. The composed theorem retains an exact action section contract including its consumed root key, an exact read-item-list contract, and the previous contracts for expression helpers, feature checks and semantic admission. The read block and root closure themselves come from the emitted source.

Six roots replayed in a fresh default Lean kernel. It rejected a wrong public proof. The source correspondence proof rejected accepting a missing command-profile reads field.

The native read callback trial produced 60 byte-identical complete wire and public observations, including 52 checked refusals and eight accepted read products across five profiles. The action trial that isolates transferred effect ownership and command emission produced 68 byte-identical observations, including 59 refusals and nine checked ordered wire products. Both trials also reproduced the 65,536 graph observations and 1,752 additional public admission observations. These runtime trials retain their own source pins.

Strict scoped extraction produced both actual Rust entries. The read entry, including projection body and item decoding, emitted in 11.48 seconds. The action entry, including effect partition and command emission, emitted in 23.28 seconds. The broader extraction runs reached their 180-second wall limit. Leaf correspondence for the newly emitted paths remains open.

The [archived evidence](evidence/public-module-closing587/archive-index.json) includes the scoped source bindings, the proofs and replay controls, and the complete native comparisons. Run `python3 -B verify_packet.py` from that directory to recheck the archived bindings.
