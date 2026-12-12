# Stage 343 — Core reference proof on direct compiler output

The rebuilt Charon and Aeneas pipeline exported and elaborated the full isolated `finish_operator` Lean module on Rust tree `3a5713d429de2a52feacbe493f137715fce5d9ae`. Both compiler changes were exercised during generation. The generated function module required no manual edits. The same runtime interface model for the external map remains in the Lean setup. [Evidence index](evidence/generated-core-reference343/archive-index.json)

The pinned Charon output had two `BlockSize` parameters for the same Rust `digest::core_api::FixedOutputCore` projection. The new output has one. The emitted `finish_operator` definition and the rest of that file after the definition are byte-identical across the two exports. Three names of opaque SHA-256 declarations changed because the instance has one fewer associated type parameter. Each mapped declaration has the same source span and Lean signature over the byte-identical Rust dependency file.

Lean accepted the existing ordered-operand, reference success and reference refusal theorems against the generated functions. A fresh kernel replayed all three roots over 6,116 declarations. It rejected a substituted theorem proof. A separate Lean check rejected changing the modeled refusal from `TypeMismatch` to `OpNotAllowed`. The type clone relation also compiled, reducing the general clone obligation to the external string and Arc clone models.

The complete module-admission rerun on the same Stage 327 Rust tree retains exactly the previous 17 primary diagnostic keys and emits zero Lean files.

The theorems still have explicit library and result premises. The diagnostic renderer remains opaque in this isolation scope. Whole module admission and its first-error and identity composition, the remaining P1–P8 rows, and production deployment qualification remain open. [Compiler regression and companion controls](status-339-projection-normalization-and-reference.md) · [Readiness ledger](readiness.md)
