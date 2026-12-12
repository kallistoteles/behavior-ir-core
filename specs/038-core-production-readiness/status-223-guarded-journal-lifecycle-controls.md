# Stage 223 — Guarded Journal lifecycle controls

The three archived Rust lifecycle drivers were linked to the optimized Core and Store libraries of the guarded Journal candidate. All 16 recorded executions returned their expected outcome on guest ext4, including intentional process abort and refusal cases. The native endpoint, original source fixtures and independent comparison inputs are bound in the archive. [Audit](evidence/guarded-journal-lifecycle-controls223/audit.json) · [Raw receipts and checks](evidence/guarded-journal-lifecycle-controls223/archive-index.json)

| Scenario | Verified outcome |
| --- | --- |
| Program change at equal state | The archived program is required, the exact history advances twice and the earlier prepared operation is refused. The command audit preserves distinct occurrences of duplicate commands. |
| Competing operations and delivery errors | The competing attempts produce one accepted event. Write and final flush errors preserve the committed original response for exact redelivery. |
| Original process abort after commit | A fresh process delivers the original bytes with the accepted journal unchanged. A substituted response from the competing operation is refused. |
| Semantic profile and evidence policy | Changing the profile repeats cold-equivalent dependency acquisition. Repeated calls within the same profile reuse its established basis. A same-state history under a different policy and a request without required context are refused. |
| Previously archived release and retained profile | The recorded earlier-build journal recovers its exact original reply. A retained program with a different semantic profile is refused. |
| Membership invalidation | Across two populations, 48 complete original observations match the independent in-memory execution and fixture state model. 6 fresh recoveries return the original outcomes without append. |

The initial cross-release fixture was restored with group-readable directory permissions and received the expected private-root refusal. The controller retained that outcome, copied the historical bytes into a private directory and resumed from the successful cases. The final tracks preserve the original journal content and bindings.

These controls extend the Stage 222 restart matrix with invalidation, competing operations, lost acknowledgment and failed delivery on the exact candidate. Qualification of the intended durable deployment and complete actual-source correspondence remain open. [Restart timings](status-222-guarded-journal-restart-lifecycle.md) · [Resident 65 ms results](status-221-guarded-journal-resident-latency.md)
