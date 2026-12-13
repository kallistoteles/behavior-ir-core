# Stage 575 — Exact constraint declaration decoding

The constraint section now has a source-bound proof for the ordered reads of name, entity, parameter, expression and location, followed by the remaining-key check. The checked loop retains source order and returns the first refusal. The root section consumes one key and carries its updated object back to the caller. A separate proof supplies the five field slots from the actual fresh object constructor for each constraint.

The extraction uses the existing ordered-list candidate, commit `a8f819ba25fdcc51dea9aab088058f0d146498bd` and tree `d5700c0ecc138a5844cc7483d35c69566b473240`. The expressed body remains a typed value under the named expression-reader contract. The exact behavior of the expression language and the assembly of this section into the public decoder remain separate open proof obligations.

Four theorem roots replay in a fresh default Lean kernel. The kernel refused an invalid theorem, and the proof failed when the modeled root key changed from `constraints` to `conditions`. A separate native comparison matched 96 complete admission observations across supported wire versions, including 82 expected first refusals for constraints and derived declarations.

The broader translation against the same source reached two distinct boundaries. With derived declarations included, the emitter refused the higher-ranked lifetime in the original direct parameter-reader callback. The public constraint route on its own hit the prospectively set 180-second translation bound. The checked declaration-entry extraction exposes the constraint body directly under the declared expression interface and completed emission in 16.52 seconds.

The [evidence packet](evidence/constraint-declarations575/archive-index.json) retains exact source and proof bindings, fresh kernel controls, the broader failed runs and the native comparison. Run `python3 -B verify_packet.py` from that directory to recheck the archived bindings.
