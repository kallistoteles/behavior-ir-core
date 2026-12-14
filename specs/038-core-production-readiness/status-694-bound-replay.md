# Nested bound candidate actions with exact historical replay

The trial corrects how fresh actions read a bound candidate in a nested evaluation frame. The evaluator selects the entity from the root parent bindings on S or from the established child bindings on S′ and records the field against the actual root parameter. An execution that reaches this rule emits validation profile `behavior.complete_resulting_state.v2` inside the existing decision format. An execution that remains on the earlier observable path emits the original v1 profile. The profile is part of the decision bytes and is included in the existing transition hash.

Historical replay uses the engine version selected by validated immutable decision evidence. Earlier v1 decisions use the previous complete-state execution. V2 decisions use the current execution and must reproduce the whole record, including the observed profile. Fresh Store publication always rederives with active semantics, even when a submitted record uses v1. A matching retained result requires the matching decision profile, parent and request. The trial keeps the existing authorization, parent, exact evidence and record comparison checks.

On the exact trial tree `50b90a43e7fa03e1897d8a9231594b0ae92e4d8f`, the 16 earlier decisions reproduce both with their stored evidence and through the historical provider boundary. The eight inline decisions match byte for byte. The eight nested cases now compute 14 on S and 18 on S′. Both ordinary and prepared fresh validation accept the corrected products and refuse the affected archived products as new live candidates. Changed profile markers and unsupported markers are refused.

The 0.7 and 0.8 Journal runs each publish an original-profile decision and a corrected-profile decision. Before both commits the test changes only the decision profile, recomputes the transition hash, and confirms refusal with the same head. Session then publishes and retains a third decision using the corrected profile. Separate processes reopen the journals, replay data, behavior and reference indexes over all three events, and deliver the exact retained response without appending an event. The two journals use their existing v1 and v2 genesis configurations respectively.

A separate four-case read probe confirms that the same derived binding bug remains in both existing read record formats. The action trial preserves these four old read records byte for byte. Read execution and replay require their own compatible correction.

The locked Core and Store unit and integration run passes 335 tests across 18 suites, with six tests ignored by their existing annotations. The scoped launcher explicitly supplies Python for the frozen workload profile check. The initial launcher lacked that interpreter on its execution path and stopped at that check.

The action trial remains unselected. The complete actual-source proof, updated deployment qualification and a timing campaign on this exact source are open. The selected measured tree and its 65 ms result remain the performance evidence.

[Production readiness assessment](readiness.md) · [Evidence manifest](evidence/bound-replay694/archive-index.json) · [Packet verifier](evidence/bound-replay694/verify_packet.py)
