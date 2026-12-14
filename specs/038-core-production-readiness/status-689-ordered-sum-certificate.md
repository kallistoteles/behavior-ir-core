# Ordered Sum correspondence

A single strict extraction on indexed trial tree `1f0fae0b867098b7cddcfbdddf6218dbafbee1fe` contains the real Sum loop, accumulator operations and numeric finalization. The prior rational and numeric step proofs recompile on this extraction. The relevant generated definitions retain their bodies.

The proof relates an actual loop index to the corresponding suffix of the member list. The Rust loop reads the head member, passes the updated reader to the next iteration on success, and stops on a read or addition error. Rejected additions preserve the prior accumulator. The verified result includes the original diagnostic, and a failure excludes every remaining callback. The proof covers ordered loops that start at any valid suffix, including an empty suffix.

For an Exact result, the runtime helper starts at zero and returns the rational sum of the supplied rows whenever every mathematical prefix is within the recorded bound. The theorem requires correspondence for the actual row values supplied by the reader, arithmetic library behavior and zero construction. The enclosing evaluator's concrete callback and complete observation state remain separate obligations. On the separate borrowed-reader trial, seven kernel roots establish that both acceptance and the first failure return the reader state reached at the last callback. A stale-reader control that returns the state from before the failing read is rejected. This model leaves the concrete contents of the reader state as a premise.

Ten roots replay in a fresh Lean kernel. The substituted proof fails, and the unchanged proof rejects a model that skips a read error and continues. Both Rust trials reproduce all 25 complete public read records from the preceding comparisons. Each passes 37 tests from six locked integration suites. Both trials remain unselected, and the production ledger records 15 complete and 37 open. [Production readiness assessment](readiness.md)

[Evidence manifest](evidence/ordered-sum-certificate689/archive-index.json) · [Packet verifier](evidence/ordered-sum-certificate689/verify_packet.py)
