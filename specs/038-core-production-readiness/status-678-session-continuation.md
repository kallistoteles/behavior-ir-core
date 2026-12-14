# Exact Session continuation lookup order

The isolated Rust trial `a4e7e405dfdbe53f7503b10cbffc6ee46d2f35f9` starts from the measured runtime tree `f991097c41674442399c5141b2b660d536ddb47b`. Its Session acceptance route passes the archived event result into a helper and supplies the current-head read as a lazy callback. This preserves the existing order and observes the current head only after the archived event matches the exact expected history reference.

The exact Rust extraction includes the guard, history equality and continuation helper. The Lean correspondence proves that a mismatched or unavailable archived event returns false before evaluating the callback. If the event matches, the helper evaluates the supplied head lookup once and applies the same five-coordinate comparison to the result. A successful true continuation result is equivalent to an exact archived event and a successful exact current-head result. The theorem covers lookup errors and preserves the callback's evaluation in the matched-event branch. Nine roots replay in a fresh default Lean kernel. The substituted wrong proof for the successful continuation characterization is rejected.

A native observation compares all nine pairs of exact, different-record and unavailable event and head results. Three pairs invoke the head lookup once. Six pairs leave the lookup uncalled. The only true continuation result has matching event and head references. All 84 existing Session protocol, Session documents and replay authority tests also pass on the same trial.

This evidence covers the actual continuation helper and its use by the trial's native Session acceptance route. The formal whole-Session correspondence and physical guarantees of the backend remain open. The trial is a separate source subject from the qualified runtime. [Current production assessment](readiness.md)

[Evidence manifest](evidence/session-continuation678/archive-index.json) · [Packet verifier](evidence/session-continuation678/verify_packet.py)
