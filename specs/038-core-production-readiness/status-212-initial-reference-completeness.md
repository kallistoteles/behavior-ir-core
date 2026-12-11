# Stage 212 — Exact initial references before Session readiness

The Stage 211 creation control refused a missing reference relation via `Store::create`. The ordinary `Store::open` plus `Session::open` route reached `Ready` when the persisted initial references were removed, although the exact expected state and history identifiers still matched. A second regression established that the Journal could load a creation containing a reference with a source or target outside the seed. [Baseline failures and new checks](evidence/initial-reference212/archive-index.json)

The fix checks both endpoints before installing a native initialization. `Session::open` uses the facts returned by its complete existing check of the typed origin and compares every position-zero incoming list before readiness. Equivalent creation compares the same derived reference relation. The comparison preserves multiplicity. The admission and reference checks run at creation or establishment. [Review candidate](https://github.com/kallistoteles/behavior-ir-core/commit/252595479a8ee3b5f398b4cda0e72c9e8778bbf3)

| Check | Result |
| --- | ---: |
| Journal integration | 27 passed |
| Store unit and creation suites | 155 passed, 5 ignored |
| Store Clippy, all targets | Passed |
| Scoped Lean roots | 5 checked |
| Wrong proof | Rejected |

The source recognizer matches the native endpoint guard before applying the changes and the actual origin and retry call sites. Lean checks the lowered endpoint predicate and shows that complete per-key checks and closure of both relations imply equality up to permutation at every target. Native fact acquisition, typed key identity, backend completeness over the original seed and the permutation behavior of sorting are stated premises of that argument. This closes the missing-origin-reference case under those premises. Full P5 and final release qualification remain open. [Audit](evidence/initial-reference212/audit.json)

The candidate tree `ffa1f61296fc09d80fabf8d00813e72440d49fb6` combines PRs 47 and 48 with the five-file correction. The antecedent Stage 209 gate, Stage 210 package and Stage 211 disk diagnostics describe the earlier tree. The candidate has its own focused source, native and proof receipts. The first candidate compile required the explicit `HistoryRef` import. The archive retains that compiler output.
