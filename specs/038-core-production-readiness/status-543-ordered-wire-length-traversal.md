# Ordered wire length traversal

The indexed Rust trial translates the full recursive length walker with every local function body present. The emitted Lean module initially failed its monotonicity check where recursion enters a loop. A general Lean theorem for monotonicity of the loop body supplies that missing proof. With the theorem imported, all four emitted modules compile for trial tree `30653996220c350ceee48b2e75b31257244afd83`. [Exact Rust patch](evidence/ordered-wire-traversal543/indexed-walk.patch)

The checked Rust-to-Lean correspondence covers the early exits. Arrays and objects check their own lengths before visiting children. An object checks the selected key at the containing object's path before formatting or visiting the child. Both loops stop when they already hold an error. A separate Lean proof composes the exact numerical guard over an ordered sequence and shows that it returns the first oversized path. It still requires a proof that the actual Rust walk supplies that same sequence.

Eleven proof roots pass independent fresh-kernel replay. The indexed trial and the fallible-iterator trial each match **67,293** complete native public admission reports. In a separate test, each walker matches an independent first-error reference over **27,378** bounded cases, including **10,374** refusals. The harness changes only the numerical cutoff for these cases, which makes the original error branches reachable with small inputs. With the original cutoff it checks another 1,521 inputs per candidate. Reversing key order changes 1,320 answers. Checking a child before its key changes 1,400. The locked `serde_json` build uses sorted keys.

The fallible-iterator variant reaches a translator limitation on mutually recursive closure traits. The indexed version removes that obstacle. The mounted formatting model represents every formatting argument list as the same value. Exact descendant paths require a separate source-bound formatting contract before the ordered sequence proof can be joined to the whole walk.

[Evidence verifier](evidence/ordered-wire-traversal543/verify_packet.py)
