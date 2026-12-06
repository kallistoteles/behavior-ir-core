# Core038 status 118 — exact decimal syntax equivalence

The one-pass decimal scanner and the original checks before
`Decimal::from_str_exact` accept the same text. In the proof, a nonzero
magnitude with `n + 1` significant digits is at least `10^n` and less than
`10^(n + 1)`. At zero the significant-digit count is zero. Each digit
preserves the relation and makes the magnitude guard equivalent to the
28-digit limit. The two scanners also track the same point, fractional
scale and last-digit state.

The generated scanner theorem gives `ok (some parts)` exactly when the
original checks pass and `ok none` exactly when they fail. It quantifies
over all Unicode scalar strings represented in the existing UTF-8 model.
[Proof](inputs/decimal118/DecimalGateBridge118.lean) ·
[Original source rules](inputs/decimal115/DecimalSourceRules115.lean) ·
[Expected theorem types](inputs/decimal118/Audit118.lean).

A fresh replay compiled seven files, checked 35 fresh artifacts and 50
pinned imports, and exported 7,229 declarations. The default kernel
accepted both selected theorems with only the standard Lean axioms.
Substituting a wrong proof caused a type mismatch for the first selected
theorem. The two raw exports were each 32,299,469 bytes. The replay passed
them to the kernel through memory-backed file descriptors and retained
lossless gzip copies totaling 10,132,078 bytes. Both copies were fully
decoded and checked against the raw hashes before synchronizing the
evidence. The child processes had CPU, address-space, file-size and
elapsed-time limits. The controller bounded the raw and compressed data
sizes. Two independent read-only reviews found no defect in the
scoped proof or replay evidence.
[Replay evidence](evidence/decimal-gate118-proof.json) ·
[Controls and retention](evidence/decimal-gate118-controls.json).

Two local elaboration attempts failed before the checked revision. The
first used deprecated tactic names and a reserved identifier. The second
selected the wrong conditional to split and included branches that
simplification had already closed. The final source makes the bound
test explicit. Phase 82 adds a two-hour window on the original cumulative
clock with the existing physical limits. All six administrative controls
passed after the prospective selector change.
[Allocation evidence](evidence/allocation-phase82-admission001.json).

The production parser still uses the original library decoder. For
complete parser equivalence, the remaining proof must show that accepted
input reaches the same coefficient, scale and sign in that decoder.
Both paths call the same `Decimal::from_parts` constructor, so equality
of those arguments suffices to establish equality of the constructed
result. The new candidate still needs whole-Core integration validation
and a performance measurement. The measured complete resident endpoint
at 256 objects remains above the 50/100 ms target. The readiness ledger
stands at 15 complete and 37 open.
[Prior numerical scanner evidence](status-117.md) ·
[Complete endpoint measurement](https://github.com/kallistoteles/behavior-ir-core/blob/73038fab941c4628b331d8b0057f4a8a18b2907e/specs/038-core-production-readiness/checkpoint-079.md).
