# Stage 564 — Public enum admission with a derived root bound

The public Rust text-admission proof now establishes capacity for the enum field from the actual root reads. The root constructor starts with zero consumed keys. Reading `ir_version` consumes exactly one key in both the ordinary and strict routes. The optional command section consumes exactly one further root key when it returns. These facts supply the root capacity needed by the bounded enum decoder, whose per-entry field capacity was established in [Stage 561](status-561-bounded-enum-consumption.md).

The extraction includes the public entry, command decoding and enum decoding on commit `a8f819ba25fdcc51dea9aab088058f0d146498bd`, tree `d5700c0ecc138a5844cc7483d35c69566b473240`. Unlike the earlier public theorem, the checked route derives the exact required root read from the generated Rust getter and its bounded vector update. The public theorem still assumes the named lower-level map and formatting contracts, the command and other remaining payload semantics, profile validation and subsequent admission stages. The consumed-key capacity lemma applies in each reached public profile. The native source remains the subject of the 67,288 complete comparisons reported in Stage 551.

Five theorem roots replay in a fresh default Lean kernel. A forged public proof fails replay. A separate mutation stops the modeled version read from consuming its key, and the exact getter correspondence fails at that step.

The [evidence packet](evidence/public-root-slots564/archive-index.json) contains the combined extraction, exact source and proof bindings, named dependencies and replay controls. Run `python3 -B verify_packet.py` from that directory to verify the evidence bindings.
