# Stage 593 — Exact action declarations and command emission order

The scoped Rust action section now preserves the exact action order, the first refusal and the consumed root key. An action processes the name, parameters, preconditions, effects and postconditions in their wire order. The effect partition preserves order within field and lifecycle effects. The command profile reads command effects before the location and object closure. The legacy profile leaves the command-effects key unconsumed so ordinary closure rejects it.

The command emission theorem covers the command name, optional guard, payload, location and object closure. A failing guard refuses before payload decoding. A successful guard stays present. Parameter, condition, individual effect, expression, payload and location decoders retain named correspondence contracts. The complete action decoder and effect partition are transparent in the proof. Public composition on the same tree and integrated product qualification remain open.

The theorem binds the exact Stage 586 action trial and the Stage 589 strict extraction. A fresh kernel accepted four roots and rejected a wrong action-section proof. An expected model that drops a successfully read command guard failed source correspondence. The same trial reproduced 68 complete native observations, including 59 refusals and nine ordered wire products. [Stage 587](status-587-public-module-closing.md)

The [archived evidence](evidence/action-declarations593/archive-index.json) includes scope bindings, executable proof and native observations. Run `python3 -B verify_packet.py` from that directory to recheck the archived bindings.
