# Exact CommandIntents hash refusal through public admission

The actual Rust code on tree `f991097c41674442399c5141b2b660d536ddb47b` now has a checked correspondence from the module hash length check to the public in-memory admission diagnostic. An oversized count stops before iteration. An oversized name stops at the first failing row after the valid prefix. The proof uses the capacity of that prefix and the failing row's one-byte tag. The remaining rows do not need to be evaluated.

The public report contains one `ENCODING_LIMIT` diagnostic with the original message, no location, no related locations, no behavior identity and empty item and evaluation-order fields. The theorem applies when profile validation, declarations, graph ordering and the earlier semantic phases have permitted the hash step to run. Map iteration, allocator capacity and the small string, option and singleton-sort operations have explicit contracts. The earlier structural wire limit checks have their own route.

Eleven roots pass fresh Lean kernel replay. The kernel refuses a substituted public-result proof. Independent native controls use the real overflow conversion with small fixtures by injecting an oversized scalar at the count or name site in a separate Rust build. Both public entry points return the exact expected report in the two controls. The unaffected 0.8 input, earlier duplicate-name refusal and valid Legacy input match the unmodified build. The first Legacy fixture failed its independent success expectation because it had no state parameter. The corrected test uses the existing valid 0.4 ledger fixture and retains the initial observations.

The qualified runtime source and the 65 ms p95 acceptance level are unchanged. The native controls establish error routing with bounded inputs. Physical qualification and the remaining semantic correspondence are open.

[Evidence index](evidence/public-encoding-refusal670/archive-index.json) · [Receipt verifier](evidence/public-encoding-refusal670/verify_packet.py)
