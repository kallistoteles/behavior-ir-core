# Stage 603 — Exact profile gate for in-memory admission

The in-memory Rust admission route now has a source-bound proof for its profile gate. The Legacy profile refuses declared commands before it scans actions. The action scan is the Boolean disjunction of nonempty command-effect bags. Its actual slice iterator advances in document order and stops at the first positive predicate. The guard inside a command emission never affects the profile decision. CommandIntents uses the structural length check on the serialized module.

This executable candidate changes only `admit/mod.rs` from the linted decoder tree. It replaces `Iterator::any` with an explicit early-exit loop, preserving the existing profile policy. The earlier unmodified extraction stopped because the Lean iterator interface lacked `any`. The new strict extraction reaches the scan, diagnostic construction, profile gate and in-memory admission caller. The proof retains the primitive sorting, string, map and serialization contracts and the later declaration, graph and module-construction correspondence contracts. The gate's result itself follows from the actual source.

Six roots replayed in a fresh default Lean kernel. It rejected a wrong in-memory admission proof. Inverting the mathematical emission predicate failed source correspondence. The same candidate reproduced 67,288 earlier public observations and 423 complete in-memory admission observations across 141 action arrangements. The arrangements include zero actions, an entirely empty command-effect scan and a command effect at every possible position in lists of 1, 8 and 128 actions. Scoped release Clippy completed with warnings denied.

The earlier public text proof remains bound to its own release trial. Closing the profile theorem through that public path on this candidate and subsequent release qualification remain open. [Earlier public path](status-599-public-wire-module.md)

The [archived evidence](evidence/profile-admission603/archive-index.json) includes the scoped patch, exact bindings, proof and replay controls, and complete native comparison. Run `python3 -B verify_packet.py` from that directory to recheck the archived bindings.
