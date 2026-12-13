# Exact module field order and the read block

The public Rust text-admission extraction reaches the full module assembly. The module-only trial splits the original field decoders into named helpers and preserves their evaluation order. The second trial gives the `reads` block its own function. The third computes the semantic profile before parsing any field. This removes a borrow-context join in the translator, and strict translation succeeds from `admit::admit` on trial tree `4d83d67745aee32bc76a52f053634beb4f5ae5f1`. Its emission requires escaping a diagnostic's embedded quotes when the generated Lean is mounted.

All three trial builds preserve **67,293 reference admission reports** and **104 focused comparisons** each. Those comparisons check all pairs of malformed section arrays at versions 0.4, 0.7, and 0.8 where both fields are reached. They also cover missing required command and read fields, unknown root keys, and precedence of read, query, and lifecycle version refusals.

The exact emitted read-block proof on tree `c378e2c347fca294299dfa6388555ae6d13ed7d6` preserves the first lookup, immediate refusal for missing command reads, the second lookup when reached, the selected array and its decoder's result, and the consumed-key state. Three roots pass fresh Lean kernel replay. The kernel rejects an invalid replacement theorem. The item decoder, JSON map lookup, and diagnostic values have explicit contracts.

Three additional roots replay from the module assembly tree. They establish the exact feature flags of the five profiles and the first refusal when command decoding fails on the command route or enum decoding fails on the legacy route. The remaining fields and feature scanners are named boundaries. The full assembly equivalence remains open.

All 13 canonical gates passed on the preceding formatted candidate `71b9b94c40add89303002bf015da0e46ad2aa6db`. The workspace test gate had 1,797 passing and 29 ignored cases, and the external consumer had 143 passing cases. The gate receipt applies to this exact predecessor tree. The new assembly trial has its own focused source and native evidence.

The trial sources and observations are part of the evidence packet. Release readiness still requires correspondence from the module body through its field decoders and the subsequent public admission stages, and qualification of a single integrated tree. [Module assembly patch](evidence/wire-module-body547/module-assembly.patch) · [Evidence verifier](evidence/wire-module-body547/verify_packet.py)
