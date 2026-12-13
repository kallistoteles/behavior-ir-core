# Stage 527 — Reference and Count operator admission

This stage verifies additional admission paths on the exact Stage 526 trial. The native source, emitted dispatcher and compiled comparison binary are pinned to the earlier archive. [Stage 526 source and trial](status-526-ordinary-operator-registry.md) · [Proof and comparison archive](evidence/special-operators527/archive-index.json)

The checked reference path distinguishes one ID from one optional ID. `exists` permits both and `referenced` permits the first. Inside a query predicate, both produce the nonlocal-read error before checking operands. Outside the predicate, they use the verified operand loop and preserve the original error buffer, type, location and identity on success. A child refusal suppresses the type diagnostic of the parent.

The Count route checks query permission first. A forbidden context produces the right diagnostic for an entity constraint or a nested query predicate. A permitted context reads the first operand and constructs an `Int` count from the exact reached query result. Set operators used as scalar values and bare `select` and `where` expressions produce the prescribed diagnostic. Tree certificates connect these results to Stage 526's recursive operator and registry proofs. A successful count requires explicit evidence for its query's result, diagnostics and references to the reached registry. Collection and rendering primitives retain their stated contracts.

Ten roots pass replay in a fresh Lean kernel. The independent rebindings reject bypassing the Count permission guard and typing Count as `Bool`. The substituted tree proof is also rejected. [Archive verifier](evidence/special-operators527/verify_packet.py)

All 42 new complete public cases match the integrated release through both text and wire admission. They include successful counts over each set operator, optional-ID handling, an invalid child behind the nonlocal guard and an invalid query behind the query permission guard. Together with the 1,890 earlier comparisons on this trial, there are 1,932 recorded comparisons. The existing six native suites account for 31 passing tests on the same binary source.

The reached query checker, query folds, remaining expression and literal paths, general cycle-search completeness and whole-release correspondence remain open. The measured release and its 65 ms p95 acceptance criterion are unchanged. Qualification in the intended deployment remains open. [Production-readiness assessment](readiness.md)
